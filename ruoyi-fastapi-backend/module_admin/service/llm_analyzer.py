#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
大模型分析器 - 分析PDF提取内容并按需求文档格式整理
"""

import json
import os
from pathlib import Path
from typing import Dict, List
from openai import OpenAI

from module_admin.service.contract_analysis_normalizer import ContractAnalysisNormalizer
from module_admin.service.contract_table_candidate_service import ContractTableCandidateService
from module_admin.service.contract_table_layout_cleaner import ContractTableLayoutCleaner

# 大模型配置
LLM_BASE_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1"
LLM_MODEL = "qwen3-max"
LLM_API_KEY = "sk-3b116e101f244f3e88ebf88f5d712408"  # 本地模型不需要真实API Key

# 输入输出路径
PROJECT_ROOT = Path(__file__).resolve().parents[3]
EXTRACTION_RESULT = PROJECT_ROOT / "output" / "simple_extraction" / "extraction_results.json"
REQUIREMENT_DOC = PROJECT_ROOT / "input" / "瑞利杰模具需求文档-修改后.docx"
OUTPUT_DIR = PROJECT_ROOT / "output" / "llm_analysis"


class LLMAnalyzer:
    """大模型分析器"""
    
    def __init__(self, base_url: str = None, api_key: str = None, model: str = None):
        """初始化大模型客户端"""
        self.client = OpenAI(
            base_url=base_url or LLM_BASE_URL,
            api_key=api_key or LLM_API_KEY
        )
        self.model = model or LLM_MODEL
        
        # 读取需求文档
        self.requirement_text = self._read_requirement_doc()
    
    def _read_requirement_doc(self) -> str:
        """读取需求文档内容"""
        try:
            from docx import Document
            doc = Document(REQUIREMENT_DOC)
            text = '\n'.join([p.text for p in doc.paragraphs if p.text.strip()])
            print(f"OK 成功读取需求文档: {len(text)} 字符")
            return text
        except Exception as e:
            print(f"警告: 无法读取需求文档: {e}")
            print("  将使用默认字段模板")
            return self._get_default_template()
    
    def _get_default_template(self) -> str:
        """默认字段模板"""
        return """
        合同信息提取字段：
        
        通用字段：
        - 合同编号
        - 甲方名称、乙方名称
        - 签约日期
        - 合同总金额（含税/不含税）
        - 增值税税率
        - 付款方式（预付款、到货款、验收款、质保金等）
        - 质保期
        - 模具产权归属
        
        新模开发专项字段：
        - 项目编码
        - 产品型号
        - 零件名称、零件图号
        - 物料号/物料编码
        - 模具编号
        - 型腔数
        - 模具材料
        - 设备吨位
        - 模具寿命
        - 首样日期、交模日期
        - 免费样件数量
        
        改模专项字段：
        - 原模具编号
        - 改模内容
        - 改模完成期限
        - 改模费用构成
        
        备模专项字段：
        - 首模关联编号
        - 备模降价比例
        - 备模交付周期
        """
    
    def _call_llm(self, messages: List[Dict], temperature: float = 0.1) -> str:
        """调用大模型"""
        try:
            print(f"  -> 调用大模型: {self.model}")
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                max_tokens=8000
            )
            
            result = response.choices[0].message.content.strip()
            print(f"  OK 大模型响应: {len(result)} 字符")
            return result
            
        except Exception as e:
            print(f"  ERROR 大模型调用失败: {e}")
            return ""
    
    def analyze_single_pdf(self, pdf_data: Dict) -> Dict:
        """
        分析单个PDF的提取结果
        
        参数:
            pdf_data: PDF提取结果，包含tables和money_paragraphs
        
        返回:
            结构化的合同信息
        """
        filename = pdf_data['filename']
        print(f"\n分析: {filename}")
        
        # 1. 判断客户类型和业务类型
        contract_type = self._identify_contract_type(pdf_data)
        print(f"  识别类型: {contract_type}")
        
        # 2. 提取结构化信息
        structured_info = self._extract_structured_info(pdf_data, contract_type)
        structured_info = ContractTableCandidateService.repair_structured_info(
            structured_info=structured_info,
            pdf_data=pdf_data,
            contract_type=contract_type,
        )
        structured_info = ContractAnalysisNormalizer.normalize_analysis_result(structured_info)
        
        # 3. 添加元数据
        structured_info['filename'] = filename
        structured_info['contract_type'] = contract_type
        structured_info['extract_time'] = pdf_data.get('extract_time', '')
        
        return structured_info
    
    def _identify_contract_type(self, pdf_data: Dict) -> Dict:
        """
        识别合同类型（客户+业务类型）
        
        返回:
            {
                'customer': '海信/海尔/创维/小天鹅/其他',
                'business': '新模开发/备模制作/模具改模/其他'
            }
        """
        # 构建提示词
        # 提取前500字符的文本用于判断
        sample_text = ""
        for para in pdf_data.get('money_paragraphs', [])[:3]:
            sample_text += para['content'][:200] + "\n"
        
        prompt = f"""请分析以下合同内容，判断：
