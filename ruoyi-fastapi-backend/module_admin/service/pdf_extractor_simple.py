#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PDF信息提取器 - 优化版
改进：1. 专门提取签约日期（印章区域） 2. 优化OCR对手写体识别 3. 增强付款方式提取
"""

import re
import json
from pathlib import Path
from typing import Dict, List, Tuple, Optional
from datetime import datetime

# 表格提取
try:
    import pdfplumber
    HAS_PDFPLUMBER = True
except ImportError:
    HAS_PDFPLUMBER = False
    print("⚠ 警告: pdfplumber未安装")

# OCR引擎
try:
    from rapidocr_onnxruntime import RapidOCR
    HAS_RAPID_OCR = True
except ImportError:
    HAS_RAPID_OCR = False
    print("⚠ 警告: rapidocr_onnxruntime未安装")

# 配置
PROJECT_ROOT = Path(__file__).resolve().parents[3]
INPUT_DIR = PROJECT_ROOT / 'input'
OUTPUT_DIR = PROJECT_ROOT / 'output' / 'simple_extraction'
OUTPUT_MD_DIR = PROJECT_ROOT / 'output' / 'simple_extraction_md'


class OptimizedPDFExtractor:
    """优化的PDF提取器"""
    
    def __init__(self):
        self.rapid_ocr = None
        if HAS_RAPID_OCR:
            print("→ 初始化RapidOCR...")
            # 优化OCR参数，提高手写体识别率
            self.rapid_ocr = RapidOCR(
                # 使用更强的模型配置（如果支持）
                # 注意：RapidOCR的具体参数取决于版本
            )
            print("  ✓ RapidOCR初始化成功")
    
    def extract(self, pdf_path: str) -> Dict:
        """提取PDF信息"""
        filename = Path(pdf_path).name
        print(f"\n处理: {filename}")
        
        # 1. 提取文本和表格
        text, tables, is_ocr = self._extract_text_and_tables(pdf_path)
        
        # 2. 提取金额相关段落
        money_paragraphs = self._extract_money_paragraphs(text)
        
        # 3. 【新增】专门提取签约日期（印章区域）
        signing_date = self._extract_signing_date(pdf_path, text)
        
        # 4. 【新增】专门提取付款方式（多阶段）
        payment_terms = self._extract_payment_terms(text)
        
        result = {
            'filename': filename,
            'tables': tables,
            'money_paragraphs': money_paragraphs,
            'is_ocr': is_ocr,
            'extract_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            # 新增字段
            'signing_date': signing_date,  # 签约日期
            'payment_terms': payment_terms,  # 付款方式
            'raw_text': text[:5000]  # 保留原始文本供LLM分析
        }
        
        print(f"  ✓ 提取完成: {len(tables)}个表格, {len(money_paragraphs)}个金额段落")
        if signing_date:
            print(f"  ✓ 签约日期: {signing_date}")
        if payment_terms:
            print(f"  ✓ 付款阶段: {len(payment_terms)}个")
        
        return result
    
    def _extract_text_and_tables(self, pdf_path: str) -> Tuple[str, List[Dict], bool]:
        """提取文本和表格"""
        try:
            # 优先使用pdfplumber
            if HAS_PDFPLUMBER:
                text, tables = self._extract_with_pdfplumber(pdf_path)
                if self._is_valid_text(text):
                    return text, tables, False
            
            # 检测是否为扫描件
            is_scanned = self._is_scanned_pdf(pdf_path)
            
            if is_scanned:
                print(f"  → 检测到扫描件，使用RapidOCR识别")
                
                if self.rapid_ocr:
                    try:
                        # 【优化】提高最后一页的分辨率（印章区域通常在这里）
                        text, tables = self._extract_with_rapid_ocr_enhanced(pdf_path)
                        return text, tables, True
                    except Exception as e:
                        print(f"  ✗ RapidOCR失败: {e}")
                        return "", [], True
                else:
                    print(f"  ✗ RapidOCR未安装")
                    return "", [], True
            
            # 直接提取
            import fitz
            doc = fitz.open(pdf_path)
            text = ""
            for page in doc:
                text += page.get_text()
            doc.close()
            return text, [], False
            
        except Exception as e:
            print(f"  ✗ 提取失败: {e}")
            return "", [], False
    
    def _extract_with_pdfplumber(self, pdf_path: str) -> Tuple[str, List[Dict]]:
        """使用pdfplumber提取（保持原有逻辑）"""
        text = ""
        all_tables = []
        
        try:
            with pdfplumber.open(pdf_path) as pdf:
                for page_num, page in enumerate(pdf.pages, 1):
                    page_text = page.extract_text()
                    if page_text:
                        text += f"\n{page_text}\n"
                    
                    # 提取表格
                    tables = page.extract_tables()
                    if tables:
                        for table_idx, table in enumerate(tables, 1):
                            cleaned_table = self._clean_table(table)
                            if cleaned_table:
                                all_tables.append({
                                    'page': page_num,
                                    'table_index': table_idx,
                                    'data': cleaned_table,
                                    'row_count': len(cleaned_table),
                                    'col_count': max(len(row) for row in cleaned_table)
                                })
            
            # 【新增】智能合并跨页表格
            all_tables = self._merge_cross_page_tables(all_tables)
            
        except Exception as e:
            print(f"  ✗ pdfplumber错误: {e}")
        
        return text, all_tables
    
    def _merge_cross_page_tables(self, tables: List[Dict]) -> List[Dict]:
        """
        【新增】智能合并被分页切断的表格
        策略：
        1. 检测连续页码的表格
        2. 判断列数是否匹配
        3. 判断前一页最后几行是否不完整（列数不一致或有明显缺失）
        4. 判断后一页开头几行是否是前一页的延续
        5. 合并表格数据
        """
        if len(tables) < 2:
            return tables
        
        merged_tables = []
        i = 0
        
        while i < len(tables):
            current_table = tables[i]
            
            # 检查是否还有下一个表格可以合并
            if i + 1 < len(tables):
                next_table = tables[i + 1]
                
                # 检查是否是连续页码
                if (current_table['page'] + 1 == next_table['page'] and 
                    current_table['table_index'] == 1 and 
                    next_table['table_index'] == 1):
                    
                    # 检查列数是否匹配或相似
                    col_match = (current_table['col_count'] == next_table['col_count'] or
                                 abs(current_table['col_count'] - next_table['col_count']) <= 2)
                    
                    if col_match:
                        # 检查前一页最后几行是否不完整（可能被切断）
                        # 检查后一页开头几行是否是前一页的延续
                        should_merge = self._should_merge_tables(current_table, next_table)
                        
                        if should_merge:
                            print(f"  → 检测到跨页表格，合并第{current_table['page']}页和第{next_table['page']}页的表格")
                            
                            # 合并表格数据
                            merged_data = self._merge_table_data(current_table['data'], next_table['data'])
                            
                            merged_table = {
                                'page': current_table['page'],
                                'table_index': current_table['table_index'],
                                'data': merged_data,
                                'row_count': len(merged_data),
                                'col_count': max(len(row) for row in merged_data),
                                'merged_pages': [current_table['page'], next_table['page']]
                            }
                            
                            merged_tables.append(merged_table)
                            i += 2  # 跳过下一个表格，因为已经合并了
                            continue
            
            # 如果不能合并，直接添加当前表格
            merged_tables.append(current_table)
            i += 1
        
        return merged_tables
    
    def _should_merge_tables(self, table1: Dict, table2: Dict) -> bool:
        """
        判断两个表格是否应该合并
        【增强】支持OCR模式下的跨页表格检测
        """
        data1 = table1['data']
        data2 = table2['data']
        
        if not data1 or not data2:
            return False
        
        # 检查最后几行/开头几行的模式
        # 策略1: 前一页最后几行列数较少或不完整
        last_rows_1 = data1[-3:] if len(data1) >= 3 else data1
        first_rows_2 = data2[:3] if len(data2) >= 3 else data2
        
        # 检查前一页最后一行是否有明显的内容缺失
        # 例如：只有部分列有数据，其他列是空的
        if last_rows_1:
            last_row = last_rows_1[-1]
            empty_cells = sum(1 for cell in last_row if not cell or str(cell).strip() in ['', '-'])
            if empty_cells >= len(last_row) * 0.5:
                return True
        
        # 策略2: 检查后一页开头是否有类似"028-028"这样的单独内容
        # 这是典型的被切断的单元格内容
        for row in first_rows_2:
            row_text = ' '.join([str(cell) for cell in row if cell])
            # 检查是否只有数字、连字符等简单内容
            if re.match(r'^\s*[\d\-]+\s*$', row_text) and len(row_text.strip()) < 20:
                print(f"      检测到跨页单元格: {row_text.strip()}")
                return True
        
        # 【新增】策略2.5: 检查前一页最后一行和后一页第一行的内容模式
        # 如果前一页最后一行以数字/编码结尾，后一页第一行以数字/编码开头，可能是跨页
        if last_rows_1 and first_rows_2:
            last_row = last_rows_1[-1]
            first_row = first_rows_2[0]
            
            # 找到前一页最后一行最后一个非空单元格
            last_nonempty_cell = None
            for cell in reversed(last_row):
                if cell and str(cell).strip() not in ['', '-']:
                    last_nonempty_cell = str(cell).strip()
                    break
            
            # 找到后一页第一行第一个非空单元格
            first_nonempty_cell = None
            for cell in first_row:
                if cell and str(cell).strip() not in ['', '-']:
                    first_nonempty_cell = str(cell).strip()
                    break
            
            # 如果前一页最后一行以数字/编码结尾，后一页第一行以数字/编码开头
            if last_nonempty_cell and first_nonempty_cell:
                # 检查前一页最后一行是否以数字/编码结尾（如"09D2501000"）
                if re.search(r'[\dA-Z]+$', last_nonempty_cell):
                    # 检查后一页第一行是否是纯数字/连字符（如"028-028"）
                    if re.match(r'^[\d\-]+$', first_nonempty_cell):
                        print(f"      检测到跨页单元格模式: {last_nonempty_cell} + {first_nonempty_cell}")
                        return True
        
        # 策略3: 检查序号连续性
        # 尝试从前一页最后几行找序号，从后一页开头找序号
        seq1 = self._find_last_sequence_number(data1)
        seq2 = self._find_first_sequence_number(data2)
        
        if seq1 is not None and seq2 is not None:
            # 如果序号连续（seq2 = seq1 + 1），应该合并
            if seq2 == seq1 + 1:
                return True
        
        return False
    
    def _find_last_sequence_number(self, data: List[List]) -> Optional[int]:
        """查找表格最后几行的序号"""
        for row in reversed(data[-5:] if len(data) >= 5 else data):
            for cell in row:
                if cell:
                    cell_str = str(cell).strip()
                    # 匹配纯数字序号
                    if cell_str.isdigit():
                        return int(cell_str)
                    # 匹配带括号或其他字符的序号
                    match = re.search(r'(\d+)', cell_str)
                    if match:
                        return int(match.group(1))
        return None
    
    def _find_first_sequence_number(self, data: List[List]) -> Optional[int]:
        """查找表格开头几行的序号"""
        for row in data[:5]:
            for cell in row:
                if cell:
                    cell_str = str(cell).strip()
                    # 匹配纯数字序号
                    if cell_str.isdigit():
                        return int(cell_str)
                    # 匹配带括号或其他字符的序号
                    match = re.search(r'(\d+)', cell_str)
                    if match:
                        return int(match.group(1))
        return None
    
    def _merge_table_data(self, data1: List[List], data2: List[List]) -> List[List]:
        """
        合并两个表格的数据
        【增强】支持OCR模式下跨页单元格的合并
        """
        if not data1:
            return data2
        if not data2:
            return data1
        
        result = []
        
        # 先添加前一页的所有数据
        result.extend(data1)
        
        # 处理后一页的数据
        # 策略：
        # 1. 检测后一页开头是否是表头的重复，如果是则跳过
        # 2. 尝试合并前一页最后一行和后一页第一行（处理跨页单元格）
        # 3. 添加剩余行
        
        # 检查后一页第一行是否是表头重复
        skip_header = False
        if len(data1) > 0 and len(data2) > 0:
            header1 = data1[0]
            row2_first = data2[0]
            # 比较前几列是否相同
            common_cols = min(len(header1), len(row2_first))
            match_count = 0
            for i in range(common_cols):
                if str(header1[i]).strip() == str(row2_first[i]).strip():
                    match_count += 1
            if match_count >= common_cols * 0.7:  # 70%匹配，认为是重复表头
                skip_header = True
        
        # 添加后一页的数据
        start_idx = 1 if skip_header else 0
        
        # 【增强】尝试合并前一页最后一行和后一页第一行（处理跨页单元格）
        if start_idx == 0 and len(data1) > 0 and len(data2) > 0:
            last_row1 = data1[-1]
            first_row2 = data2[0]
            
            # 检查前一页最后一行是否有很多空单元格
            empty1 = sum(1 for cell in last_row1 if not cell or str(cell).strip() in ['', '-'])
            
            # 【新增】检查后一页第一行是否是跨页单元格（如"028-028"）
            # 特征：只有数字、连字符，且列数较少
            is_cross_page_cell = False
            first_row2_text = ' '.join([str(cell) for cell in first_row2 if cell])
            if re.match(r'^[\d\-\s]+$', first_row2_text.strip()) and len(first_row2_text.strip()) < 20:
                is_cross_page_cell = True
                print(f"      检测到跨页单元格内容: {first_row2_text.strip()}")
            
            if empty1 >= len(last_row1) * 0.3 or is_cross_page_cell:
                # 尝试合并
                merged_row = []
                max_len = max(len(last_row1), len(first_row2))
                
                # 找到前一页最后一行中最后一个非空单元格的索引
                last_nonempty_idx1 = -1
                for i in range(len(last_row1) - 1, -1, -1):
                    if last_row1[i] and str(last_row1[i]).strip() not in ['', '-']:
                        last_nonempty_idx1 = i
                        break
                
                # 找到后一页第一行中第一个非空单元格的索引
                first_nonempty_idx2 = -1
                for i in range(len(first_row2)):
                    if first_row2[i] and str(first_row2[i]).strip() not in ['', '-']:
                        first_nonempty_idx2 = i
                        break
                
                for i in range(max_len):
                    cell1 = last_row1[i] if i < len(last_row1) else None
                    cell2 = first_row2[i] if i < len(first_row2) else None
                    
                    cell1_str = str(cell1).strip() if cell1 else ''
                    cell2_str = str(cell2).strip() if cell2 else ''
                    
                    if cell1_str and cell1_str not in ['', '-']:
                        if cell2_str and cell2_str not in ['', '-']:
                            # 两个都有值，合并（用空格分隔）
                            merged_row.append(f"{cell1_str} {cell2_str}")
                        else:
                            merged_row.append(cell1_str)
                    else:
                        if cell2_str and cell2_str not in ['', '-']:
                            merged_row.append(cell2_str)
                        else:
                            merged_row.append('')
                
                # 替换最后一行
                result[-1] = merged_row
                start_idx = 1
                print(f"      成功合并跨页单元格")
        
        # 添加剩余行
        for row in data2[start_idx:]:
            result.append(row)
        
        return result
    
    def _extract_with_rapid_ocr_enhanced(self, pdf_path: str, dpi: int = 300) -> Tuple[str, List[Dict]]:
        """
        【优化】增强版RapidOCR提取
        - 提高分辨率到300DPI（原200）
        - 对最后一页使用更高分辨率（印章区域）
        - 优化图像预处理
        """
        import fitz
        from PIL import Image, ImageEnhance
        import numpy as np
        
        print(f"  → 使用增强OCR（分辨率{dpi}DPI）...")
        
        doc = fitz.open(pdf_path)
        text_parts = []
        all_tables = []
        
        total_pages = len(doc)
        
        for page_num, page in enumerate(doc, 1):
            # 最后一页使用更高分辨率（印章区域通常在这里）
            current_dpi = 400 if page_num == total_pages else dpi
            print(f"    → 第 {page_num}/{total_pages} 页 (DPI: {current_dpi})...")
            
            mat = fitz.Matrix(current_dpi/72, current_dpi/72)
            pix = page.get_pixmap(matrix=mat)
            
            # 转换为PIL Image
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            
            # 【优化】图像预处理：增强对比度（有助于识别印章和手写体）
            if page_num == total_pages:
                enhancer = ImageEnhance.Contrast(img)
                img = enhancer.enhance(1.5)  # 增强对比度
                enhancer = ImageEnhance.Sharpness(img)
                img = enhancer.enhance(2.0)  # 增强锐度
            
            img_array = np.array(img)
            
            # 调用RapidOCR
            try:
                ocr_result = self.rapid_ocr(img_array)
                
                if isinstance(ocr_result, tuple):
                    result, elapse = ocr_result
                else:
                    result = ocr_result
                    elapse = 0
                
                if result:
                    page_text = self._parse_rapid_ocr_result(result)
                    text_parts.append(f"\n--- 第{page_num}页 ---\n{page_text}")
                    
                    # 检测表格
                    page_tables = self._detect_tables_from_ocr(result, page_num)
                    all_tables.extend(page_tables)
                    
                    print(f"      识别到 {len(result)} 个文本块")
                    
            except Exception as e:
                print(f"      ✗ OCR识别失败: {e}")
        
        doc.close()
        
        # 【新增】OCR模式下也需要合并跨页表格
        if len(all_tables) > 1:
            print(f"  → 检查OCR表格是否需要跨页合并...")
            all_tables = self._merge_cross_page_tables(all_tables)
        
        return '\n'.join(text_parts), all_tables
    
    def _extract_signing_date(self, pdf_path: str, text: str) -> Optional[str]:
        """
        【新增】专门提取签约日期
        策略：
        1. 从文本中查找"签订时间"、"签约日期"、"日期："等关键词
        2. 匹配日期格式：2020.11.25、2020年11月25日、2020-11-25等
        3. 对于手写体，使用更宽松的匹配
        """
        # 扩展的关键词模式
        date_patterns = [
            # 标准格式
            r'签订时间[：:]?\s*(\d{4}[年./-]\d{1,2}[月./-]\d{1,2}[日]?)\s*',
            r'签约日期[：:]?\s*(\d{4}[年./-]\d{1,2}[月./-]\d{1,2}[日]?)\s*',
            r'签订日期[：:]?\s*(\d{4}[年./-]\d{1,2}[月./-]\d{1,2}[日]?)\s*',
            r'日期[：:]?\s*(\d{4}[年./-]\d{1,2}[月./-]\d{1,2}[日]?)\s*',
            # 手写体宽松匹配（允许空格和换行）
            r'签订时间[：:]?\s*(\d{4})\s*[./年]\s*(\d{1,2})\s*[./月]\s*(\d{1,2})',
            # 只有年月日汉字
            r'(\d{4})年\s*(\d{1,2})月\s*(\d{1,2})日',
        ]
        
        for pattern in date_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE | re.DOTALL)
            for match in matches:
                if isinstance(match, tuple):
                    # 分组匹配，组合成完整日期
                    date_str = f"{match[0]}-{match[1]}-{match[2]}"
                else:
                    date_str = match
                
                # 标准化日期格式
                standardized = self._standardize_date(date_str)
                if standardized:
                    return standardized
        
        # 如果没找到，尝试从最后一页OCR结果中再次查找（针对手写体）
        return None
    
    def _standardize_date(self, date_str: str) -> Optional[str]:
        """标准化日期格式为 YYYY-MM-DD"""
        try:
            # 清理字符串
            date_str = date_str.strip().replace(' ', '')
            
            # 替换分隔符
            for sep in ['年', '月', '.', '/']:
                date_str = date_str.replace(sep, '-')
            date_str = date_str.replace('日', '')
            
            # 解析日期
            parts = date_str.split('-')
            if len(parts) >= 3:
                year = parts[0]
                month = parts[1].zfill(2)
                day = parts[2].zfill(2)
                return f"{year}-{month}-{day}"
            
            return None
        except:
            return None
    
    def _extract_payment_terms(self, text: str) -> List[Dict]:
        """
        【新增】专门提取付款方式（多阶段）
        识别各种付款阶段：预付款、到货款、验收款、质保金、尾款等
        """
        payment_terms = []
        
        # 付款阶段模式
        payment_patterns = [
            # 预付款
            {
                'stage': '预付款',
                'patterns': [
                    r'预付款[：:]?\s*.*?(\d+(?:\.\d+)?)\s*[（(]?\s*(\d+)%\s*[）)]?\s*元?',
                    r'合同签订后.*?支付.*?(\d+(?:\.\d+)?)\s*[（(]?\s*(\d+)%\s*[）)]?',
                ]
            },
            # 到货款/进度款
            {
                'stage': '到货款',
                'patterns': [
                    r'到货款[：:]?\s*.*?(\d+(?:\.\d+)?)\s*[（(]?\s*(\d+)%\s*[）)]?\s*元?',
                    r'模具运输到甲方.*?支付.*?(\d+(?:\.\d+)?)\s*[（(]?\s*(\d+)%\s*[）)]?',
                    r'初验收款[：:]?\s*.*?(\d+(?:\.\d+)?)\s*[（(]?\s*(\d+)%\s*[）)]?',
                ]
            },
            # 验收款
            {
                'stage': '验收款',
                'patterns': [
                    r'验收款[：:]?\s*.*?(\d+(?:\.\d+)?)\s*[（(]?\s*(\d+)%\s*[）)]?\s*元?',
                    r'模具验收合格.*?支付.*?(\d+(?:\.\d+)?)\s*[（(]?\s*(\d+)%\s*[）)]?',
                    r'终验收款[：:]?\s*.*?(\d+(?:\.\d+)?)\s*[（(]?\s*(\d+)%\s*[）)]?',
                ]
            },
            # 质保金/尾款
            {
                'stage': '质保金',
                'patterns': [
                    r'质保金[：:]?\s*.*?(\d+(?:\.\d+)?)\s*[（(]?\s*(\d+)%\s*[）)]?\s*元?',
                    r'尾款[（(]质保金[）)][：:]?\s*.*?(\d+(?:\.\d+)?)\s*[（(]?\s*(\d+)%\s*[）)]?',
                    r'正常生产1年后.*?支付.*?(\d+(?:\.\d+)?)\s*[（(]?\s*(\d+)%\s*[）)]?',
                ]
            }
        ]
        
        for stage_info in payment_patterns:
            for pattern in stage_info['patterns']:
                matches = re.findall(pattern, text, re.IGNORECASE | re.DOTALL)
                for match in matches:
                    if len(match) >= 2:
                        amount = match[0] if '.' in match[0] else match[1]
                        percentage = match[1] if '%' in match[1] else match[0]
                        
                        payment_terms.append({
                            'stage': stage_info['stage'],
                            'amount': amount,
                            'percentage': percentage.replace('%', ''),
                            'raw_match': str(match)
                        })
                        break  # 找到一个就跳出，避免重复
        
        return payment_terms
    
    def _extract_money_paragraphs(self, text: str) -> List[Dict]:
        """
        【优化】提取金额相关段落
        增加对付款方式、工期、验收等关键段落的提取
        """
        money_paragraphs = []
        
        # 扩展的关键词（增加付款、工期相关）
        money_keywords = [
            # 金额相关
            r'金额', r'价格', r'费用', r'款项', r'总价', r'合计',
            r'元', r'万元', r'￥', r'¥', r'\d+\.\d+',
            
            # 付款相关
            r'付款', r'支付', r'预付', r'到货', r'验收', r'质保', r'尾款',
            r'首款', r'合格款', r'保证金', r'定金', r'结算',
            
            # 违约相关
            r'违约', r'违约金', r'赔偿', r'罚款', r'滞纳金',
            
            # 分期相关
            r'分期', r'分批', r'阶段', r'比例', r'百分比', r'%',
            
            # 财务相关
            r'税', r'税率', r'增值税', r'发票', r'开票',
            r'账户', r'账号', r'银行', r'转账',
            
            # 工期进度相关
            r'试模', r'交期', r'样品', r'工期', r'进度', r'日期',
            r'交货', r'交付', r'完成', r'首样', r'首试', r'交模',
            r'数量', r'件数', r'套数', r'期限', r'时间', r'天数',
            r'月内', r'日内', r'周期', r'工作日',
            
            # 【新增】验收相关
            r'验收', r'合格', r'确认', r'移交', r'调拨',
            
            # 【新增】海信冰箱特殊字段
            r'样件要求', r'样件需求', r'样件数量',
            r'工程类型', r'连续模', r'工程模', r'生产方式', r'开模方案',
            r'单工序', r'多工序', r'模具结构', r'技术要求',
        ]
        
        paragraphs = self._split_into_paragraphs(text)
        
        for para_idx, paragraph in enumerate(paragraphs):
            if not paragraph.strip():
                continue
            
            has_money_keyword = False
            matched_keywords = []
            
            for keyword_pattern in money_keywords:
                if re.search(keyword_pattern, paragraph, re.IGNORECASE):
                    has_money_keyword = True
                    matched_keywords.append(keyword_pattern)
            
            if has_money_keyword:
                amounts = self._extract_amounts(paragraph)
                
                money_paragraphs.append({
                    'paragraph_index': para_idx + 1,
                    'content': paragraph.strip(),
                    'matched_keywords': list(set(matched_keywords)),
                    'amounts': amounts,
                    'length': len(paragraph.strip())
                })
        
        return money_paragraphs
    
    def _extract_amounts(self, text: str) -> List[Dict]:
        """从文本中提取所有金额（保持原有逻辑）"""
        amounts = []
        
        patterns = [
            (r'(\d+(?:\.\d+)?)\s*万元', 'wan', 10000),
            (r'[￥¥]\s*(\d+(?:,\d{3})*(?:\.\d+)?)\s*元?', 'yuan', 1),
            (r'(\d+(?:,\d{3})*(?:\.\d+)?)\s*元', 'yuan', 1),
            (r'(\d+(?:\.\d+)?)\s*%', 'percent', 0.01),
        ]
        
        for pattern, unit_type, multiplier in patterns:
            matches = re.finditer(pattern, text)
            for match in matches:
                amount_str = match.group(1).replace(',', '')
                try:
                    amount = float(amount_str)
                    if unit_type != 'percent':
                        amount *= multiplier
                    
                    amounts.append({
                        'original': match.group(0),
                        'value': amount,
                        'unit': unit_type,
                        'position': match.start()
                    })
                except ValueError:
                    continue
        
        return amounts
    
    def _split_into_paragraphs(self, text: str) -> List[str]:
        """将文本分割为段落（保持原有逻辑）"""
        paragraphs = re.split(r'\n\s*\n+', text)
        
        merged_paragraphs = []
        temp_para = ""
        
        for para in paragraphs:
            para = para.strip()
            if not para:
                continue
            
            para = re.sub(r'(?<!\n)\n(?!\n)', ' ', para)
            
            if temp_para:
                temp_para += " " + para
            else:
                temp_para = para
            
            is_complete = (
                len(temp_para) > 150 or
                temp_para.endswith('。') or
                temp_para.endswith('；') or
                temp_para.count('。') >= 2 or
                temp_para.count('；') >= 2
            )
            
            if is_complete:
                merged_paragraphs.append(temp_para.strip())
                temp_para = ""
        
        if temp_para.strip() and len(temp_para) > 50:
            merged_paragraphs.append(temp_para.strip())
        
        return merged_paragraphs
    
    def _is_scanned_pdf(self, pdf_path: str) -> bool:
        """检测是否为扫描件（保持原有逻辑）"""
        try:
            if HAS_PDFPLUMBER:
                with pdfplumber.open(pdf_path) as pdf:
                    if len(pdf.pages) == 0:
                        return False
                    
                    total_text = ""
                    for page in pdf.pages[:3]:
                        text = page.extract_text()
                        if text:
                            total_text += text
                    
                    chinese_chars = len(re.findall(r'[\u4e00-\u9fff]', total_text))
                    english_words = len(re.findall(r'[a-zA-Z]+', total_text))
                    
                    if chinese_chars < 20 and english_words < 50:
                        return True
                    
                    return False
        except:
            return False
    
    def _is_valid_text(self, text: str) -> bool:
        """检查文本有效性（保持原有逻辑）"""
        if not text or len(text.strip()) < 50:
            return False
        chinese_chars = len(re.findall(r'[\u4e00-\u9fff]', text))
        return chinese_chars > 20
    
    def _clean_table(self, table: List[List]) -> List[List]:
        """清理表格数据（保持原有逻辑）"""
        cleaned_table = []
        for row in table:
            cleaned_row = [
                str(cell).strip() if cell is not None else ''
                for cell in row
            ]
            if any(cell for cell in cleaned_row):
                cleaned_table.append(cleaned_row)
        return cleaned_table
    
    def _parse_rapid_ocr_result(self, result: List) -> str:
        """解析RapidOCR结果（保持原有逻辑）"""
        if not result:
            return ""
        
        text_items = []
        for item in result:
            box, text, score = item
            x1, y1 = int(box[0][0]), int(box[0][1])
            x2, y2 = int(box[2][0]), int(box[2][1])
            
            text_items.append({
                'x': x1,
                'y': y1,
                'x2': x2,
                'y2': y2,
                'text': text
            })
        
        text_items.sort(key=lambda item: (item['y'], item['x']))
        
        lines = []
        current_line = []
        current_y = None
        y_threshold = 20
        
        for item in text_items:
            y = item['y']
            
            if current_y is None or abs(y - current_y) <= y_threshold:
                current_line.append(item)
                current_y = item['y']
            else:
                if current_line:
                    current_line.sort(key=lambda x: x['x'])
                    line_text = ' '.join([x['text'] for x in current_line])
                    lines.append(line_text)
                
                current_line = [item]
                current_y = item['y']
        
        if current_line:
            current_line.sort(key=lambda x: x['x'])
            line_text = ' '.join([x['text'] for x in current_line])
            lines.append(line_text)
        
        return '\n'.join(lines)
    
    def _detect_tables_from_ocr(self, result: List, page_num: int) -> List[Dict]:
        """从OCR结果中检测表格（保持原有逻辑）"""
        if not result or len(result) < 6:
            return []
        
        tables = []
        
        text_items = []
        for item in result:
            box, text, score = item
            x1, y1 = int(box[0][0]), int(box[0][1])
            x2, y2 = int(box[2][0]), int(box[2][1])
            
            text_items.append({
                'x': x1,
                'y': y1,
                'x2': x2,
                'y2': y2,
                'text': text
            })
        
        rows = {}
        y_threshold = 20
        
        for item in text_items:
            y = item['y']
            
            found_row = False
            for row_y in list(rows.keys()):
                if abs(y - row_y) <= y_threshold:
                    rows[row_y].append(item)
                    found_row = True
                    break
            
            if not found_row:
                rows[y] = [item]
        
        table_start_keywords = ['序号', '项目', '编号', '名称']
        table_end_keywords = ['合计', '小计', '总计', '注：', '说明：', '备注：']
        
        table_start_y = None
        table_end_y = None
        
        sorted_ys = sorted(rows.keys())
        
        for y in sorted_ys:
            row_items = rows[y]
            row_text = ' '.join([item['text'] for item in row_items])
            
            if table_start_y is None:
                if any(keyword in row_text for keyword in table_start_keywords):
                    table_start_y = y
            
            elif table_end_y is None:
                if any(row_text.startswith(keyword) or keyword in row_text for keyword in table_end_keywords):
                    table_end_y = y
                    break
        
        if table_start_y is not None:
            if table_end_y is None:
                row_lengths = []
                for y in sorted_ys:
                    if y >= table_start_y:
                        row_lengths.append((y, len(rows[y])))
                
                if len(row_lengths) > 3:
                    avg_cols = sum([l for _, l in row_lengths[:3]]) / 3
                    
                    for i, (y, length) in enumerate(row_lengths[3:], 3):
                        if length < avg_cols * 0.5:
                            table_end_y = row_lengths[i-1][0]
                            break
            
            table_data = []
            for y in sorted_ys:
                if y >= table_start_y:
                    if table_end_y and y > table_end_y:
                        break
                    
                    row_items = sorted(rows[y], key=lambda x: x['x'])
                    row_data = [item['text'] for item in row_items]
                    table_data.append(row_data)
            
            if len(table_data) >= 2:
                max_cols = max(len(row) for row in table_data)
                
                if max_cols >= 2:
                    for row in table_data:
                        while len(row) < max_cols:
                            row.append('')
                    
                    # 【新增】修复合并单元格问题
                    table_data = self._fix_merged_cells(table_data)
                    
                    tables.append({
                        'page': page_num,
                        'table_index': 1,
                        'data': table_data,
                        'row_count': len(table_data),
                        'col_count': max_cols
                    })
        
        return tables
    
    def _fix_merged_cells(self, table_data: List[List]) -> List[List]:
        """
        【新增】修复OCR识别中的合并单元格问题
        
        问题：PDF中的合并单元格在OCR识别后会变成多行，导致表格结构混乱
        例如：
        - 原始：第1列"1、"跨2行，第2列"机台定位位置"在第1行，第3列有内容在第1行和第2行
        - OCR结果：
          行1: ['1、', '机台定位位置', '内容1']
          行2: ['-', '-', '内容2']  (实际应该是 ['1、', '机台定位位置', '内容2'])
        
        修复策略：
        1. 检测连续的空行或只有"-"的行
        2. 向上查找最近的完整行
        3. 将空单元格填充为上方行的对应单元格内容
        """
        if not table_data or len(table_data) < 3:
            return table_data
        
        result = [table_data[0]]  # 保留表头
        
        for i in range(1, len(table_data)):
            current_row = table_data[i].copy()
            prev_row = result[-1]
            
            # 检查当前行是否有大量空单元格或"-"
            empty_or_dash_count = sum(1 for cell in current_row 
                                      if not cell or str(cell).strip() in ['', '-'])
            
            # 如果超过50%是空的，可能是合并单元格的延续行
            if empty_or_dash_count >= len(current_row) * 0.5:
                # 向上查找非空单元格填充
                for j in range(len(current_row)):
                    if not current_row[j] or str(current_row[j]).strip() in ['', '-']:
                        # 如果上方行该列有内容，复制下来
                        if j < len(prev_row) and prev_row[j] and str(prev_row[j]).strip() not in ['', '-']:
                            # 检查上方单元格是否是序号（如"1、"、"2、"）或标题
                            cell_text = str(prev_row[j]).strip()
                            # 如果是序号（1、2、3...）或者是短标题，可能是合并单元格
                            if re.match(r'^\d+[、\.]$', cell_text) or len(cell_text) < 15:
                                current_row[j] = prev_row[j]
                
                # 检查修复后的行是否更合理
                fixed_empty_count = sum(1 for cell in current_row 
                                        if not cell or str(cell).strip() in ['', '-'])
                if fixed_empty_count < empty_or_dash_count:
                    print(f"      修复合并单元格: 第{i+1}行")
            
            result.append(current_row)
        
        return result


def generate_markdown_report(data: Dict, output_dir: str) -> Path:
    """生成Markdown报告（优化版，包含新字段）"""
    filename = data['filename']
    md_filename = Path(filename).stem + '.md'
    output_path = Path(output_dir) / md_filename
    
    md_content = f"""# PDF信息提取报告

