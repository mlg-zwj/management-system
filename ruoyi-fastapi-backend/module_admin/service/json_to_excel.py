#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
将LLM分析结果（JSON）转换为Excel表格
生成多个工作表：合同信息汇总、模具明细、付款计划
"""

import json
import pandas as pd
from pathlib import Path
from datetime import datetime

from module_admin.service.contract_analysis_normalizer import ContractAnalysisNormalizer

# 输入输出路径
PROJECT_ROOT = Path(__file__).resolve().parents[3]
INPUT_JSON = PROJECT_ROOT / "output" / "llm_analysis" / "analyzed_results.json"
OUTPUT_DIR = PROJECT_ROOT / "output" / "excel_export"


def flatten_dict(d, parent_key='', sep='_'):
    """将嵌套字典扁平化"""
    items = []
    for k, v in d.items():
        new_key = f"{parent_key}{sep}{k}" if parent_key else k
        if isinstance(v, dict):
            items.extend(flatten_dict(v, new_key, sep=sep).items())
        elif isinstance(v, list):
            items.append((new_key, v))
        else:
            items.append((new_key, v))
    return dict(items)


def extract_contract_info(data):
    """提取合同基本信息"""
    contract_info = {
        '合同编号': data.get('通用字段', {}).get('合同编号', ''),
        '客户类型': data.get('合同类型', {}).get('客户', ''),
        '业务类型': data.get('合同类型', {}).get('业务', ''),
        '甲方名称': data.get('通用字段', {}).get('甲方名称', ''),
        '乙方名称': data.get('通用字段', {}).get('乙方名称', ''),
        '签约日期': data.get('通用字段', {}).get('签约日期', ''),
        '合同总金额': data.get('通用字段', {}).get('合同总金额', ''),
        '增值税税率': data.get('通用字段', {}).get('增值税税率', ''),
        '质保期': data.get('通用字段', {}).get('质保期', ''),
        '模具产权归属': data.get('通用字段', {}).get('模具产权归属', ''),
    }
    return contract_info


def extract_payment_plan(data):
    """提取付款计划"""
    payments = data.get('通用字段', {}).get('付款方式', [])
    payment_list = []
    for payment in payments:
        payment_list.append({
            '合同编号': data.get('通用字段', {}).get('合同编号', ''),
            '付款阶段': payment.get('阶段', ''),
            '付款比例': payment.get('比例', ''),
            '付款金额': payment.get('金额', ''),
            '付款条件': payment.get('条件', ''),
        })
    return payment_list


def extract_mold_details(data):
    """提取模具明细"""
    contract_type = data.get('合同类型', {}).get('业务', '')
    contract_no = data.get('通用字段', {}).get('合同编号', '')
    
    mold_list = []
    
    # 新模开发
    if '新模' in contract_type:
        molds = data.get('新模开发专项字段', {}).get('表格数据', [])
        for mold in molds:
            mold_list.append({
                '合同编号': contract_no,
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
                '不含税价格': mold.get('不含税价格', ''),
                '含税价格': mold.get('含税价格', ''),
                '首样日期': mold.get('首样日期', ''),
                '交模日期': mold.get('交模日期', ''),
                '首试工期': mold.get('首试工期', ''),
                '合格工期': mold.get('合格工期', ''),
            })
    
    # 改模
    elif '改模' in contract_type:
        molds = data.get('改模专项字段', {}).get('表格数据', [])
        for mold in molds:
            mold_list.append({
                '合同编号': contract_no,
                '序号': mold.get('序号', ''),
                '原模具编号': mold.get('原模具编号', ''),
                '零件名称': mold.get('零件名称', ''),
                '零件图号': mold.get('零件图号', ''),
                '改模内容': mold.get('改模内容', ''),
                '改模费用': mold.get('改模费用', ''),
                '改模完成期限': mold.get('改模完成期限', ''),
            })
    
    # 备模
    elif '备模' in contract_type:
        molds = data.get('备模专项字段', {}).get('表格数据', [])
        for mold in molds:
            mold_list.append({
                '合同编号': contract_no,
                '序号': mold.get('序号', ''),
                '首模关联编号': mold.get('首模关联编号', ''),
                '零件名称': mold.get('零件名称', ''),
                '零件图号': mold.get('零件图号', ''),
                '备模降价比例': mold.get('备模降价比例', ''),
                '备模交付周期': mold.get('备模交付周期', ''),
            })
    
    return mold_list


def json_to_excel():
    """主函数：将JSON转换为Excel"""
    print("=" * 50)
    print("LLM分析结果转Excel工具")
    print("=" * 50)
    
    # 读取JSON文件
    try:
        with open(INPUT_JSON, 'r', encoding='utf-8') as f:
            data_list = json.load(f)
        if isinstance(data_list, list):
            data_list = ContractAnalysisNormalizer.normalize_analysis_results(data_list)
        print(f"✓ 成功读取JSON文件: {len(data_list)} 个合同")
    except Exception as e:
        print(f"✗ 读取JSON文件失败: {e}")
        return
    
    # 准备数据
    contract_summary = []
    all_payments = []
    all_molds = []
    
    for data in data_list:
        # 合同信息
        contract_summary.append(extract_contract_info(data))
        
        # 付款计划
        payments = extract_payment_plan(data)
        all_payments.extend(payments)
        
        # 模具明细
        molds = extract_mold_details(data)
        all_molds.extend(molds)
    
    # 创建输出目录
    Path(OUTPUT_DIR).mkdir(parents=True, exist_ok=True)
    
    # 生成文件名
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    output_file = f"{OUTPUT_DIR}/合同分析结果_{timestamp}.xlsx"
    
    # 写入Excel（多个工作表）
    with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
        # 工作表1：合同信息汇总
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
        
        # 工作表2：付款计划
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
        
        # 工作表3：模具明细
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
    
    print("=" * 50)
    print(f"✓ Excel文件已生成: {output_file}")
    print("=" * 50)
    print("\n包含工作表:")
    print("  1. 合同信息汇总 - 合同基本信息")
    print("  2. 付款计划 - 分期付款详情")
    print("  3. 模具明细 - 模具详细信息")


if __name__ == "__main__":
    json_to_excel()