1. 客户类型：海信、海尔、南京创维、无锡小天鹅、其他
2. 业务类型：新模开发、备模制作、模具改模、其他

合同内容片段：
{sample_text[:1000]}

请以JSON格式返回：
{{
    "customer": "客户名称",
    "business": "业务类型"
}}
"""
        
        messages = [{"role": "user", "content": prompt}]
        response = self._call_llm(messages)
        
        # 解析响应
        try:
            # 提取JSON
            import re
            json_match = re.search(r'\{[^}]+\}', response)
            if json_match:
                result = json.loads(json_match.group(0))
                
                # 后处理：检查是否包含"海达诚"关键词（海尔的采购公司）
                if "海达诚" in sample_text:
                    result['customer'] = "海尔"
                    print(f"  -> 补充检测：发现'海达诚'关键词，客户修正为'海尔'")
                
                return result
        except:
            pass
        
        # 默认返回
        return {"customer": "未识别", "business": "未识别"}
    
    def _extract_structured_info(self, pdf_data: Dict, contract_type: Dict) -> Dict:
        """
        提取结构化信息 - 优化版
        利用pdf_extractor新增的 signging_date 和 payment_terms 字段
        """
    
        # 准备输入数据
        tables_text = self._format_tables(pdf_data.get('tables', []))
        paragraphs_text = self._format_paragraphs(pdf_data.get('money_paragraphs', []))
    
        # 【优化】直接使用已提取的签约日期和付款方式
        pre_extracted = {
        'signing_date': pdf_data.get('signing_date'),
        'payment_terms': pdf_data.get('payment_terms', [])
        }
        
        customer = contract_type.get('customer', '未识别')
        business = contract_type.get('business', '未识别')
        field_template = self._get_field_template(business, customer)
    
        # 构建提示词 - 明确告知LLM已预提取的字段
        prompt = f"""你是一个专业的合同信息提取专家。请从以下合同内容中提取关键信息。

    **合同类型**：
    - 客户：{contract_type.get('customer', '未识别')}
    - 业务：{business}

    **已预提取的关键信息**（请核实并补充细节）：
    - 签约日期：{pre_extracted['signing_date'] or '待提取'}
    - 付款阶段：{len(pre_extracted['payment_terms'])} 个阶段已识别

    **需要提取的字段**：
    {field_template}

    **需求文档参考**：
    {self.requirement_text[:2000]}

    **特别说明（针对不同客户的特殊字段）**：
    
    【重要提示】T1交期识别规则（适用于所有海信合同）：
    - 【关键】只有在合同中明确提到"第一次试模"、"首次试模"、"T1试模"等关键词，并且有具体的日期时，才提取T1交期
    - 在合同文本中查找"第一次试模"、"首次试模"、"第一次试模"等关键词
    - 提取该关键词前后的日期信息，格式为YYYY-MM-DD
    - 示例1："乙方在2025年8月10日前进行模具第一次试模" → T1交期为"2025-08-10"
    - 示例2："乙方在 2025 年 8 月 10 日前进行模具第一次试模" → T1交期为"2025-08-10"
    - 示例3："2025年8月10日前第一次试模" → T1交期为"2025-08-10"
    - 【关键】如果合同中只提到"首试工期XX天"、"合格工期XX天"等相对时间，没有具体的试模日期，则T1交期填写"未找到"
    - 【关键】不要将签约日期、合同签署日期当作T1交期
    - 注意：日期可能在关键词之前或之后，要灵活识别
    
    1. 海信冰箱有限公司（开模合同）：
       - 工程类型：【重要】工程类型只有两种值："连续模"或"工程模"
         * 判断规则（按优先级）：
           1. 如果文档中任何地方提到"连续模"、"连续模生产方式"、"连续模开模方案"、"连续模结构"等关键词，返回"连续模"
           2. 如果文档中没有提到"连续模"，但提到"工程模"、"单工序模"、"单工序"等关键词，返回"工程模"
           3. 如果两者都没有明确提到，返回"未找到"
         * 示例1："待加工备模时考虑使用连续模生产方式" → 返回"连续模"
         * 示例2："优先考虑使用单工序模具" 且没有提到连续模 → 返回"工程模"
         * 示例3：完全没有提到模具类型 → 返回"未找到"
       - 工程数量：【重要】只有在合同中明确提到时才提取
         * 在"第一条、项目内容"中查找模具套数（如"本批设计制造模具1套"）
         * 如果找不到明确的套数信息，返回"未找到"
       - 样件要求：【重要】只有在合同中明确提到时才提取
         * 在"合同表格内容"中查找技术协议表格的"样件要求"列
         * 如果表格中没有"样件要求"列或该列为空，返回"未找到"
         * 不要提取试模验收标准（如"首批连续生产500件"），那是验收要求不是样件要求
       - T1交期：在"第三条、模具制作进度"中查找"第一次试模"的日期
    
    2. 海信容声（扬州）冰箱有限公司（开模合同）：
       - 工程类型：【重要】工程类型只有两种值："连续模"或"工程模"
         * 判断规则同上（优先识别"连续模"，其次识别"工程模"，都没有则"未找到"）
       - 工程数量：【重要】只有在合同中明确提到时才提取
         * 在"第一条"中查找模具套数（如"甲方委托乙方对以下5副模具..."）
         * 如果找不到明确的套数信息，返回"未找到"
       - 样件要求：在技术协议表格的"样件要求"列查找，找不到返回"未找到"
       - T1交期：在"第三条、设计制作工作进度"中查找"第一次试模"或"首次试模"的日期
         示例："乙方在2025年8月10日前进行模具第一次试模" → T1交期为"2025-08-10"
    
    3. 海信容声（扬州）冰箱有限公司（改模合同）：
       - T1交期：在"第三条、设计制作工作进度"中查找改模完成日期（如"...之前完成改模"）
    
    4. 南京创维家用电器有限公司：
       - 【重要】由于OCR识别问题，表格结构混乱，请从段落文本中提取表格信息
       - 在"第二条合同主要内容"段落中查找表格数据
       - 正确的数据提取示例：
         段落文本包含："F41120005/ 550欧系前门板备模（大小门） 大小门共10序 1 50 1050000 1050000 F41120007"
         应提取为一个对象，包含以下字段：
         序号=1, 零件名称="550欧系前门板备模（大小门）", 零件图号="F41120005/F41120007",
         模具说明="大小门共10序", 模具数量=1, 模具寿命="50万次", 模具单价="1050000元", 模具总价="1050000元"
       - 【关键】零件图号如果有多个（如F41120005和F41120007），要合并为"F41120005/F41120007"，不要拆分成多行
       - 【关键】模具数量通常是1副
       - 【关键】从段落文本中识别数字序列：零件图号、零件名称、模具说明、模具数量、模具寿命、模具单价、模具总价
       - T1交期：在"第二条、合同主要内容"的"工期要求"中查找试制样品送达日期
       - 样件要求：在"第六条、模具验收与交付"中查找"首批样件"和"完全合格样件"的数量

    **合同表格内容**：
    {tables_text[:8000]}

    **合同金额相关段落**：
    {paragraphs_text[:5000]}

    **提取要求**：
    1. 优先使用已预提取的信息，但需核实准确性
    2. 严格按照字段模板提取信息
    3. 如果某个字段在合同中找不到，标注为"未找到"
    4. 【重要】合同总金额：保留原始单位，不要转换
       - 如果合同中是"17.5万元"，就返回"17.5万元"
       - 如果合同中是"175000元"，就返回"175000元"
       - 不要统一转换为元或万元
    5. 日期统一格式为YYYY-MM-DD
    6. 付款方式要详细列出每个阶段的比例、金额和条件
    7. 【重要】签约日期通常在合同最后一页的印章区域，格式如"2020.11.25"或"2020年11月25日"
    8. 【重要】表格数据提取规则：
       - 【关键】表格中的每一行数据都要提取，不要遗漏任何一行
       - 【关键】如果表格有23行，就要提取23个零件的所有信息
       - 【关键】序号连续性检查：
         * 提取完表格数据后，检查序号是否连续（如1、2、3、4...）
         * 如果发现序号不连续（如1、2、4，缺少3），说明有数据缺失
         * 必须从"合同金额相关段落"中查找缺失序号的数据并补充
         * 示例：如果表格只有序号1、2、4，必须在段落中查找序号3的数据（零件名称、单价等）
       - 【关键】表格数据输出格式：
         * 将表格数据整合为一个对象数组，每个对象包含该行的所有字段
         * 示例格式（注意：这是示例，实际要提取所有行）：
           "表格数据": [
             第1行对象包含: 序号、零件名称、零件图号、物料号、模具编号、型腔数、模具材料、设备吨位、模具寿命、免费样件数量、单价等,
             第2行对象包含: 序号、零件名称、零件图号、物料号、模具编号、型腔数、模具材料、设备吨位、模具寿命、免费样件数量、单价等,
             ...依此类推
           ]
       - 【关键】合并单元格处理规则（特别是单价列）：
         * 表格中的"单价"列经常有合并单元格的情况
         * 示例：序号1-5的控制板盒盖（5个工序）共用一个单价10万元，只在第1行显示
         * 示例：序号6-10的压缩机支撑板（5个工序）共用一个单价19万元，只在第6行显示
         * 示例：序号11-16的中前梁（6个工序）共用一个单价22万元，只在第11行显示
         * 示例：序号17-20的箱底顶板（4个工序）共用一个单价22万元，只在第17行显示
         * 示例：序号21-23的侧板加强铁（3个工序）共用一个单价15万元，只在第21行显示
         * 【处理方法】当某一行的单价为空或null时，向上查找同一零件组（相同零件名称前缀）的第一行，使用该行的单价
         * 【识别零件组】通过零件名称的前缀识别（如"控制板盒盖"、"压缩机支撑板"、"中前梁"等，去掉括号内的工序编号）
       - 【关键】字段级多值处理规则：
         * 不要看到"/"就自动拆分，必须先判断字段语义
         * 客户模具编号/模具编号：如果一个单元格中包含多个编号（如"A01/B01/C01"），默认理解为多个模具实体，可以拆分为多行对象
         * 项目编码、物料号：只有在它们本身也是多值，并且数量与客户模具编号/模具编号一致时，才同步一一对应拆分
         * 零件图号：默认保留原字符串，不因包含"/"自动拆分；只有合同文本明确表示它代表多条独立记录时才拆分
         * 零件名称、产品型号、模具材料、设备吨位、模具寿命、免费样件数量、单价：默认按当前行共享，不因客户模具编号拆分而再拆字段值
         * 如果多个可拆字段的数量不一致（例如客户模具编号有5个、项目编码有2个），不要强行拆分，保留原值并优先保证字段内容准确
         * 如果无法判断是否应拆分，优先保留原字符串，不要臆造行数
        - 保持表格数据的完整性和一一对应关系
        - 【关键】不要删减、不要合并、不要去重，逐行提取所有数据
        - 【关键】不要将表格数据拆分成多个独立的数组（如"零件名称"数组、"物料号"数组等），而是保持为完整的对象数组
    9. 【重要】T1交期识别：
       - 查找"第一次试模"、"首次试模"、"第一次试模"等关键词
       - 示例："乙方在2025年8月10日前进行模具第一次试模" → T1交期为"2025-08-10"
       - 示例："乙方在 2025 年 8 月 10 日前进行模具第一次试模" → T1交期为"2025-08-10"
    10. 以JSON格式返回结果

    请返回JSON格式的提取结果：
    """
        
        messages = [{"role": "user", "content": prompt}]
        response = self._call_llm(messages, temperature=0.1)
        
        # 解析响应
        try:
            # 提取JSON
            import re
            json_match = re.search(r'\{[\s\S]*\}', response)
            if json_match:
                result = json.loads(json_match.group(0))
                
                # 【工程类型后处理】针对海信合同，确保工程类型的准确性
                if "海信" in customer:
                    # 在所有段落文本中搜索关键词
                    full_text = paragraphs_text
                    has_continuous = "连续模" in full_text
                    has_engineering = "工程模" in full_text or "单工序" in full_text
                    
                    # 确定正确的工程类型
                    correct_type = None
                    if has_continuous:
                        correct_type = "连续模"
                    elif has_engineering:
                        correct_type = "工程模"
                    
                    if correct_type:
                        # 查找工程类型字段的位置并修正
                        # 可能在顶层，也可能在专项字段中
                        eng_type_updated = False
                        
                        # 检查顶层
                        if '工程类型' in result:
                            if result['工程类型'] != correct_type:
                                result['工程类型'] = correct_type
                                print(f"  -> 补充检测：工程类型修正为'{correct_type}'")
                            eng_type_updated = True
                        
                        # 检查海信冰箱专项字段
                        if '海信冰箱有限公司专项字段' in result:
                            hx_fields = result['海信冰箱有限公司专项字段']
                            if isinstance(hx_fields, dict) and '工程类型' in hx_fields:
                                if hx_fields['工程类型'] != correct_type:
                                    hx_fields['工程类型'] = correct_type
                                    print(f"  -> 补充检测：海信冰箱专项字段中的工程类型修正为'{correct_type}'")
                                eng_type_updated = True
                        
                        # 检查海信容声专项字段
                        if '海信容声（扬州）冰箱有限公司专项字段' in result:
                            rs_fields = result['海信容声（扬州）冰箱有限公司专项字段']
                            if isinstance(rs_fields, dict) and '工程类型' in rs_fields:
                                if rs_fields['工程类型'] != correct_type:
                                    rs_fields['工程类型'] = correct_type
                                    print(f"  -> 补充检测：海信容声专项字段中的工程类型修正为'{correct_type}'")
                                eng_type_updated = True

                
                # 额外提取工期进度信息
                schedule_info = self._extract_schedule_info(pdf_data)
                if schedule_info:
                    result['工期进度信息'] = schedule_info
                
                return result
        except Exception as e:
            print(f"  警告: JSON解析失败: {e}")
        
        # 如果解析失败，返回原始文本
        return {
            "raw_response": response,
            "parse_error": "JSON解析失败，请查看raw_response"
        }
    
    def _get_field_template(self, business_type: str, customer: str = "") -> str:
        """根据业务类型和客户获取字段模板"""
        
        common_fields = """