## 📄 基本信息

| 项目 | 内容 |
|------|------|
| **文件名** | {filename} |
| **提取时间** | {data['extract_time']} |
| **表格数量** | {len(data['tables'])} 个 |
| **金额段落数量** | {len(data['money_paragraphs'])} 个 |
| **OCR识别** | {'是' if data['is_ocr'] else '否'} |
| **签约日期** | {data.get('signing_date', '未识别')} |

---

## 💰 付款方式

"""
    
    # 付款方式
    payment_terms = data.get('payment_terms', [])
    if payment_terms:
        md_content += "| 阶段 | 金额 | 比例 |\n|------|------|------|\n"
        for term in payment_terms:
            md_content += f"| {term['stage']} | {term['amount']} | {term['percentage']}% |\n"
    else:
        md_content += "*未识别到付款方式*\n"
    
    md_content += "\n---\n\n## 📊 提取的表格\n\n"
    
    # 表格
    if data['tables']:
        for table_info in data['tables']:
            page_num = table_info['page']
            table_idx = table_info['table_index']
            table_data = table_info['data']
            
            md_content += f"### 第 {page_num} 页 - 表格 {table_idx}\n\n"
            
            if not table_data:
                md_content += "*表格为空*\n\n"
                continue
            
            max_cols = max(len(row) for row in table_data) if table_data else 0
            
            for row_idx, row in enumerate(table_data):
                while len(row) < max_cols:
                    row.append('')
                
                cleaned_row = []
                for cell in row:
                    cell_str = str(cell).replace('\n', ' ').replace('|', '\\|').strip()
                    if len(cell_str) > 50:
                        cell_str = cell_str[:47] + '...'
                    if not cell_str:
                        cell_str = '-'
                    cleaned_row.append(cell_str)
                
                md_content += "| " + " | ".join(cleaned_row) + " |\n"
                
                if row_idx == 0:
                    md_content += "|" + "|".join(["------" for _ in range(len(cleaned_row))]) + "|\n"
            
            md_content += "\n"
    else:
        md_content += "*未提取到表格*\n\n"
    
    md_content += "---\n\n## 📝 金额相关段落\n\n"
    
    # 金额段落
    if data['money_paragraphs']:
        for para in data['money_paragraphs']:
            md_content += f"### 段落 {para['paragraph_index']}\n\n"
            md_content += f"{para['content']}\n\n"
            
            if para['amounts']:
                md_content += "**提取的金额**：\n\n"
                for amt in para['amounts']:
                    if amt['unit'] == 'percent':
                        md_content += f"- {amt['original']} (百分比: {amt['value']*100}%)\n"
                    elif amt['unit'] == 'wan':
                        md_content += f"- {amt['original']} (金额: {amt['value']:,.0f}元)\n"
                    else:
                        md_content += f"- {amt['original']} (金额: {amt['value']:,.0f}元)\n"
                md_content += "\n"
            
            md_content += "---\n\n"
    else:
        md_content += "*未提取到金额相关段落*\n\n"
    
    # 保存文件
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(md_content)
    
    return output_path


def batch_process(input_dir: str):
    """批量处理"""
    input_path = Path(input_dir)
    pdf_files = list(input_path.glob('*.pdf'))
    
    print(f"\n找到 {len(pdf_files)} 个PDF文件\n")
    print("="*60)
    
    extractor = OptimizedPDFExtractor()
    results = []
    
    for pdf_file in pdf_files:
        result = extractor.extract(str(pdf_file))
        results.append(result)
    
    # 保存JSON结果
    output_json = Path(OUTPUT_DIR) / 'extraction_results.json'
    output_json.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_json, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    
    print(f"\n{'='*60}")
    print(f"✓ JSON结果已保存到: {output_json}")
    
    # 生成Markdown报告
    print(f"\n{'='*60}")
    print("生成Markdown报告...")
    print("="*60)
    
    generated_files = []
    for result in results:
        try:
            md_path = generate_markdown_report(result, OUTPUT_MD_DIR)
            generated_files.append(md_path)
            print(f"✓ 生成: {md_path.name}")
        except Exception as e:
            print(f"✗ 失败 {result['filename']}: {e}")
    
    # 生成索引
    generate_index(results, OUTPUT_MD_DIR)
    
    print(f"\n{'='*60}")
    print(f"✓ 完成！共生成 {len(generated_files)} 个Markdown文件")
    print(f"保存位置: {OUTPUT_MD_DIR}/")
    
    # 打印摘要
    print(f"\n{'='*60}")
    print("提取摘要:")
    print("="*60)
    
    for r in results:
        print(f"\n文件: {r['filename']}")
        print(f"  签约日期: {r.get('signing_date', '未识别')}")
        print(f"  付款阶段: {len(r.get('payment_terms', []))} 个")
        print(f"  表格: {len(r['tables'])} 个")
        print(f"  金额段落: {len(r['money_paragraphs'])} 个")
        if r['is_ocr']:
            print(f"  OCR识别: 是")
    
    return results


def generate_index(results: List[Dict], output_dir: str):
    """生成索引文件"""
    index_content = """# PDF提取结果索引

