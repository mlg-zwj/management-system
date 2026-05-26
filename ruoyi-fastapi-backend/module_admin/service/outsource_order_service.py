import io
import re
from collections import defaultdict
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text

from common.vo import PageModel
from module_admin.dao.outsource_batch_dao import OutsourceBatchDao
from module_admin.dao.outsource_order_dao import OutsourceOrderDao, OutsourceTrackingDao
from module_admin.entity.do.outsource_order_do import OutsourceOrder, OutsourceTracking
from module_admin.entity.vo.outsource_order_vo import (
    DeleteOutsourceOrderModel,
    OutsourceOrderExportModel,
    OutsourceOrderMoldModel,
    OutsourceOrderMoldPageQueryModel,
    OutsourceOrderModel,
    OutsourceOrderPageQueryModel,
    OutsourceTrackingModel,
)
from utils.common_util import CamelCaseUtil


class OutsourceOrderService:
    @classmethod
    async def get_outsource_order_list_services(
        cls, db: AsyncSession, query_object: OutsourceOrderPageQueryModel, is_page: bool = False
    ) -> PageModel | list[OutsourceOrderModel]:
        result = await OutsourceOrderDao.get_outsource_order_list(db, query_object, is_page)
        if is_page:
            return PageModel(
                rows=[OutsourceOrderModel.model_validate(row) for row in result.rows],
                total=result.total,
                pageNum=query_object.page_num,
                pageSize=query_object.page_size,
                hasNext=result.has_next
            )
        else:
            return [OutsourceOrderModel.model_validate(row) for row in result]

    @classmethod
    async def get_outsource_order_mold_list_services(
        cls, db: AsyncSession, query_object: OutsourceOrderMoldPageQueryModel, is_page: bool = False
    ) -> PageModel | list[OutsourceOrderMoldModel]:
        result = await OutsourceOrderDao.get_outsource_order_mold_list(db, query_object, is_page)
        if is_page:
            return PageModel(
                rows=[OutsourceOrderMoldModel.model_validate(row) for row in result.rows],
                total=result.total,
                pageNum=query_object.page_num,
                pageSize=query_object.page_size,
                hasNext=result.has_next
            )
        return [OutsourceOrderMoldModel.model_validate(row) for row in result]

    @classmethod
    async def get_outsource_order_export_data_services(
        cls, db: AsyncSession, query_object: OutsourceOrderExportModel
    ) -> list[dict[str, Any]]:
        export_scope = query_object.export_scope or 'all'
        if export_scope == 'page':
            page_result = await OutsourceOrderDao.get_outsource_order_list(db, query_object, is_page=True)
            return [cls._normalize_export_item(row) for row in page_result.rows]

        if export_scope == 'selected':
            if not query_object.ids:
                return []
            return [
                cls._normalize_export_item(row)
                for row in await OutsourceOrderDao.get_outsource_order_list(db, query_object, is_page=False)
            ]

        query_object.ids = None
        return [
            cls._normalize_export_item(row)
            for row in await OutsourceOrderDao.get_outsource_order_list(db, query_object, is_page=False)
        ]

    @classmethod
    async def export_outsource_purchase_by_mold_services(cls, order_list: list[dict[str, Any]]) -> bytes:
        return await cls.export_outsource_purchase_workbook_services(order_list)

    @classmethod
    async def export_outsource_purchase_by_batch_services(
        cls, batch_info: dict[str, Any], order_list: list[dict[str, Any]]
    ) -> bytes:
        return await cls.export_outsource_purchase_workbook_services(order_list, batch_info=batch_info)

    @classmethod
    async def export_outsource_purchase_workbook_services(
        cls, order_list: list[dict[str, Any]], batch_info: dict[str, Any] | None = None
    ) -> bytes:
        wb = Workbook()
        wb.remove(wb.active)

        if not order_list:
            ws = wb.create_sheet('委外采购单')
            ws['A1'] = '委外采购单'
            ws['A3'] = (
                f"委外批次[{batch_info.get('batchNo')}]暂无可导出的委外采购明细"
                if batch_info and batch_info.get('batchNo')
                else '当前条件下暂无可导出的委外采购明细'
            )
            ws['A1'].font = Font(name='Microsoft YaHei', size=18, bold=True)
            ws['A3'].font = Font(name='Microsoft YaHei', size=11)
        elif batch_info:
            sheet_name = cls._unique_sheet_name(batch_info.get('batchNo') or batch_info.get('moldNo') or '委外采购单', set())
            ws = wb.create_sheet(sheet_name)
            cls._write_mold_purchase_sheet(ws, batch_info.get('moldNo') or '未填写模具号', order_list, batch_info=batch_info)
        else:
            grouped_orders: dict[str, list[dict[str, Any]]] = defaultdict(list)
            for item in order_list:
                grouped_orders[item.get('moldNo') or '未填写模具号'].append(item)

            used_sheet_names: set[str] = set()
            for mold_no, rows in grouped_orders.items():
                sheet_name = cls._unique_sheet_name(mold_no, used_sheet_names)
                used_sheet_names.add(sheet_name)
                ws = wb.create_sheet(sheet_name)
                cls._write_mold_purchase_sheet(ws, mold_no, rows)

        output = io.BytesIO()
        wb.save(output)
        return output.getvalue()

    @staticmethod
    def _normalize_export_item(item: dict | object) -> dict[str, Any]:
        normalized = CamelCaseUtil.transform_result(item)
        scope = str(normalized.get('outsourceScope') or normalized.get('outsource_scope') or '').strip().lower()
        if not scope:
            scope = 'operation' if normalized.get('operationId') or normalized.get('operationName') else 'part'
        normalized['outsourceScope'] = scope
        normalized['outsourceScopeLabel'] = '工序委外' if scope == 'operation' else '零件委外'
        return normalized

    @staticmethod
    def _safe_decimal(value: Any) -> Decimal:
        if value in (None, ''):
            return Decimal('0')
        try:
            return Decimal(str(value))
        except (InvalidOperation, ValueError):
            return Decimal('0')

    @classmethod
    def _sum_amount(cls, rows: list[dict[str, Any]], field_name: str) -> Decimal:
        return sum((cls._safe_decimal(row.get(field_name)) for row in rows), Decimal('0'))

    @staticmethod
    def _date_text(value: Any) -> str:
        if not value:
            return ''
        if isinstance(value, datetime):
            return value.strftime('%Y-%m-%d %H:%M:%S')
        if isinstance(value, date):
            return value.strftime('%Y-%m-%d')
        return str(value)[:19]

    @staticmethod
    def _number_value(value: Any) -> float | int | str | None:
        if value in (None, ''):
            return None
        try:
            decimal_value = Decimal(str(value))
        except (InvalidOperation, ValueError):
            return str(value)
        if decimal_value == decimal_value.to_integral_value():
            return int(decimal_value)
        return float(decimal_value)

    @staticmethod
    def _scope_label(value: Any) -> str:
        return '工序委外' if str(value or '').strip().lower() == 'operation' else '零件委外'

    @staticmethod
    def _outsource_type_label(value: Any) -> str:
        return '工序外发加工' if str(value or '').strip().lower() == 'operation' else '零件外发加工'

    @staticmethod
    def _clean_export_text(value: Any) -> str:
        text = str(value or '').strip()
        if text and set(text) == {'?'}:
            return ''
        return text

    @staticmethod
    def _unique_sheet_name(value: str, used_names: set[str]) -> str:
        name = re.sub(r'[:\\/?*\[\]]', '_', str(value or '委外采购单')).strip()[:31] or '委外采购单'
        if name not in used_names:
            return name
        base = name[:28]
        index = 2
        while f'{base}_{index}' in used_names:
            index += 1
        return f'{base}_{index}'[:31]

    @classmethod
    def _write_mold_purchase_sheet(
        cls, ws, mold_no: str, rows: list[dict[str, Any]], batch_info: dict[str, Any] | None = None
    ) -> None:
        batch_no = batch_info.get('batchNo') if batch_info else ''
        outsource_scope = batch_info.get('outsourceScope') if batch_info else rows[0].get('outsourceScope')
        is_operation_batch_export = bool(batch_no) and outsource_scope == 'operation'
        total_cols = 21 if is_operation_batch_export else 22
        thin = Side(style='thin', color='B7CDE3')
        border = Border(left=thin, right=thin, top=thin, bottom=thin)
        title_font = Font(name='Microsoft YaHei', size=18, bold=True)
        header_font = Font(name='Microsoft YaHei', size=10, bold=True)
        normal_font = Font(name='Microsoft YaHei', size=10)
        small_font = Font(name='Microsoft YaHei', size=9)
        label_fill = PatternFill('solid', fgColor='EAF5FF')
        summary_fill = PatternFill('solid', fgColor='FFF2CC')
        table_fill = PatternFill('solid', fgColor='D9EAF7')
        marker_fill = PatternFill('solid', fgColor='F79646')

        widths = [6, 12, 14, 14, 16, 18, 12, 9, 9, 9, 8, 13, 11, 12, 13, 16, 12, 12, 18, 13, 13, 16]
        if is_operation_batch_export:
            widths = [width for index, width in enumerate(widths, start=1) if index != 3]
        for index, width in enumerate(widths, start=1):
            ws.column_dimensions[get_column_letter(index)].width = width

        ws.sheet_view.showGridLines = False
        ws.freeze_panes = 'A12'
        ws.sheet_properties.pageSetUpPr.fitToPage = True
        ws.page_setup.orientation = 'landscape'
        ws.page_setup.fitToWidth = 1
        ws.page_setup.fitToHeight = 0
        ws.page_margins.left = 0.25
        ws.page_margins.right = 0.25
        ws.page_margins.top = 0.35
        ws.page_margins.bottom = 0.35

        def style_cell(row: int, col: int, *, fill=None, font=None, align=None) -> None:
            cell = ws.cell(row=row, column=col)
            cell.border = border
            cell.font = font or normal_font
            cell.alignment = align or Alignment(horizontal='center', vertical='center', wrap_text=True)
            if fill:
                cell.fill = fill

        def merge_value(row: int, start_col: int, end_col: int, value: Any, *, fill=None, font=None, align=None) -> None:
            ws.merge_cells(start_row=row, start_column=start_col, end_row=row, end_column=end_col)
            ws.cell(row=row, column=start_col, value=value)
            for col in range(start_col, end_col + 1):
                style_cell(row, col, fill=fill, font=font, align=align)

        total_amount = cls._sum_amount(rows, 'totalAmount')
        accounting_processing_fee = cls._sum_amount(rows, 'accountingProcessingFee')
        accounting_heat_fee = cls._sum_amount(rows, 'accountingHeatTreatmentFee')
        order_no = rows[0].get('orderNo') or ''
        document_label = '批次号' if batch_no else '单号'
        document_no = batch_no or order_no
        source_no_set = [str(row.get('sourceNo')) for row in rows if row.get('sourceNo')]
        source_no = '、'.join(dict.fromkeys(source_no_set))
        outsource_type = cls._outsource_type_label(
            outsource_scope
        )
        supplier_names = sorted({str(row.get('supplierName')) for row in rows if row.get('supplierName')})
        supplier_text = batch_info.get('supplierName') if batch_info and batch_info.get('supplierName') else '、'.join(supplier_names)
        created_times = [row.get('createdAt') for row in rows if row.get('createdAt')]
        submit_date = cls._date_text(min(created_times)) if created_times else datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        title_suffix = batch_no if is_operation_batch_export else mold_no
        remark_text = (
            cls._clean_export_text(batch_info.get('remark') if batch_info else '')
            or cls._clean_export_text(rows[0].get('remark'))
        )

        merge_value(1, 1, 4, 'RUILIJIE Metal', font=Font(name='Arial', size=16, bold=True))
        merge_value(1, 5, 16, '委外采购单' if is_operation_batch_export else f'委外采购单 - {title_suffix}', font=title_font)
        merge_value(1, 17, total_cols, f'{document_label}：{document_no}', font=small_font)

        if is_operation_batch_export:
            summary_rows = [
                ('提交人', '', '提交部门', '模具采购', '提交日期', submit_date),
                ('U9核算组织', '', 'U9核算币种', '人民币元', 'U9成品大类', ''),
                ('委外类型', outsource_type, '批次号', batch_no, '来源单号', source_no),
                ('委外供应商', supplier_text, '价格是否含税', '', '税率', ''),
                ('本单备注', remark_text, '', '', '', ''),
                ('整套委外核算金额', float(total_amount), '核算加工费', float(accounting_processing_fee), '核算热处理费', float(accounting_heat_fee)),
            ]
        else:
            summary_rows = [
                ('提交人', '', '提交部门', '模具采购', '提交日期', submit_date),
                ('U9核算组织', '', 'U9核算币种', '人民币元', 'U9成品大类', ''),
                ('委外类型', outsource_type, '来源单号', source_no, '对应模号', mold_no),
                ('委外供应商', supplier_text, '价格是否含税', '', '税率', ''),
                ('本单备注', remark_text, '', '', '', ''),
                ('整套委外核算金额', float(total_amount), '核算加工费', float(accounting_processing_fee), '核算热处理费', float(accounting_heat_fee)),
            ]
        current_row = 2
        for labels in summary_rows:
            merge_value(current_row, 1, 2, labels[0], fill=label_fill, font=header_font)
            merge_value(current_row, 3, 6, labels[1])
            merge_value(current_row, 7, 8, labels[2], fill=label_fill, font=header_font)
            merge_value(current_row, 9, 12, labels[3])
            merge_value(current_row, 13, 14, labels[4], fill=label_fill, font=header_font)
            merge_value(current_row, 15, total_cols, labels[5])
            current_row += 1

        if is_operation_batch_export:
            detail_title = f'明细表    来源单号：{source_no}' if source_no else '明细表'
        else:
            detail_title = (
                f'明细表    批次号：{batch_no}    来源单号：{source_no}    对应模号：{mold_no}'
                if batch_no
                else f'明细表    来源单号：{source_no}    对应模号：{mold_no}'
            )
        merge_value(current_row, 1, total_cols, detail_title, fill=PatternFill('solid', fgColor='B7F7B7'), font=header_font)
        current_row += 1

        headers = [
            '序号',
            '源单',
            '模具号',
            '零件编号',
            '零件名称',
            '材质',
            '长',
            '宽',
            '高',
            '数量',
            '理论重量(kg)',
            '热处理',
            '核算单价',
            '核算热处理费',
            '核算加工工艺',
            '核算加工费',
            '总计费用',
            '请购行备注',
            '需求发货日期',
            '需求收货日期',
            '委外发起时间',
        ]
        if not is_operation_batch_export:
            headers.insert(2, '批次号')
        for col, header in enumerate(headers, start=1):
            ws.cell(current_row, col, header)
            style_cell(current_row, col, fill=table_fill, font=header_font)
        current_row += 1

        for index, item in enumerate(rows, start=1):
            values = [
                index,
                item.get('sourceNo'),
                item.get('moldNo'),
                item.get('partNo'),
                item.get('partName'),
                item.get('material'),
                cls._number_value(item.get('length')),
                cls._number_value(item.get('width')),
                cls._number_value(item.get('height')),
                cls._number_value(item.get('quantity')),
                cls._number_value(item.get('theoreticalWeight')),
                item.get('heatTreatment') or '-',
                cls._number_value(item.get('accountingUnitPrice')),
                cls._number_value(item.get('accountingHeatTreatmentFee')),
                item.get('accountingProcess'),
                cls._number_value(item.get('accountingProcessingFee')),
                cls._number_value(item.get('totalAmount')),
                item.get('requestLineRemark'),
                cls._date_text(item.get('requiredShipDate')),
                cls._date_text(item.get('requiredReceiveDate')),
                cls._date_text(item.get('outsourceStartTime')),
            ]
            if not is_operation_batch_export:
                values.insert(2, item.get('batchNo'))
            for col, value in enumerate(values, start=1):
                ws.cell(current_row, col, value)
                heat_fee_col = 14 if is_operation_batch_export else 15
                fill = marker_fill if col == heat_fee_col and cls._safe_decimal(item.get('accountingHeatTreatmentFee')) > 0 else None
                style_cell(current_row, col, fill=fill, font=normal_font)
            ws.row_dimensions[current_row].height = 30
            current_row += 1

        processing_fee_col = 16 if is_operation_batch_export else 17
        total_amount_col = 17 if is_operation_batch_export else 18
        merge_value(current_row, 1, processing_fee_col - 1, '合计', fill=summary_fill, font=header_font, align=Alignment(horizontal='right', vertical='center'))
        ws.cell(current_row, processing_fee_col, float(accounting_processing_fee))
        ws.cell(current_row, total_amount_col, float(total_amount))
        for col in range(processing_fee_col, total_cols + 1):
            style_cell(current_row, col, fill=summary_fill, font=header_font)
        current_row += 1

        merge_value(
            current_row,
            1,
            total_cols,
            '说明：本导出按系统委外工单字段生成；系统未维护的组织、税率等表头字段保留为空。',
            font=small_font,
            align=Alignment(horizontal='left', vertical='center', wrap_text=True),
        )

    @classmethod
    async def get_outsource_order_detail_services(
        cls, db: AsyncSession, outsource_order_id: int
    ) -> OutsourceOrder | None:
        return await OutsourceOrderDao.get_outsource_order_by_id(db, outsource_order_id)

    @classmethod
    async def add_outsource_order_services(
        cls, db: AsyncSession, outsource_order: OutsourceOrderModel, created_by: int
    ) -> OutsourceOrder:
        outsource_order.created_by = created_by
        outsource_order.status = 0
        outsource_order.outsource_scope = cls._normalize_outsource_scope(outsource_order)
        if not outsource_order.order_no:
            outsource_order.order_no = await cls.generate_order_no(db)
        if outsource_order.quantity and outsource_order.unit_price:
            outsource_order.total_amount = outsource_order.quantity * outsource_order.unit_price
        result = await OutsourceOrderDao.add_outsource_order_dao(db, outsource_order)
        await db.commit()
        return result

    @classmethod
    async def edit_outsource_order_services(
        cls, db: AsyncSession, outsource_order: OutsourceOrderModel, updated_by: int
    ) -> None:
        outsource_order.updated_by = updated_by
        save_time = outsource_order.updated_at or datetime.now()
        outsource_order.updated_at = save_time
        outsource_order.outsource_scope = cls._normalize_outsource_scope(outsource_order)
        if outsource_order.status is not None and int(outsource_order.status) == 3:
            outsource_order.outsource_end_time = save_time
        if outsource_order.quantity and outsource_order.unit_price:
            outsource_order.total_amount = outsource_order.quantity * outsource_order.unit_price
        await OutsourceOrderDao.edit_outsource_order_dao(db, outsource_order.model_dump(exclude_none=True))
        await db.commit()

    @staticmethod
    def _normalize_outsource_scope(outsource_order: OutsourceOrderModel) -> str:
        raw_scope = str(getattr(outsource_order, 'outsource_scope', '') or '').strip().lower()
        if raw_scope in {'part', 'operation'}:
            return raw_scope
        return 'part'

    @classmethod
    async def delete_outsource_order_services(
        cls, db: AsyncSession, delete_outsource_order: DeleteOutsourceOrderModel
    ) -> None:
        outsource_order_ids = [int(x) for x in delete_outsource_order.ids.split(',')]
        affected_batch_ids = await OutsourceOrderDao.delete_outsource_order_dao(db, outsource_order_ids)
        for batch_id in affected_batch_ids:
            await OutsourceBatchDao.refresh_batch_summary(db, batch_id)
        await db.commit()

    @classmethod
    async def update_status_services(
        cls, db: AsyncSession, outsource_order_id: int, status: int, updated_by: int
    ) -> None:
        await OutsourceOrderDao.update_status_dao(db, outsource_order_id, status, updated_by)
        await db.commit()

    @classmethod
    async def send_order_services(cls, db: AsyncSession, outsource_order_id: int, updated_by: int) -> None:
        await cls.update_status_services(db, outsource_order_id, 1, updated_by)

    @classmethod
    async def complete_order_services(
        cls, db: AsyncSession, outsource_order_id: int, updated_by: int
    ) -> None:
        await cls.update_status_services(db, outsource_order_id, 3, updated_by)

    @classmethod
    async def cancel_order_services(
        cls, db: AsyncSession, outsource_order_id: int, updated_by: int
    ) -> None:
        await cls.update_status_services(db, outsource_order_id, 4, updated_by)

    @classmethod
    async def generate_order_no(cls, db: AsyncSession) -> str:
        today = datetime.now().strftime('%Y%m%d')
        prefix = f'WW{today}'
        result = await db.execute(
            text(f"SELECT order_no FROM outsource_order WHERE order_no LIKE '{prefix}%' ORDER BY order_no DESC LIMIT 1")
            
        )
        last_no = result.scalar()
        if last_no:
            seq = int(last_no[-4:]) + 1
        else:
            seq = 1
        return f'{prefix}{seq:04d}'

    @classmethod
    async def get_tracking_list_services(
        cls, db: AsyncSession, outsource_order_id: int
    ) -> list[OutsourceTrackingModel]:
        tracking_list = await OutsourceTrackingDao.get_tracking_by_order_id(db, outsource_order_id)
        return [OutsourceTrackingModel.model_validate(t) for t in tracking_list]

    @classmethod
    async def add_tracking_services(
        cls, db: AsyncSession, tracking: OutsourceTrackingModel, created_by: int
    ) -> OutsourceTracking:
        tracking.created_by = created_by
        tracking.tracking_time = datetime.now()
        if not tracking.tracker_id:
            tracking.tracker_id = created_by
        result = await OutsourceTrackingDao.add_tracking_dao(db, tracking)
        await db.commit()
        return result