通用字段：
- 合同编号
- 甲方名称
- 乙方名称
- 签约日期
- 合同总金额（保留原始单位：万元或元）
- 增值税税率
- 付款方式（详细列出各阶段）
- 质保期
- 模具产权归属
"""
        
        # 根据客户添加特殊字段
        if "小天鹅" in customer:
            common_fields += """
- 维护单号（合同中的维护单号或工单号）
"""
        elif "海尔" in customer:
            common_fields += """
- 业务编号（合同中的业务编号）
"""
        
        if "新模" in business_type or "开模" in business_type:
            new_mold_fields = """
新模开发专项字段：
- 表格数据（完整的对象数组，每个对象包含一行的所有字段）：
  * 序号
  * 项目编码
  * 产品型号
  * 零件名称
  * 零件图号
  * 物料号
  * 客户模具编号
  * 型腔数
  * 模具材料
  * 设备吨位
  * 模具寿命
  * 免费样件数量
  * 单价（如表格中有此列）
  * 不含税价格（如表格中有此列，单位：元）
  * 含税价格（如表格中有此列，单位：元）
  * 首样日期（如表格中有此列）
  * 交模日期（如表格中有此列）
  * 首试工期（如表格中有此列，单位：天）
  * 合格工期（如表格中有此列，单位：天）
