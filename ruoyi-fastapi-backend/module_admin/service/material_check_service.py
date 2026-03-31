from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.dao.material_check_dao import MaterialCheckRecordDao, MaterialCheckDetailDao
from module_admin.entity.do.material_check_record_do import MaterialCheckRecord
from module_admin.entity.do.material_check_detail_do import MaterialCheckDetail
from module_admin.entity.vo.material_check_vo import (
    MaterialCheckRecordModel,
    MaterialCheckRecordPageQueryModel,
    MaterialCheckDetailModel,
    MaterialCheckDetailPageQueryModel,
    DeleteMaterialCheckRecordModel,
)
from module_admin.entity.vo.bom_vo import BomPageQueryModel


class MaterialCheckService:
    """
    物料齐套检查服务层
    """

    @classmethod
    async def get_record_list_services(
        cls, db: AsyncSession, query_object: MaterialCheckRecordPageQueryModel, is_page: bool = False
    ) -> PageModel | list[MaterialCheckRecordModel]:
        record_list_result = await MaterialCheckRecordDao.get_record_list(db, query_object, is_page)
        return record_list_result

    @classmethod
    async def get_detail_list_services(
        cls, db: AsyncSession, query_object: MaterialCheckDetailPageQueryModel, is_page: bool = False
    ) -> PageModel | list[MaterialCheckDetailModel]:
        detail_list_result = await MaterialCheckDetailDao.get_detail_list(db, query_object, is_page)
        return detail_list_result

    @classmethod
    async def get_record_detail_services(cls, db: AsyncSession, record_id: int) -> MaterialCheckRecord | None:
        record = await MaterialCheckRecordDao.get_record_by_id(db, record_id)
        return record

    @classmethod
    async def check_material_complete_services(
        cls, db: AsyncSession, mold_id: int, checker_id: int, checker_name: str
    ) -> MaterialCheckRecord:
        """
        执行物料齐套检查
        """
        from module_admin.dao.bom_dao import BomDao
        from module_admin.dao.material_batch_dao import MaterialBatchDao
        from module_admin.dao.mold_dao import MoldDao

        mold = await MoldDao.get_mold_by_id(db, mold_id)
        mold_no = mold.mold_no if mold else None
        mold_name = mold.mold_name if mold else None

        bom_query = BomPageQueryModel(mold_id=mold_id, page_num=1, page_size=1000)
        bom_list = await BomDao.get_bom_list(db, bom_query, is_page=False)
        
        check_no = f'MC{datetime.now().strftime("%Y%m%d%H%M%S")}'
        
        record = MaterialCheckRecord(
            check_no=check_no,
            mold_id=mold_id,
            mold_no=mold_no,
            mold_name=mold_name,
            status=0,
            total_items=len(bom_list) if isinstance(bom_list, list) else 0,
            complete_items=0,
            incomplete_items=0,
            checker_id=checker_id,
            checker_name=checker_name,
            check_time=datetime.now(),
            created_at=datetime.now(),
            created_by=checker_id
        )
        
        saved_record = await MaterialCheckRecordDao.add_record_dao(db, record)
        
        from module_admin.dao.material_dao import MaterialDao
        
        complete_count = 0
        incomplete_count = 0
        details = []
        
        for bom in bom_list if isinstance(bom_list, list) else []:
            available_qty = 0.0
            material_id = bom.get('materialId') or bom.get('material_id')
            if material_id:
                material = await MaterialDao.get_by_id(db, material_id)
                available_qty = float(material.stock_quantity) if material and material.stock_quantity else 0.0
            
            req_qty = float(bom.get('quantity') or 0.0)
            
            detail = MaterialCheckDetail(
                record_id=saved_record.id,
                check_no=check_no,
                bom_id=bom.get('id'),
                material_id=material_id,
                material_no=bom.get('materialNo') or bom.get('material_no'),
                material_name=bom.get('materialName') or bom.get('material_name'),
                specification=bom.get('specification'),
                unit=bom.get('unit'),
                required_quantity=req_qty,
                available_quantity=available_qty,
                shortage_quantity=max(0.0, req_qty - available_qty),
                is_complete=1 if available_qty >= req_qty else 0,
                part_id=bom.get('partId') or bom.get('part_id'),
                part_name=bom.get('partName') or bom.get('part_name'),
                created_at=datetime.now()
            )
            details.append(detail)
            
            if detail.is_complete == 1:
                complete_count += 1
            else:
                incomplete_count += 1
        
        if details:
            await MaterialCheckDetailDao.add_details_dao(db, details)
        
        total_items = len(details) if details else 1
        complete_rate = round((complete_count / total_items) * 100, 2) if total_items > 0 else 0
        
        saved_record.complete_items = complete_count
        saved_record.incomplete_items = incomplete_count
        saved_record.complete_rate = complete_rate
        saved_record.status = 1
        saved_record.check_result = 1 if incomplete_count == 0 else 0
        saved_record.updated_at = datetime.now()
        
        is_complete = 1 if incomplete_count == 0 else 0
        await MoldDao.edit_mold_dao(db, {
            'id': mold_id,
            'material_complete': is_complete,
            'material_complete_date': datetime.now() if is_complete == 1 else None,
            'updated_at': datetime.now()
        })
        
        await db.commit()
        await db.refresh(saved_record)
        
        return saved_record

    @classmethod
    async def delete_record_services(cls, db: AsyncSession, delete_record: DeleteMaterialCheckRecordModel) -> None:
        record_id_list = delete_record.ids.split(',') if delete_record.ids else []
        if record_id_list:
            for record_id in record_id_list:
                await MaterialCheckDetailDao.delete_detail_by_record_dao(db, int(record_id))
            await MaterialCheckRecordDao.delete_record_dao(db, [int(record_id) for record_id in record_id_list])
            await db.commit()
