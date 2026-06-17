import asyncio
import os
import re
import shutil
from datetime import datetime
from pathlib import Path

from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from config.env import MoldRepairConfig, UploadConfig
from exceptions.exception import ServiceException
from mold_repair_toolkit.compare_runner import CHANGE_TYPE_LABELS, extract_factory_model, run_mold_repair_compare
from module_admin.entity.vo.design_upload_vo import DesignMoldRepairResultModel
from module_admin.entity.vo.production_exception_vo import ProductionExceptionSaveModel
from module_admin.service.production_exception_service import ProductionExceptionService


class DesignMoldRepairService:
    EXCEPTION_TYPE = 'mold_repair_modify'
    SOURCE_TYPE = 'design'
    SOURCE_MODULE = '设计上传-修模改模'
    DESIGN_UPLOAD_FILENAME_PATTERN = re.compile(r'^M\d{6}-P', re.IGNORECASE)

    @classmethod
    def _safe_filename(cls, filename: str) -> str:
        name = cls._display_filename(filename or 'upload.dxf')
        name = re.sub(r'[<>:"/\\|?*]', '_', name)
        return name or 'upload.dxf'

    @classmethod
    def _is_valid_design_upload_filename(cls, filename: str) -> bool:
        return bool(cls.DESIGN_UPLOAD_FILENAME_PATTERN.match(str(filename or '').strip()))

    @classmethod
    def _display_filename(cls, filename: str) -> str:
        name = re.split(r'[\\/]', str(filename or ''))[-1].strip()
        while True:
            cleaned = re.sub(r'^[0-9a-fA-F]{32}_+', '', name)
            if cleaned == name:
                return cleaned or 'upload.dxf'
            name = cleaned

    @classmethod
    def _extract_factory_model(cls, filename: str) -> str:
        cleaned = cls._display_filename(filename)
        stem = os.path.splitext(os.path.basename(cleaned))[0]
        match = re.search(r'[A-Za-z]\d+(?:[-_][A-Za-z0-9]+)*-P\d+', stem, re.IGNORECASE)
        if match:
            return match.group(0).replace('_', '-')
        return re.sub(r'[-_]*(?:修改|修模|改模)?[-_]*$', '', extract_factory_model(cleaned))

    @classmethod
    def _archive_uploaded_dxf(cls, saved_path: str, factory_model: str) -> None:
        archive_dir = MoldRepairConfig.mold_repair_old_dxf_dir
        os.makedirs(archive_dir, exist_ok=True)
        stamp = datetime.now().strftime('%Y.%m.%d')
        archive_name = f'{factory_model}-{stamp}.dxf'
        archive_path = os.path.join(archive_dir, archive_name)
        if os.path.abspath(saved_path) == os.path.abspath(archive_path):
            return
        counter = 1
        while os.path.exists(archive_path):
            archive_name = f'{factory_model}-{stamp}-{counter}.dxf'
            archive_path = os.path.join(archive_dir, archive_name)
            counter += 1
        shutil.copy2(saved_path, archive_path)

    @classmethod
    async def _save_upload_file(cls, upload_file: UploadFile, user_id: int) -> str:
        filename = cls._safe_filename(upload_file.filename or '')
        if not cls._is_valid_design_upload_filename(filename):
            raise ServiceException(
                message=f'文件名错误：{filename}，需以 M + 6 位数字 + -P 开头，例如 M250238-P5料单.xlsx'
            )
        if not filename.lower().endswith('.dxf'):
            raise ServiceException(message='修模改模仅支持 .dxf 格式图纸')

        upload_root = Path(UploadConfig.UPLOAD_PATH) / 'mold_repair' / str(user_id)
        upload_root.mkdir(parents=True, exist_ok=True)
        target_path = upload_root / f'{int(datetime.now().timestamp())}_{filename}'

        content = await upload_file.read()
        if not content:
            raise ServiceException(message='上传文件为空')
        target_path.write_bytes(content)
        return str(target_path)

    @classmethod
    def _build_description(cls, item: dict, factory_model: str, file_name: str) -> str:
        change_type = item.get('change_type') or '修改'
        change_label = CHANGE_TYPE_LABELS.get(change_type, change_type)
        summary = (item.get('summary') or '').strip()
        material = (item.get('material') or '').strip()
        part_key = item.get('part_key') or item.get('part_no') or ''

        lines = [
            f'【修模改模-{change_label}】模号 {factory_model}，零件 {part_key}',
            f'来源文件：{file_name}',
        ]
        if summary:
            lines.append(summary)
        if material and material != '未识别':
            lines.append(f'材质：{material}')
        return '\n'.join(lines)

    @classmethod
    async def _create_exceptions(
        cls,
        db: AsyncSession,
        report: dict,
        file_name: str,
        owner_user: str,
    ) -> list[dict]:
        file_name = cls._display_filename(file_name)
        factory_model = cls._extract_factory_model(report.get('factory_model') or file_name)
        created: list[dict] = []

        for item in report.get('items') or []:
            part_no = item.get('part_no') or item.get('part_key')
            description = cls._build_description(item, factory_model, file_name)
            payload = ProductionExceptionSaveModel(
                type=cls.EXCEPTION_TYPE,
                level='normal',
                mold_no=factory_model,
                part_no=part_no,
                part_id=part_no,
                description=description,
                source_type=cls.SOURCE_TYPE,
                source_module=cls.SOURCE_MODULE,
                related_doc_type='design_upload',
                related_doc_no=file_name,
                affected_qty=1,
                unit='件',
                object_type='part',
                object_no=part_no or factory_model,
                owner_dept='设计',
                owner_user=owner_user,
                need_remold=1,
                handle_type='manual_followup',
            )
            result = await ProductionExceptionService.add_production_exception_services(db, payload)
            created.append(
                {
                    'exceptionId': result.get('id'),
                    'partKey': item.get('part_key'),
                    'partNo': part_no,
                    'changeType': item.get('change_type'),
                    'summary': item.get('summary'),
                    'material': item.get('material'),
                }
            )
        return created

    @classmethod
    async def process_mold_repair_upload_services(
        cls,
        db: AsyncSession,
        upload_file: UploadFile,
        user_id: int,
        user_name: str,
        skip_vision: bool = False,
    ) -> DesignMoldRepairResultModel:
        saved_path = await cls._save_upload_file(upload_file, user_id)
        file_name = os.path.basename(upload_file.filename or saved_path)
        file_name = cls._display_filename(file_name)
        factory_model = cls._extract_factory_model(file_name)

        work_root = os.path.join(MoldRepairConfig.mold_repair_work_dir, str(user_id))
        os.makedirs(work_root, exist_ok=True)

        report = await asyncio.to_thread(
            run_mold_repair_compare,
            saved_path,
            MoldRepairConfig.mold_repair_old_dxf_dir,
            work_root,
            skip_vision,
            factory_model,
        )

        if not report.get('success'):
            raise ServiceException(message=report.get('message') or '修模改模图纸解析失败')

        exceptions = await cls._create_exceptions(db, report, file_name, user_name)

        try:
            cls._archive_uploaded_dxf(saved_path, factory_model)
        except Exception:
            pass

        summary = report.get('summary') or {}
        warnings: list[str] = []
        if not report.get('old_dxf'):
            warnings.append(f'未找到模号 {factory_model} 的历史图纸，已按新图变更子图直接上报异常')

        return DesignMoldRepairResultModel(
            file_name=file_name,
            factory_model=factory_model,
            old_dxf=report.get('old_dxf'),
            summary_modify=int(summary.get('修改') or 0),
            summary_add=int(summary.get('添加') or 0),
            summary_delete=int(summary.get('删除') or 0),
            total_exceptions=len(exceptions),
            exceptions=exceptions,
            items=report.get('items') or [],
            warnings=warnings,
            message=f'已成功创建 {len(exceptions)} 条修模改模异常',
        )
