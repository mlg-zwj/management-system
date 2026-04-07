#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
完整PDF处理流程：OCR提取 → LLM分析 → Excel转换
"""

import sys
from pathlib import Path
from typing import Callable, Dict, List, Optional

# 导入PDF提取器和LLM分析器
from module_admin.service.pdf_extractor_simple import OptimizedPDFExtractor
from module_admin.service.contract_analysis_normalizer import ContractAnalysisNormalizer
from module_admin.service.llm_analyzer import LLMAnalyzer

# 配置
PROJECT_ROOT = Path(__file__).resolve().parents[3]
INPUT_DIR = PROJECT_ROOT / 'input'
EXCEL_OUTPUT_DIR = PROJECT_ROOT / 'output'


def _notify_progress(progress_callback: Optional[Callable[[str], None]], message: str) -> None:
    if not progress_callback or not message:
        return
    try:
        progress_callback(message)
    except Exception:
        # Progress updates should never break the import workflow.
        pass


def _resolve_common_fields(data: Dict) -> Dict:
    common_fields = data.get('通用字段', {})
    if isinstance(common_fields, dict) and common_fields:
        return common_fields

    field_keys = ['合同编号', '甲方名称', '乙方名称', '签约日期', '合同总金额', '增值税税率', '付款方式', '质保期', '模具产权归属']
    resolved = {key: data.get(key, '') for key in field_keys}
    return resolved


def _resolve_contract_type_data(data: Dict) -> Dict:
    contract_type_data = data.get('合同类型', {})
    if isinstance(contract_type_data, dict) and contract_type_data:
        return contract_type_data

    contract_type_data = data.get('contract_type', {})
    if isinstance(contract_type_data, dict) and contract_type_data:
        customer = contract_type_data.get('customer', '')
        business = contract_type_data.get('business', '')
        return {'客户': customer, '业务': business}

    return {}


def _resolve_mold_rows(data: Dict, contract_type: str) -> list[Dict]:
    if '新模' in contract_type:
        new_mold_fields = data.get('新模开发专项字段', {})
        if isinstance(new_mold_fields, dict) and isinstance(new_mold_fields.get('表格数据'), list):
            return [row for row in new_mold_fields.get('表格数据', []) if isinstance(row, dict)]
        if isinstance(data.get('表格数据'), list):
            return [row for row in data.get('表格数据', []) if isinstance(row, dict)]
    elif '改模' in contract_type:
        reform_fields = data.get('改模专项字段', {})
        if isinstance(reform_fields, dict) and isinstance(reform_fields.get('表格数据'), list):
            return [row for row in reform_fields.get('表格数据', []) if isinstance(row, dict)]
    elif '备模' in contract_type:
        spare_fields = data.get('备模专项字段', {})
        if isinstance(spare_fields, dict) and isinstance(spare_fields.get('表格数据'), list):
            return [row for row in spare_fields.get('表格数据', []) if isinstance(row, dict)]

    return []


def ensure_dirs():
    """确保输出目录存在"""
    Path(EXCEL_OUTPUT_DIR).mkdir(parents=True, exist_ok=True)





def ocr_extract(pdf_path: str) -> Optional[List[Dict]]:
    """执行OCR提取"""
    print("=" * 60)
    print("[步骤1] OCR提取PDF内容")
    print("=" * 60)
    
    try:
        print(f"\n处理文件: {pdf_path}\n")
        print("=" * 60)
        
        extractor = OptimizedPDFExtractor()
        result = extractor.extract(pdf_path)
        
        if not result:
            print("✗ OCR提取失败：未生成结果")
            return None
        
        print(f"\n{'=' * 60}")
        print(f"✓ OCR提取完成")
        return [result]
        
    except Exception as e:
        print(f"✗ OCR提取失败: {e}")
        return None


def llm_analyze(ocr_results: List[Dict], llm_base_url: str = None, llm_api_key: str = None, llm_model: str = None) -> Optional[List[Dict]]:
    """执行LLM分析"""
    print("\n" + "=" * 60)
    print("[步骤2] LLM智能分析")
    print("=" * 60)
    
    if not ocr_results:
        print("✗ OCR结果为空")
        return None
    
    print(f"✓ 读取OCR结果: {len(ocr_results)} 个合同")
    
    # 直接调用LLMAnalyzer
    try:
        print(f"  → 初始化LLM分析器...")
        analyzer = LLMAnalyzer(
            base_url=llm_base_url,
            api_key=llm_api_key,
            model=llm_model
        )
        
        print(f"  → 开始分析...")
        analyzed_results = analyzer.batch_analyze(ocr_results)
        analyzed_results = ContractAnalysisNormalizer.normalize_analysis_results(analyzed_results)
        
        if not analyzed_results:
            print("✗ LLM分析失败：未生成结果")
            return None
        
        # 从分析结果中获取合同编号
        contract_number = "unknown"
        if analyzed_results and len(analyzed_results) > 0:
            first_contract = analyzed_results[0]
            # 检查通用字段
            if '通用字段' in first_contract:
                common_fields = first_contract['通用字段']
                if isinstance(common_fields, dict):
                    contract_number = common_fields.get('合同编号', 'unknown')
            # 检查顶层
            if contract_number == "unknown":
                contract_number = first_contract.get('合同编号', 'unknown')
            # 清理合同编号（移除非法字符）
            if contract_number != "unknown":
                invalid_chars = ['<', '>', ':', '"', '/', '\\', '|', '?', '*']
                for char in invalid_chars:
                    contract_number = contract_number.replace(char, '_')
        
        print(f"✓ LLM分析完成")
        print(f"  合同编号: {contract_number}")
        print(f"  分析合同数: {len(analyzed_results)}")
        return analyzed_results
        
    except Exception as e:
        print(f"✗ LLM分析失败: {e}")
        return None


def json_to_excel(analyzed_results: List[Dict], output_dir: str = None) -> Optional[str]:
    """将LLM分析结果转换为Excel"""
    print("\n" + "=" * 60)
    print("[步骤3] 生成Excel表格")
    print("=" * 60)
    
    if not analyzed_results:
        print("✗ LLM分析结果为空")
        return None

    analyzed_results = ContractAnalysisNormalizer.normalize_analysis_results(analyzed_results)
    
    print(f"✓ 读取LLM结果: {len(analyzed_results)} 个合同")
    
    # 从分析结果中获取合同编号用于命名
    contract_number = "unknown"
    if analyzed_results and len(analyzed_results) > 0:
        first_contract = analyzed_results[0]
        # 检查通用字段
        if '通用字段' in first_contract:
            common_fields = first_contract['通用字段']
            if isinstance(common_fields, dict):
                contract_number = common_fields.get('合同编号', 'unknown')
        # 检查顶层
        if contract_number == "unknown":
            contract_number = first_contract.get('合同编号', 'unknown')
        # 清理合同编号（移除非法字符）
        if contract_number != "unknown":
            invalid_chars = ['<', '>', ':', '"', '/', '\\', '|', '?', '*']
            for char in invalid_chars:
                contract_number = contract_number.replace(char, '_')
    print(f"  合同编号: {contract_number}")
    
    # 确定输出目录
    if output_dir:
        excel_output_path = Path(output_dir)
    else:
        excel_output_path = Path(EXCEL_OUTPUT_DIR)
    
    # 确保目录存在
    excel_output_path.mkdir(parents=True, exist_ok=True)
    
    # 准备数据
    contract_summary = []
    all_payments = []
    all_molds = []
    
    for data in analyzed_results:
        # 安全获取通用字段
        common_fields = _resolve_common_fields(data)
        if not isinstance(common_fields, dict):
            common_fields = {}
        
        # 安全获取合同类型
        contract_type_data = _resolve_contract_type_data(data)
        if not isinstance(contract_type_data, dict):
            contract_type_data = {}
        
        # 合同信息
        contract_info = {
            '合同编号': common_fields.get('合同编号', ''),
            '客户类型': contract_type_data.get('客户', ''),
            '业务类型': contract_type_data.get('业务', ''),
            '甲方名称': common_fields.get('甲方名称', ''),
            '乙方名称': common_fields.get('乙方名称', ''),
            '签约日期': common_fields.get('签约日期', ''),
            '合同总金额': common_fields.get('合同总金额', ''),
            '增值税税率': common_fields.get('增值税税率', ''),
            '质保期': common_fields.get('质保期', ''),
            '模具产权归属': common_fields.get('模具产权归属', ''),
        }
        contract_summary.append(contract_info)
        
        # 付款计划
        payments = common_fields.get('付款方式', [])
        if isinstance(payments, list):
            for payment in payments:
                all_payments.append({
                    '合同编号': common_fields.get('合同编号', ''),
                    '付款阶段': payment.get('阶段', '') if isinstance(payment, dict) else '',
                    '付款比例': payment.get('比例', '') if isinstance(payment, dict) else '',
                    '付款金额': payment.get('金额', '') if isinstance(payment, dict) else '',
                    '付款条件': payment.get('条件', '') if isinstance(payment, dict) else '',
                })
        
        # 模具明细
        contract_type = contract_type_data.get('业务', '')
        if '新模' in contract_type:
            molds = _resolve_mold_rows(data, contract_type)
            for mold in molds:
                all_molds.append({
                    '合同编号': common_fields.get('合同编号', ''),
                    '序号': mold.get('序号', ''),
                    '项目编码': mold.get('项目编码', ''),
                    '产品型号': mold.get('产品型号', ''),
                    '零件名称': mold.get('零件名称', ''),
                    '零件图号': mold.get('零件图号', ''),
                    '物料号': mold.get('物料号', ''),
                    '客户模具编号': mold.get('客户模具编号', ''),
                    '型腔数': mold.get('型腔数', ''),
                    '模具材料': mold.get('模具材料', ''),
                    '设备吨位': mold.get('设备吨位', ''),
                    '模具寿命': mold.get('模具寿命', ''),
                    '免费样件数量': mold.get('免费样件数量', ''),
                    '单价': mold.get('单价', ''),
                })
        elif '改模' in contract_type:
            molds = _resolve_mold_rows(data, contract_type)
            for mold in molds:
                all_molds.append({
                    '合同编号': common_fields.get('合同编号', ''),
                    '序号': mold.get('序号', ''),
                    '原模具编号': mold.get('原模具编号', ''),
                    '零件名称': mold.get('零件名称', ''),
                    '零件图号': mold.get('零件图号', ''),
                    '改模内容': mold.get('改模内容', ''),
                    '改模费用': mold.get('改模费用', ''),
                })
        elif '备模' in contract_type:
            molds = _resolve_mold_rows(data, contract_type)
            for mold in molds:
                all_molds.append({
                    '合同编号': common_fields.get('合同编号', ''),
                    '序号': mold.get('序号', ''),
                    '首模关联编号': mold.get('首模关联编号', ''),
                    '零件名称': mold.get('零件名称', ''),
                    '零件图号': mold.get('零件图号', ''),
                })
    
    # 使用合同编号生成Excel文件
    output_file = excel_output_path / f"合同分析结果_{contract_number}.xlsx"
    
    try:
        import pandas as pd
        
        with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
            # 合同信息汇总
            if contract_summary:
                df_contract = pd.DataFrame(contract_summary)
                df_contract.to_excel(writer, sheet_name='合同信息汇总', index=False)
                # 调整列宽
                worksheet = writer.sheets['合同信息汇总']
                for column in worksheet.columns:
                    max_length = 0
                    column_letter = column[0].column_letter
                    for cell in column:
                        try:
                            if len(str(cell.value)) > max_length:
                                max_length = len(str(cell.value))
                        except:
                            pass
                    adjusted_width = min(max_length + 2, 50)
                    worksheet.column_dimensions[column_letter].width = adjusted_width
                print(f"✓ 合同信息汇总: {len(contract_summary)} 条")
            
            # 付款计划
            if all_payments:
                df_payment = pd.DataFrame(all_payments)
                df_payment.to_excel(writer, sheet_name='付款计划', index=False)
                # 调整列宽
                worksheet = writer.sheets['付款计划']
                for column in worksheet.columns:
                    max_length = 0
                    column_letter = column[0].column_letter
                    for cell in column:
                        try:
                            if len(str(cell.value)) > max_length:
                                max_length = len(str(cell.value))
                        except:
                            pass
                    adjusted_width = min(max_length + 2, 60)
                    worksheet.column_dimensions[column_letter].width = adjusted_width
                print(f"✓ 付款计划: {len(all_payments)} 条")
            
            # 模具明细
            if all_molds:
                df_mold = pd.DataFrame(all_molds)
                df_mold.to_excel(writer, sheet_name='模具明细', index=False)
                # 调整列宽
                worksheet = writer.sheets['模具明细']
                for column in worksheet.columns:
                    max_length = 0
                    column_letter = column[0].column_letter
                    for cell in column:
                        try:
                            if len(str(cell.value)) > max_length:
                                max_length = len(str(cell.value))
                        except:
                            pass
                    adjusted_width = min(max_length + 2, 40)
                    worksheet.column_dimensions[column_letter].width = adjusted_width
                print(f"✓ 模具明细: {len(all_molds)} 条")
        
        print(f"\n✓ Excel文件已生成: {output_file}")
        return str(output_file)
    except Exception as e:
        print(f"✗ 生成Excel失败: {e}")
        return None


def process_pdf(
    pdf_path: str,
    llm_base_url: str = None,
    llm_api_key: str = None,
    llm_model: str = None,
    progress_callback: Optional[Callable[[str], None]] = None,
) -> Optional[str]:
    """
    处理PDF文件的完整流程
    
    参数:
        pdf_path: PDF文件路径
        llm_base_url: LLM基础URL
        llm_api_key: LLM API密钥
        llm_model: LLM模型名称
    
    返回:
        Excel文件路径，失败返回None
    """
    print("=" * 80)
    print("PDF智能分析全流程")
    print("=" * 80)
    print("流程: OCR提取 → LLM分析 → Excel转换")
    print("=" * 80)
    _notify_progress(progress_callback, f'已加载PDF文件：{Path(pdf_path).name}')
    
    # 确保目录存在
    ensure_dirs()
    
    # 执行OCR提取
    _notify_progress(progress_callback, '正在进行OCR处理...')
    ocr_results = ocr_extract(pdf_path)
    if not ocr_results:
        _notify_progress(progress_callback, 'OCR处理失败，无法继续导入。')
        print("\n✗ 流程终止：OCR提取失败")
        return None
    
    # 执行LLM分析
    _notify_progress(progress_callback, 'OCR处理完成，正在进行LLM智能分析...')
    analyzed_results = llm_analyze(ocr_results, llm_base_url, llm_api_key, llm_model)
    if not analyzed_results:
        _notify_progress(progress_callback, 'LLM智能分析失败，无法继续导入。')
        print("\n✗ 流程终止：LLM分析失败")
        return None
    
    # 执行Excel转换
    _notify_progress(progress_callback, 'LLM智能分析完成，正在生成Excel导入文件...')
    excel_file = json_to_excel(analyzed_results)
    if not excel_file:
        _notify_progress(progress_callback, 'Excel生成失败，无法继续导入。')
        print("\n✗ 流程终止：Excel转换失败")
        return None
    _notify_progress(progress_callback, f'Excel导入文件已生成：{Path(excel_file).name}')
    
    # 显示结果
    print("\n" + "=" * 80)
    print("✓ 全流程完成！")
    print("=" * 80)
    print("生成的文件:")
    print(f"  Excel表格: {excel_file}")
    print("=" * 80)
    
    return excel_file

if __name__ == "__main__":
    LLM_BASE_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    LLM_MODEL = "qwen3-max"
    LLM_API_KEY = "sk-3b116e101f244f3e88ebf88f5d712408"  # 本地模型不需要真实API Key
    process_pdf("D:/PythonProject/management-system/input/20260321_153145_BXYZCG25083510Z  淮河双系统5套钣金模具+88万元.pdf", LLM_BASE_URL, LLM_API_KEY, LLM_MODEL)
   
