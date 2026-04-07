import asyncio
import shutil
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from config.env import LLMConfig
from exceptions.exception import ServiceException
from module_admin.service.contract_excel_import_service import ContractExcelImportService
from module_admin.service.pdf_full_process_service import process_pdf


class ContractImportExecutor:
    _PROJECT_ROOT = Path(__file__).resolve().parents[4]
    _OUTPUT_DIR = _PROJECT_ROOT / 'output'

    @classmethod
    def _notify_progress(cls, progress_callback: Callable[[str], None] | None, message: str) -> None:
        if not progress_callback or not message:
            return
        try:
            progress_callback(message)
        except Exception:
            # Progress updates are best-effort and should not interrupt imports.
            pass

    @classmethod
    async def import_from_attachments(
        cls,
        query_db: AsyncSession,
        attachment_paths: list[Path],
        current_user_id: int,
        current_user_name: str,
        progress_callback: Callable[[str], None] | None = None,
    ) -> dict[str, Any]:
        if not attachment_paths:
            raise ServiceException(message='缺少可导入的附件')

        target_file = cls._select_target_attachment(attachment_paths)
        suffix = target_file.suffix.lower()
        if suffix == '.pdf':
            cls._notify_progress(progress_callback, f'已识别到PDF附件：{target_file.name}')
            return await cls._import_from_pdf(
                query_db,
                target_file,
                current_user_id,
                current_user_name,
                progress_callback=progress_callback,
            )
        if suffix in {'.xlsx', '.xls'}:
            cls._notify_progress(progress_callback, f'已识别到Excel附件：{target_file.name}')
            return await cls._import_from_excel(
                query_db,
                target_file,
                current_user_id,
                current_user_name,
                progress_callback=progress_callback,
            )
        raise ServiceException(message='当前仅支持导入 PDF 或 Excel 附件')

    @classmethod
    def _select_target_attachment(cls, attachment_paths: list[Path]) -> Path:
        pdf_file = next((item for item in attachment_paths if item.suffix.lower() == '.pdf'), None)
        if pdf_file:
            return pdf_file
        excel_file = next((item for item in attachment_paths if item.suffix.lower() in {'.xlsx', '.xls'}), None)
        if excel_file:
            return excel_file
        return attachment_paths[0]

    @classmethod
    async def _import_from_pdf(
        cls,
        query_db: AsyncSession,
        pdf_path: Path,
        current_user_id: int,
        current_user_name: str,
        progress_callback: Callable[[str], None] | None = None,
    ) -> dict[str, Any]:
        excel_file = await asyncio.to_thread(
            process_pdf,
            str(pdf_path),
            LLMConfig.llm_base_url,
            LLMConfig.llm_api_key,
            LLMConfig.llm_model,
            progress_callback,
        )
        if not excel_file:
            raise ServiceException(message='PDF 解析失败，未生成可导入的 Excel 文件')

        excel_path = Path(excel_file)
        cls._notify_progress(progress_callback, 'PDF解析完成，正在导入合同数据...')
        attachment_resources = [
            f'/system/contract/pdf/source/{pdf_path.name}',
            f'/system/contract/pdf/excel/{excel_path.name}',
        ]
        result = await ContractExcelImportService.import_excel(
            db=query_db,
            excel_path=excel_path,
            current_user_id=current_user_id,
            current_user_name=current_user_name,
            attachment_resources=attachment_resources,
        )
        cls._notify_progress(progress_callback, '合同数据导入完成，正在整理结果...')
        return {**result, 'attachmentType': 'pdf'}

    @classmethod
    async def _import_from_excel(
        cls,
        query_db: AsyncSession,
        excel_path: Path,
        current_user_id: int,
        current_user_name: str,
        progress_callback: Callable[[str], None] | None = None,
    ) -> dict[str, Any]:
        cls._notify_progress(progress_callback, '正在准备Excel导入文件...')
        prepared_excel_path = await asyncio.to_thread(cls._copy_excel_to_output, excel_path)
        cls._notify_progress(progress_callback, 'Excel文件准备完成，正在导入合同数据...')
        attachment_resources = [f'/system/contract/pdf/excel/{prepared_excel_path.name}']
        result = await ContractExcelImportService.import_excel(
            db=query_db,
            excel_path=prepared_excel_path,
            current_user_id=current_user_id,
            current_user_name=current_user_name,
            attachment_resources=attachment_resources,
        )
        cls._notify_progress(progress_callback, '合同数据导入完成，正在整理结果...')
        return {**result, 'attachmentType': 'excel'}

    @classmethod
    def _copy_excel_to_output(cls, excel_path: Path) -> Path:
        cls._OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        target_path = cls._OUTPUT_DIR / f'{timestamp}_{excel_path.name}'
        shutil.copy2(excel_path, target_path)
        return target_path