- 表格字段约束：
  * 客户模具编号：若单元格内有多个编号，用"/"分隔时可理解为多个模具实体
  * 项目编码、物料号：只有当它们也是多值且数量与客户模具编号一致时才同步拆分
  * 零件图号：默认保留原字符串，不因包含"/"自动拆分
  * 其他字段默认视为当前行共享字段，不单独按"/"拆分
"""
            # 海信冰箱有限公司特殊字段
            if "海信冰箱" in customer or ("海信" in customer and "容声" not in customer and "扬州" not in customer):
                new_mold_fields += """
海信冰箱有限公司专项字段：
- 工程类型（只能是"连续模"或"工程模"，判断规则：文档中提到"连续模"就返回"连续模"，否则返回"工程模"）
- 工程数量（第一条中的模具套数，如"本批设计制造模具1套"）
- 样件要求（技术协议表格中的样件要求列，如"样件需求数量200件，使用平度工厂量产板材，需制模厂家自行购买"）
- T1交期（第三条-模具制作进度中的第一次试模日期）
"""
            # 海信容声（扬州）冰箱特殊字段
            elif "海信容声" in customer or "扬州" in customer or ("海信" in customer and ("容声" in customer or "扬州" in customer)):
                new_mold_fields += """
海信容声（扬州）冰箱有限公司专项字段：
- 工程类型（技术协议-二、技术要求中的"生产方式"和"开模方案"）
- 工程数量（第一条中的模具套数，如"甲方委托乙方对以下5副模具..."）
- T1交期（第三条-设计制作工作进度中的第一次试模日期）
"""
            # 南京创维特殊字段
            elif "创维" in customer:
                # 南京创维的表格字段与其他合同不同
                new_mold_fields = """
