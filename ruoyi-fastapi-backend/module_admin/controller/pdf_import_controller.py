#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PDF导入控制器 - 使用pdf_full_process_service和llm_analyzer
"""

import os
import json
import asyncio
from datetime import datetime
from pathlib import Path
from typing import Annotated, Optional

from fastapi import Body, File, Form, Path as PathParam, Query, Request, Response, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from common.annotation.log_annotation import Log
from common.aspect.db_seesion import DBSessionDependency
from common.aspect.interface_auth import UserInterfaceAuthDependency
from common.aspect.pre_auth import CurrentUserDependency, PreAuthDependency
from common.enums import BusinessType
from common.router import APIRouterPro
from common.vo import DynamicResponseModel, ResponseBaseModel
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.contract_excel_import_service import ContractExcelImportService
from utils.log_util import logger
from utils.response_util import ResponseUtil

pdf_import_controller = APIRouterPro(
    prefix='/system/contract/pdf',
    order_num=11,
    tags=['系统管理-PDF导入'],
    dependencies=[PreAuthDependency()]
)

INPUT_DIR = Path(__file__).parent.parent.parent.parent / 'input'
OUTPUT_DIR = Path(__file__).parent.parent.parent.parent / 'output'

INPUT_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


@pdf_import_controller.post(
    '/upload',
    summary='上传PDF文件',
    description='上传PDF文件到input目录',
    response_model=DynamicResponseModel,
    dependencies=[UserInterfaceAuthDependency('system:contract:add')],
)
async def upload_pdf(
    request: Request,
    file: UploadFile = File(..., description='PDF文件'),
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()] = None
) -> Response:
    """上传PDF文件"""
    try:
        if not file.filename.lower().endswith('.pdf'):
            return ResponseUtil.error(msg='只支持PDF文件')
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        safe_filename = f"{timestamp}_{file.filename}"
        file_path = INPUT_DIR / safe_filename
        
        content = await file.read()
        with open(file_path, 'wb') as f:
            f.write(content)
        
        logger.info(f'[PDF上传] 文件已保存到: {file_path}')
        
        return ResponseUtil.success(data={
            'filename': safe_filename,
            'original_filename': file.filename,
            'file_path': str(file_path),
            'file_size': len(content)
        }, msg='上传成功')
        
    except Exception as e:
        logger.error(f'上传PDF文件失败: {e}')
        return ResponseUtil.error(msg=f'上传失败: {str(e)}')


@pdf_import_controller.get(
    '/files',
    summary='获取已上传的PDF文件列表',
    description='获取input目录下的PDF文件列表',
    response_model=DynamicResponseModel,
    dependencies=[UserInterfaceAuthDependency('system:contract:list')],
)
async def list_pdf_files(
    request: Request
) -> Response:
    """获取已上传的PDF文件列表"""
    try:
        pdf_files = []
        for file_path in INPUT_DIR.glob('*.pdf'):
            stat = file_path.stat()
            pdf_files.append({
                'filename': file_path.name,
                'file_path': str(file_path),
                'file_size': stat.st_size,
                'upload_time': datetime.fromtimestamp(stat.st_mtime).strftime('%Y-%m-%d %H:%M:%S')
            })
        
        pdf_files.sort(key=lambda x: x['upload_time'], reverse=True)
        
        return ResponseUtil.success(data=pdf_files)
        
    except Exception as e:
        logger.error(f'获取PDF文件列表失败: {e}')
        return ResponseUtil.error(msg=f'获取文件列表失败: {str(e)}')


@pdf_import_controller.post(
    '/extract',
    summary='OCR提取PDF内容',
    description='对PDF文件进行OCR提取',
    response_model=DynamicResponseModel,
    dependencies=[UserInterfaceAuthDependency('system:contract:add')],
)
async def extract_pdf(
    request: Request,
    filename: str = Form(..., description='PDF文件名'),
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()] = None
) -> Response:
    """OCR提取PDF内容"""
    try:
        file_path = INPUT_DIR / filename
        if not file_path.exists():
            return ResponseUtil.error(msg='文件不存在')
        
        from module_admin.service.pdf_extractor_simple import OptimizedPDFExtractor
        
        extractor = OptimizedPDFExtractor()
        result = extractor.extract(str(file_path))
        
        logger.info(f'用户 {current_user.user.user_name} OCR提取PDF: {filename}')
        
        return ResponseUtil.success(data={
            'filename': filename,
            'ocr_result': result,
            'extract_time': result.get('extract_time')
        }, msg='OCR提取完成')
        
    except Exception as e:
        logger.error(f'OCR提取失败: {e}')
        return ResponseUtil.error(msg=f'OCR提取失败: {str(e)}')


@pdf_import_controller.post(
    '/analyze',
    summary='LLM分析PDF内容',
    description='对OCR提取结果进行LLM分析',
    response_model=DynamicResponseModel,
    dependencies=[UserInterfaceAuthDependency('system:contract:add')],
)
async def analyze_pdf(
    request: Request,
    ocr_result: Annotated[dict, Body(description='OCR提取结果')] = None,
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()] = None
) -> Response:
    """LLM分析PDF内容"""
    try:
        from module_admin.service.llm_analyzer import LLMAnalyzer
        from config.env import LLMConfig
        
        llm_base_url = LLMConfig.llm_base_url
        llm_api_key = LLMConfig.llm_api_key
        llm_model = LLMConfig.llm_model
        
        if not llm_api_key:
            return ResponseUtil.error(msg='LLM API Key未配置，请在环境变量或.env文件中配置LLM_API_KEY')
        
        analyzer = LLMAnalyzer(
            base_url=llm_base_url,
            api_key=llm_api_key,
            model=llm_model
        )
        
        result = analyzer.analyze_single_pdf(ocr_result)
        
        logger.info(f'用户 {current_user.user.user_name} LLM分析PDF完成')
        
        return ResponseUtil.success(data=result, msg='LLM分析完成')
        
    except Exception as e:
        logger.error(f'LLM分析失败: {e}')
        return ResponseUtil.error(msg=f'LLM分析失败: {str(e)}')


@pdf_import_controller.post(
    '/process',
    summary='完整处理PDF（OCR+LLM+Excel）',
    description='完整处理PDF文件：OCR提取、LLM分析、生成Excel',
    response_model=DynamicResponseModel,
    dependencies=[UserInterfaceAuthDependency('system:contract:add')],
)
async def process_pdf(
    request: Request,
    filename: str = Form(..., description='PDF文件名'),
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()] = None
) -> Response:
    """完整处理PDF"""
    try:
        file_path = INPUT_DIR / filename
        if not file_path.exists():
            return ResponseUtil.error(msg='文件不存在')

        from module_admin.service.pdf_full_process_service import process_pdf as full_process
        from config.env import LLMConfig

        llm_base_url = LLMConfig.llm_base_url
        llm_api_key = LLMConfig.llm_api_key
        llm_model = LLMConfig.llm_model

        if not llm_api_key:
            logger.warning('LLM API Key未配置，LLM分析功能将不可用')

        # 使用pdf_full_process_service处理PDF，传递LLM配置
        excel_file = full_process(
            str(file_path),
            llm_base_url=llm_base_url,
            llm_api_key=llm_api_key,
            llm_model=llm_model
        )

        if not excel_file:
            logger.error(f'处理PDF失败: {filename}')
            return ResponseUtil.error(msg='处理PDF失败，请检查日志')

        logger.info(f'OCR提取完成: {filename}')
        logger.info(f'LLM分析完成: {filename}')
        logger.info(f'Excel生成完成: {excel_file}')

        result = {
            'filename': filename,
            'excel_path': excel_file,
            'excel_filename': Path(excel_file).name
        }

        logger.info(f'用户 {current_user.user.user_name} 完整处理PDF: {filename}')

        return ResponseUtil.success(data=result, msg='处理完成')

    except Exception as e:
        logger.error(f'处理PDF失败: {e}')
        return ResponseUtil.error(msg=f'处理失败: {str(e)}')


@pdf_import_controller.get(
    '/source/{filename}',
    summary='下载PDF源文件',
    description='下载上传后的PDF源文件',
    dependencies=[UserInterfaceAuthDependency('system:contract:list')],
)
async def download_pdf_source(
    request: Request,
    filename: Annotated[str, PathParam(description='PDF文件名')]
) -> FileResponse:
    file_path = INPUT_DIR / filename
    if not file_path.exists():
        return ResponseUtil.error(msg='文件不存在')

    return FileResponse(
        path=file_path,
        filename=filename,
        media_type='application/pdf'
    )


@pdf_import_controller.get(
    '/excel/{filename}',
    summary='下载Excel文件',
    description='下载生成的Excel文件',
    dependencies=[UserInterfaceAuthDependency('system:contract:list')],
)
async def download_excel(
    request: Request,
    filename: Annotated[str, PathParam(description='Excel文件名')]
) -> FileResponse:
    """下载Excel文件"""
    file_path = OUTPUT_DIR / filename
    if not file_path.exists():
        return ResponseUtil.error(msg='文件不存在')
    
    return FileResponse(
        path=file_path,
        filename=filename,
        media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )


@pdf_import_controller.get(
    '/excel/preview/{filename}',
    summary='预览Excel文件内容',
    description='预览Excel文件内容（返回JSON格式）',
    response_model=DynamicResponseModel,
    dependencies=[UserInterfaceAuthDependency('system:contract:query')],
)
async def preview_excel(
    request: Request,
    filename: Annotated[str, PathParam(description='Excel文件名')]
) -> Response:
    """预览Excel文件内容"""
    try:
        import pandas as pd
        
        file_path = OUTPUT_DIR / filename
        if not file_path.exists():
            return ResponseUtil.error(msg='文件不存在')
        
        result = {}
        
        xls = pd.ExcelFile(file_path)
        for sheet_name in xls.sheet_names:
            df = pd.read_excel(file_path, sheet_name=sheet_name)
            result[sheet_name] = {
                'columns': df.columns.tolist(),
                'data': df.fillna('').to_dict(orient='records'),
                'total': len(df)
            }
        
        return ResponseUtil.success(data=result)
        
    except Exception as e:
        logger.error(f'预览Excel文件失败: {e}')
        return ResponseUtil.error(msg=f'预览失败: {str(e)}')


@pdf_import_controller.post(
    '/excel/upload',
    summary='上传Excel文件',
    description='上传解析后的Excel文件到output目录',
    response_model=DynamicResponseModel,
    dependencies=[UserInterfaceAuthDependency('system:contract:add')],
)
async def upload_excel(
    request: Request,
    file: UploadFile = File(..., description='Excel文件'),
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()] = None,
) -> Response:
    try:
        filename = file.filename or ''
        if not filename.lower().endswith(('.xlsx', '.xls')):
            return ResponseUtil.error(msg='仅支持上传Excel文件')

        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        safe_filename = f'{timestamp}_{Path(filename).name}'
        file_path = OUTPUT_DIR / safe_filename

        content = await file.read()
        with open(file_path, 'wb') as f:
            f.write(content)

        logger.info(f'用户 {current_user.user.user_name} 上传Excel成功: {safe_filename}')
        return ResponseUtil.success(
            data={
                'filename': safe_filename,
                'original_filename': filename,
                'file_path': str(file_path),
                'file_size': len(content),
            },
            msg='上传成功',
        )
    except Exception as e:
        logger.error(f'上传Excel失败: {e}')
        return ResponseUtil.error(msg=f'上传失败: {str(e)}')


@pdf_import_controller.post(
    '/excel/import',
    summary='导入解析后的Excel数据',
    description='将解析后的Excel数据导入合同、项目、模具和零件',
    response_model=DynamicResponseModel,
    dependencies=[UserInterfaceAuthDependency('system:contract:add')],
)
async def import_excel_data(
    request: Request,
    filename: str = Form(..., description='Excel文件名'),
    pdf_filename: Optional[str] = Form(default=None, description='关联的PDF文件名'),
    excel_filename: Optional[str] = Form(default=None, description='关联的Excel文件名'),
    query_db: Annotated[AsyncSession, DBSessionDependency()] = None,
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()] = None,
) -> Response:
    try:
        file_path = OUTPUT_DIR / filename
        if not file_path.exists():
            return ResponseUtil.error(msg='Excel文件不存在')

        attachment_resources = []
        if pdf_filename:
            attachment_resources.append(f'/system/contract/pdf/source/{Path(pdf_filename).name}')
        attachment_resources.append(f'/system/contract/pdf/excel/{Path(excel_filename or filename).name}')

        result = await ContractExcelImportService.import_excel(
            db=query_db,
            excel_path=file_path,
            current_user_id=current_user.user.user_id,
            current_user_name=current_user.user.user_name,
            attachment_resources=attachment_resources,
        )
        logger.info(f'用户 {current_user.user.user_name} 导入Excel成功: {filename}')
        return ResponseUtil.success(data=result, msg='导入成功')
    except Exception as e:
        await query_db.rollback()
        logger.error(f'导入Excel失败: {e}')
        return ResponseUtil.error(msg=f'导入失败: {str(e)}')


@pdf_import_controller.get(
    '/excel/list',
    summary='获取Excel文件列表',
    description='获取output目录下的Excel文件列表',
    response_model=DynamicResponseModel,
    dependencies=[UserInterfaceAuthDependency('system:contract:list')],
)
async def list_excel_files(
    request: Request
) -> Response:
    """获取Excel文件列表"""
    try:
        excel_files = []
        
        # 从output目录查找Excel文件
        output_path = OUTPUT_DIR
        if output_path.exists():
            for file_path in output_path.glob('*.xlsx'):
                stat = file_path.stat()
                excel_files.append({
                    'filename': file_path.name,
                    'file_path': str(file_path),
                    'file_size': stat.st_size,
                    'create_time': datetime.fromtimestamp(stat.st_mtime).strftime('%Y-%m-%d %H:%M:%S')
                })
        
        # 从output/excel_export目录查找Excel文件
        excel_export_path = OUTPUT_DIR / 'excel_export'
        if excel_export_path.exists():
            for file_path in excel_export_path.glob('*.xlsx'):
                stat = file_path.stat()
                excel_files.append({
                    'filename': file_path.name,
                    'file_path': str(file_path),
                    'file_size': stat.st_size,
                    'create_time': datetime.fromtimestamp(stat.st_mtime).strftime('%Y-%m-%d %H:%M:%S')
                })
        
        excel_files.sort(key=lambda x: x['create_time'], reverse=True)
        
        return ResponseUtil.success(data=excel_files)
        
    except Exception as e:
        logger.error(f'获取Excel文件列表失败: {e}')
        return ResponseUtil.error(msg=f'获取文件列表失败: {str(e)}')