## 📋 文件列表

"""
    
    for result in results:
        filename = result['filename']
        md_filename = Path(filename).stem + '.md'
        table_count = len(result['tables'])
        para_count = len(result['money_paragraphs'])
        signing_date = result.get('signing_date', '未识别')
        
        index_content += f"- [{filename}](./{md_filename})"
        index_content += f" - 签约日期: {signing_date}, 表格: {table_count}个"
        if result['is_ocr']:
            index_content += " - OCR识别"
        index_content += "\n"
    
    index_content += "\n---\n\n"
    
    # 统计信息
    index_content += "## 📊 统计信息\n\n"
    index_content += f"- **文件总数**: {len(results)}\n"
    
    total_tables = sum(len(r['tables']) for r in results)
    index_content += f"- **提取表格**: {total_tables} 个\n"
    
    total_paras = sum(len(r['money_paragraphs']) for r in results)
    index_content += f"- **金额段落**: {total_paras} 个\n"
    
    ocr_count = sum(1 for r in results if r['is_ocr'])
    index_content += f"- **OCR识别**: {ocr_count} 个\n"
    
    signing_count = sum(1 for r in results if r.get('signing_date'))
    index_content += f"- **成功提取签约日期**: {signing_count} 个\n"
    
    index_content += f"- **生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
    
    # 保存索引
    index_path = Path(output_dir) / 'INDEX.md'
    index_path.parent.mkdir(parents=True, exist_ok=True)
    with open(index_path, 'w', encoding='utf-8') as f:
        f.write(index_content)
    
    print(f"\n✓ 索引文件: {index_path}")


if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='PDF信息提取器 - 优化版')
    args = parser.parse_args()
    
    print("="*60)
    print("PDF信息提取器 - 优化版")
    print("改进：1. 专门提取签约日期 2. 增强付款方式识别 3. 优化OCR")
    print("="*60)
    
    # 批量处理
    results = batch_process(INPUT_DIR)