新模开发专项字段（南京创维）：
- 表格数据（完整的对象数组）：
  * 序号
  * 零件名称
  * 零件图号（注意：可能有多个图号用/分隔，如F41120005/F41120007，不要拆分成多行）
  * 模具说明
  * 模具数量（副）
  * 模具寿命（万次）
  * 模具单价（元）
  * 模具总价（元）
- 首样日期
- 交模日期
- T1交期（第二条-工期要求中的试制样品送达日期）
- 样件数量（第六条-模具验收与交付中的"首批样件"和"完全合格样件"数量）

【重要】南京创维合同的表格数据提取特殊说明：
由于OCR识别问题，表格结构完全混乱。请忽略表格结构，直接从段落文本中提取：
- 在"第二条合同主要内容"段落中查找包含零件信息的文本
- 段落文本示例："F41120005/ 550欧系前门板备模（大小门） 大小门共10序 1 50 1050000 1050000 F41120007"
- 数据识别规则：
  1. 零件图号：以F或数字开头的编号（如F41120005、F41120007），如果有多个要合并为"F41120005/F41120007"
  2. 零件名称：包含"模"、"板"、"盖"等关键词的描述（如"550欧系前门板备模（大小门）"）
  3. 模具说明：描述工序或数量的文本（如"大小门共10序"）
  4. 模具数量：通常是1（副）
  5. 模具寿命：两位数字（如50），单位为万次
  6. 模具单价：6-7位数字（如1050000），单位为元
  7. 模具总价：与单价相同（如1050000），单位为元
- 正确的提取结果示例（每行数据应包含以下字段）：
  序号=1, 零件名称="550欧系前门板备模（大小门）", 零件图号="F41120005/F41120007",
  模具说明="大小门共10序", 模具数量=1, 模具寿命="50万次", 模具单价="1050000元", 模具总价="1050000元"
- 【关键】不要将零件图号拆分成多行，要合并为一个字符串
- 【关键】不要使用表格中的错误数据（如"序号"字段不应该是"F41120005"）
- 【关键】从段落文本中按照上述规则识别和提取数据
"""
            return common_fields + new_mold_fields
        
        elif "改模" in business_type:
            reform_fields = """
改模专项字段：
- 表格数据（完整的对象数组，每个对象包含一行的所有字段）：
  * 序号
  * 项目编码/项目号
  * 产品型号/型号
  * 零件名称/名称
  * 零件图号/图号
  * 物料号
  * 客户模具编号/模具编号
  * 改模内容（详细描述改模的具体内容）
  * 单价（如表格中有此列）
  * 不含税价格（如表格中有此列，单位：元）
  * 含税价格（如表格中有此列，单位：元或万元）
- 改模完成期限
- 改模费用构成
- 表格字段约束：
  * 原模具编号/客户模具编号：若一格中有多个编号，可按多个改模对象理解
  * 项目编码、物料号：只有数量与模具编号一致时才同步拆分
  * 零件图号：默认保留原字符串，不因包含"/"自动拆分
  * 改模内容默认作为当前行共享描述，不因模具编号拆分而再次拆分文本
"""
            # 海信容声改模特殊字段
            if "海信容声" in customer or "扬州" in customer or ("海信" in customer and ("容声" in customer or "扬州" in customer)):
                reform_fields += """
海信容声（扬州）冰箱有限公司改模专项字段：
- T1交期（第三条-设计制作工作进度中的改模完成日期）
"""
            return common_fields + reform_fields
        
        elif "备模" in business_type or "复制" in business_type:
            return common_fields + """
备模专项字段：
- 首模关联编号
- 客户模具编号
- 备模降价比例
- 备模交付周期
- 表格字段约束：
  * 首模关联编号、客户模具编号：若单元格中有多个编号，可按多个备模对象理解
  * 其他字段默认共享，不因"/"自动拆分
"""
        
        else:
            return common_fields
    
    def _format_tables(self, tables: List[Dict]) -> str:
        """格式化表格为文本"""
        if not tables:
            return "无表格"
        
        result = []
        for i, table in enumerate(tables[:10], 1):  # 最多10个表格
            result.append(f"\n表格{i}（第{table['page']}页，共{table['row_count']}行）：")
            
            # 【新增】检测并修复OCR识别错误的表格（如南京创维）
            table_data = self._fix_ocr_table(table['data'])
            table_data = ContractTableLayoutCleaner.clean_table(table_data)
            if not table_data:
                continue
            
            # 检查是否包含"样件要求"列（海信冰箱重要字段）
            has_sample_requirement = False
            if table_data:
                header_row = table_data[0] if table_data else []
                has_sample_requirement = any('样件' in str(cell) for cell in header_row)
            
            # 如果包含样件要求，或者行数较多（>15行），提取更多行
            max_rows = 30 if (has_sample_requirement or table['row_count'] > 15) else 15
            
            for row in table_data[:max_rows]:
                result.append(" | ".join(row))
            
            # 如果表格被截断，添加提示
            if len(table_data) > max_rows:
                result.append(f"... (表格共{table['row_count']}行，已显示前{max_rows}行)")
        
        return "\n".join(result)
    
    def _fix_ocr_table(self, table_data: List[List[str]]) -> List[List[str]]:
        """
        修复OCR识别错误的表格
        
        问题：OCR可能将表头和数据行错位，导致表格结构混乱
        示例：南京创维合同的表格，表头被分成多行
        
        修复策略：
        1. 检测是否有表头分散在多行的情况
        2. 合并表头行
        3. 重新组织数据行
        """
        if not table_data or len(table_data) < 2:
            return table_data
        
        # 检测特征：第一行包含"序号"等表头关键词，但列数很少
        first_row = table_data[0]
        header_keywords = ['序号', '零件名称', '零件图号', '模具说明', '模具数量', '模具寿命', '模具单价', '模具总价']
        
        # 如果第一行包含表头关键词，但后续行的列数不一致，可能是OCR错误
        has_header_keyword = any(keyword in ' '.join(first_row) for keyword in header_keywords)
        
        if has_header_keyword and len(table_data) > 3:
            # 检查前几行是否都是表头的一部分（列数少且包含表头关键词）
            header_rows = []
            data_start_idx = 0
            
            for idx, row in enumerate(table_data[:5]):  # 最多检查前5行
                row_text = ' '.join(row)
                # 如果这一行包含表头关键词或者列数很少（可能是表头的一部分）
                if any(keyword in row_text for keyword in header_keywords) or len([c for c in row if c and c.strip()]) <= 2:
                    header_rows.append(row)
                    data_start_idx = idx + 1
                else:
                    break
            
            # 如果检测到多行表头，尝试重组
            if len(header_rows) > 1:
                print(f"      -> 检测到OCR表格错误，尝试修复...")
                
                # 尝试从数据行中提取完整信息
                # 对于南京创维的情况，实际数据可能在某一行中完整存在
                for idx in range(data_start_idx, len(table_data)):
                    row = table_data[idx]
                    row_text = ' '.join(row)
                    
                    # 如果这一行包含完整的数据（包含数字、零件名称等）
                    if any(char.isdigit() for char in row_text) and len(row) >= 4:
                        # 这可能是真正的数据行
                        # 返回简化的表格：只保留有实际数据的行
                        fixed_data = []
                        
                        # 构建一个简化的表头
                        fixed_header = ['序号', '零件名称', '零件图号', '模具说明', '模具数量', '模具寿命', '模具单价', '模具总价']
                        fixed_data.append(fixed_header)
                        
                        # 添加数据行
                        for data_row in table_data[idx:]:
                            # 过滤掉空行或只有"-"的行
                            if data_row and any(cell and cell.strip() and cell.strip() != '-' for cell in data_row):
                                fixed_data.append(data_row)
                        
                        if len(fixed_data) > 1:  # 至少有表头和一行数据
                            print(f"      -> 表格修复成功，从{len(table_data)}行简化为{len(fixed_data)}行")
                            return fixed_data
        
        return table_data
    
    def _format_paragraphs(self, paragraphs: List[Dict]) -> str:
        """格式化段落为文本"""
        if not paragraphs:
            return "无金额段落"
        
        result = []
        for i, para in enumerate(paragraphs[:15], 1):  # 最多15个段落（增加以包含更多技术协议内容）
            result.append(f"\n段落{i}：")
            result.append(para['content'][:800])  # 每个段落最多800字符（增加以包含完整的技术要求描述）
        
        return "\n".join(result)
    
    def _extract_schedule_info(self, pdf_data: Dict) -> Dict:
        """
        专门提取工期进度信息
        
        从段落中提取试模、交期、样品、工期等关键信息
        """
        print(f"  -> 提取工期进度信息...")
        
        # 筛选包含工期关键词的段落
        schedule_keywords = [
            '试模', '交期', '样品', '工期', '进度', '日期',
            '交货', '交付', '完成', '首样', '首试', '交模',
            '数量', '件数', '套数', '期限', '时间'
        ]
        
        schedule_paragraphs = []
        for para in pdf_data.get('money_paragraphs', []):
            content = para['content']
            if any(keyword in content for keyword in schedule_keywords):
                schedule_paragraphs.append(content[:800])  # 每个段落最多800字符
        
        if not schedule_paragraphs:
            return {}
        
        # 构建提示词
        prompt = f"""请从以下合同段落中提取工期进度相关的关键信息。

**段落内容**：
{chr(10).join(schedule_paragraphs[:5])}

**需要提取的信息**：
1. 首样日期/首试日期：模具首次试样的日期
2. 交模日期/交付日期：模具交付的日期
3. 工期要求：从签订到交付的总工期
4. 样品数量：免费提供的样品数量
5. 试模要求：试模的具体要求和标准
6. 验收标准：模具验收的标准和条件
7. 生产数量要求：需要生产的合格制品数量
8. 其他时间节点：其他重要的时间要求

**提取要求**：
1. 日期格式统一为YYYY-MM-DD
2. 数量要明确单位（件、套、个等）
3. 工期要明确天数或月数
4. 如果某项信息未找到，标注为"未找到"
5. 以JSON格式返回

请返回JSON格式的提取结果：
"""
        
        messages = [{"role": "user", "content": prompt}]
        response = self._call_llm(messages, temperature=0.1)
        
        # 解析响应
        try:
            import re
            json_match = re.search(r'\{[\s\S]*\}', response)
            if json_match:
                result = json.loads(json_match.group(0))
                print(f"  OK 工期进度信息提取完成")
                return result
        except Exception as e:
            print(f"  警告: 工期信息解析失败: {e}")
            return {"raw_response": response}
        
        return {}
    
    def batch_analyze(self, extraction_results: List[Dict]) -> List[Dict]:
        """批量分析所有PDF"""
        print("="*60)
        print("开始批量分析")
        print("="*60)
        
        analyzed_results = []
        
        for pdf_data in extraction_results:
            try:
                result = self.analyze_single_pdf(pdf_data)
                analyzed_results.append(result)
            except Exception as e:
                print(f"  ERROR 分析失败: {e}")
                analyzed_results.append({
                    'filename': pdf_data.get('filename', '未知'),
                    'error': str(e)
                })
        
        return analyzed_results
    
    def save_results(self, results: List[Dict], output_dir: str):
        """保存分析结果"""
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        
        # 保存JSON
        json_file = output_path / "analyzed_results.json"
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, ensure_ascii=False, indent=2)
        print(f"\nOK JSON结果已保存: {json_file}")
        
        # 生成Markdown报告
        md_file = output_path / "analysis_report.md"
        self._generate_markdown_report(results, md_file)
        print(f"OK Markdown报告已保存: {md_file}")
    
    def _generate_markdown_report(self, results: List[Dict], output_file: Path):
        """生成Markdown报告"""
        md_content = f"""# 合同信息分析报告

**生成时间**: {results[0].get('extract_time', '未知') if results else '未知'}  
**分析文件数**: {len(results)}

---

"""
        
        for i, result in enumerate(results, 1):
            filename = result.get('filename', '未知')
            contract_type = result.get('contract_type', {})
            
            md_content += f"""## {i}. {filename}

**合同类型**:
- 客户: {contract_type.get('customer', '未识别')}
- 业务: {contract_type.get('business', '未识别')}

"""
            
            # 如果有解析错误
            if 'parse_error' in result:
                md_content += f"**解析状态**: ⚠ {result['parse_error']}\n\n"
                if 'raw_response' in result:
                    md_content += f"```\n{result['raw_response'][:1000]}\n```\n\n"
            
            # 如果有错误
            elif 'error' in result:
                md_content += f"**错误**: {result['error']}\n\n"
            
            # 正常结果
            else:
                # 移除元数据字段
                info = {k: v for k, v in result.items() 
                       if k not in ['filename', 'contract_type', 'extract_time', 'raw_response', 'parse_error']}
                
                # 分离工期进度信息
                schedule_info = info.pop('工期进度信息', None)
                
                md_content += "**提取信息**:\n\n"
                md_content += "```json\n"
                md_content += json.dumps(info, ensure_ascii=False, indent=2)
                md_content += "\n```\n\n"
                
                # 单独显示工期进度信息
                if schedule_info and schedule_info != {}:
                    md_content += "**工期进度信息**:\n\n"
                    md_content += "```json\n"
                    md_content += json.dumps(schedule_info, ensure_ascii=False, indent=2)
                    md_content += "\n```\n\n"
            
            md_content += "---\n\n"
        
        # 保存文件
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(md_content)


def main():
    """主函数"""
    print("="*60)
    print("大模型分析器 - 合同信息结构化提取")
    print(f"模型: {LLM_MODEL}")
    print(f"地址: {LLM_BASE_URL}")
    print("="*60)
    
    # 检查提取结果文件
    if not os.path.exists(EXTRACTION_RESULT):
        print(f"\nERROR 找不到提取结果文件: {EXTRACTION_RESULT}")
        print("  请先运行 pdf_extractor_simple.py 提取PDF内容")
        return
    
    # 读取提取结果
    print(f"\n读取提取结果: {EXTRACTION_RESULT}")
    with open(EXTRACTION_RESULT, 'r', encoding='utf-8') as f:
        extraction_results = json.load(f)
    
    print(f"OK 找到 {len(extraction_results)} 个PDF提取结果")
    
    # 初始化分析器
    analyzer = LLMAnalyzer()
    
    # 批量分析
    analyzed_results = analyzer.batch_analyze(extraction_results)
    
    # 保存结果
    analyzer.save_results(analyzed_results, OUTPUT_DIR)
    
    print("\n" + "="*60)
    print("分析完成！")
    print("="*60)
    print(f"\n查看结果:")
    print(f"  - JSON: {OUTPUT_DIR}/analyzed_results.json")
    print(f"  - 报告: {OUTPUT_DIR}/analysis_report.md")


if __name__ == "__main__":
    main()
