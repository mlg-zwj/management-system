from __future__ import annotations

import asyncio
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

import psycopg2
from psycopg2.extras import RealDictCursor
from sqlalchemy.ext.asyncio import AsyncSession

from config.env import ExternalHoursDbConfig
from exceptions.exception import ServiceException
from module_admin.dao.material_requirement_dao import MaterialRequirementDao
from module_admin.dao.mold_dao import MoldDao
from module_admin.dao.part_dao import PartDao
from module_admin.entity.vo.material_requirement_vo import (
    MaterialRequirementModel,
    MaterialRequirementQueryModel,
    MaterialRequirementPartLinkModel,
    MaterialRequirementSyncResultModel,
)


@dataclass
class RemoteJobSelectionResult:
    job_id: str | None = None
    dwg_file_name: str | None = None
    prt_file_name: str | None = None
    overlap_count: int = 0


class MaterialRequirementService:
    REMOTE_SHARED_GROUP_SOURCE = 'remote_cost_db_shared_group'
    REMOTE_PART_SOURCE = 'remote_cost_db_part'

    @classmethod
    async def sync_shared_group_requirements_by_mold_services(
        cls,
        db: AsyncSession,
        mold_id: int,
        current_user_id: int | None = None,
    ) -> MaterialRequirementSyncResultModel:
        mold = await MoldDao.get_mold_by_id(db, mold_id)
        if not mold:
            raise ServiceException('关联模具不存在')

        mold_no = str(getattr(mold, 'mold_no', '') or '').strip()
        if not mold_no:
            raise ServiceException('当前模具缺少模具编号，无法同步共料需求')

        parts = await PartDao.get_part_list_by_mold_id(db, mold_id)
        part_map = {
            str(getattr(item, 'part_no', '') or '').strip().upper(): item
            for item in parts
            if str(getattr(item, 'part_no', '') or '').strip()
        }
        part_nos = list(part_map.keys())

        await MaterialRequirementDao.hard_delete_by_mold_source_types(
            db,
            mold_id,
            [cls.REMOTE_SHARED_GROUP_SOURCE, cls.REMOTE_PART_SOURCE],
        )

        if not part_nos:
            await db.commit()
            return MaterialRequirementSyncResultModel(
                mold_id=mold_id,
                mold_no=mold_no,
                total_group_count=0,
                synced_requirement_count=0,
                linked_part_count=0,
                message='当前模具下暂无零件，已清理旧共料需求',
            )

        remote_job = await asyncio.to_thread(cls._select_best_remote_job, mold_no, part_nos)
        if not remote_job.job_id:
            await db.commit()
            return MaterialRequirementSyncResultModel(
                mold_id=mold_id,
                mold_no=mold_no,
                total_group_count=0,
                synced_requirement_count=0,
                linked_part_count=0,
                message='远端成本核算库未匹配到对应 job_id',
            )

        remote_rows = await asyncio.to_thread(cls._fetch_remote_job_rows, remote_job.job_id)
        part_rows: list[dict[str, Any]] = []
        member_rows: list[dict[str, Any]] = []
        relevant_groups: set[str] = set()
        for row in remote_rows:
            part_code = cls._clean(row.get('part_code'))
            if not part_code or part_code.upper() not in part_nos:
                continue
            group_code = cls._clean(row.get('shared_group_code'))
            if group_code:
                relevant_groups.add(group_code.upper())
                member_rows.append(row)
                continue
            part_rows.append(row)

        groups: dict[str, dict[str, Any]] = {}
        for row in member_rows:
            group_code = cls._clean(row.get('shared_group_code')).upper()
            group = groups.setdefault(group_code, {'members': [], 'board': None})
            group['members'].append(row)

        for row in remote_rows:
            group_code = cls._clean(row.get('shared_group_code'))
            part_code = cls._clean(row.get('part_code'))
            if not part_code:
                continue
            normalized_part_code = part_code.upper()
            if normalized_part_code in groups:
                current_board = groups[normalized_part_code].get('board')
                if current_board is None:
                    groups[normalized_part_code]['board'] = row
                    continue
                current_score = cls._score_board_candidate(current_board)
                next_score = cls._score_board_candidate(row)
                if next_score > current_score:
                    groups[normalized_part_code]['board'] = row

        board_part_codes = {
            cls._clean((group_data.get('board') or {}).get('part_code')).upper()
            for group_data in groups.values()
            if cls._clean((group_data.get('board') or {}).get('part_code'))
        }

        requirement_count = 0
        part_requirement_count = 0
        shared_requirement_count = 0
        linked_part_count = 0

        for row in part_rows:
            part_code = cls._clean(row.get('part_code'))
            if (part_code or '').upper() in board_part_codes:
                continue
            local_part = part_map.get((part_code or '').upper())
            if not local_part:
                continue
            requirement = await MaterialRequirementDao.add_requirement_dao(
                db,
                {
                    'mold_id': mold_id,
                    'part_id': int(getattr(local_part, 'id')),
                    'scope_type': 'part',
                    'source_type': cls.REMOTE_PART_SOURCE,
                    'source_job_id': remote_job.job_id,
                    'source_subgraph_id': cls._clean(row.get('subgraph_id')),
                    'board_part_code': part_code,
                    'board_part_name': cls._clean(row.get('part_name')),
                    'material_name': cls._clean(row.get('material')),
                    'length': cls._parse_decimal(row.get('length_mm')),
                    'width': cls._parse_decimal(row.get('width_mm')),
                    'height': cls._parse_decimal(row.get('thickness_mm')),
                    'weight': cls._parse_decimal(row.get('calculated_weight_kg')),
                    'quantity': cls._parse_decimal(row.get('quantity')),
                    'remark': cls._build_part_requirement_remark(remote_job, row),
                    'created_by': current_user_id,
                },
            )
            requirement_count += 1
            part_requirement_count += 1
            await MaterialRequirementDao.add_requirement_part_link_dao(
                db,
                {
                    'requirement_id': int(requirement.id),
                    'part_id': int(getattr(local_part, 'id')),
                    'source_part_code': part_code,
                    'source_part_name': cls._clean(row.get('part_name')),
                    'share_ratio': Decimal('1.0000'),
                    'required_quantity': cls._parse_decimal(row.get('quantity')),
                    'created_by': current_user_id,
                },
            )
            linked_part_count += 1

        for group_code, group_data in groups.items():
            board_row = group_data.get('board') or {}
            members = group_data.get('members') or []
            first_material = next(
                (cls._clean(item.get('material')) for item in [board_row, *members] if cls._clean(item.get('material'))),
                None,
            )
            requirement = await MaterialRequirementDao.add_requirement_dao(
                db,
                {
                    'mold_id': mold_id,
                    'scope_type': 'shared_group',
                    'shared_group_code': group_code,
                    'source_type': cls.REMOTE_SHARED_GROUP_SOURCE,
                    'source_job_id': remote_job.job_id,
                    'source_subgraph_id': cls._clean(board_row.get('subgraph_id')),
                    'board_part_code': cls._clean(board_row.get('part_code')) or group_code,
                    'board_part_name': cls._clean(board_row.get('part_name')),
                    'material_name': first_material,
                    'length': cls._parse_decimal(board_row.get('length_mm')),
                    'width': cls._parse_decimal(board_row.get('width_mm')),
                    'height': cls._parse_decimal(board_row.get('thickness_mm')),
                    'weight': cls._parse_decimal(board_row.get('calculated_weight_kg')),
                    'quantity': cls._parse_decimal(board_row.get('quantity')),
                    'remark': cls._build_requirement_remark(remote_job, board_row, members),
                    'created_by': current_user_id,
                },
            )
            requirement_count += 1
            shared_requirement_count += 1

            requirement_id = int(requirement.id)
            member_count = len(members)
            default_ratio = (Decimal('1') / Decimal(str(member_count))).quantize(Decimal('0.0001')) if member_count else None
            linked_part_codes: set[str] = set()

            board_part_code = cls._clean(board_row.get('part_code'))
            board_local_part = part_map.get((board_part_code or '').upper())
            if board_local_part and board_part_code:
                await MaterialRequirementDao.add_requirement_part_link_dao(
                    db,
                    {
                        'requirement_id': requirement_id,
                        'part_id': int(getattr(board_local_part, 'id')),
                        'source_part_code': board_part_code,
                        'source_part_name': cls._clean(board_row.get('part_name')),
                        'share_ratio': None,
                        'required_quantity': cls._parse_decimal(board_row.get('quantity')),
                        'created_by': current_user_id,
                    },
                )
                linked_part_count += 1
                linked_part_codes.add(board_part_code.upper())

            for member in members:
                part_code = cls._clean(member.get('part_code'))
                local_part = part_map.get((part_code or '').upper())
                if not local_part:
                    continue
                normalized_part_code = (part_code or '').upper()
                if normalized_part_code in linked_part_codes:
                    continue
                await MaterialRequirementDao.add_requirement_part_link_dao(
                    db,
                    {
                        'requirement_id': requirement_id,
                        'part_id': int(getattr(local_part, 'id')),
                        'source_part_code': part_code,
                        'source_part_name': cls._clean(member.get('part_name')),
                        'share_ratio': default_ratio,
                        'required_quantity': cls._parse_decimal(member.get('quantity')),
                        'created_by': current_user_id,
                    },
                )
                linked_part_count += 1
                linked_part_codes.add(normalized_part_code)

        await db.commit()
        return MaterialRequirementSyncResultModel(
            mold_id=mold_id,
            mold_no=mold_no,
            source_job_id=remote_job.job_id,
            total_group_count=len(groups),
            synced_requirement_count=requirement_count,
            linked_part_count=linked_part_count,
            message=f'物料需求同步完成：独占料 {part_requirement_count} 条，共料组 {shared_requirement_count} 条',
        )

    @classmethod
    async def get_requirement_list_by_mold_id_services(
        cls,
        db: AsyncSession,
        mold_id: int,
    ) -> list[MaterialRequirementModel]:
        requirement_rows = await MaterialRequirementDao.list_requirements_by_mold_id(db, mold_id)
        if not requirement_rows:
            return []
        requirement_ids = [int(item.id) for item in requirement_rows if getattr(item, 'id', None) is not None]
        link_rows = await MaterialRequirementDao.list_links_by_requirement_ids(db, requirement_ids)
        link_map: dict[int, list[MaterialRequirementPartLinkModel]] = {}
        for row in link_rows:
            requirement_id = int(row.get('requirement_id'))
            link_map.setdefault(requirement_id, []).append(MaterialRequirementPartLinkModel.model_validate(row))

        result: list[MaterialRequirementModel] = []
        for row in requirement_rows:
            payload = {**row.__dict__}
            payload.pop('_sa_instance_state', None)
            payload['linked_parts'] = link_map.get(int(row.id), [])
            result.append(MaterialRequirementModel.model_validate(payload))
        return cls._dedupe_requirement_models(result)

    @classmethod
    async def get_requirement_list_services(
        cls,
        db: AsyncSession,
        query_object: MaterialRequirementQueryModel,
    ) -> list[MaterialRequirementModel]:
        requirement_rows = await MaterialRequirementDao.list_requirements(
            db,
            mold_id=query_object.mold_id,
            material_name=query_object.material_name,
            shared_group_code=query_object.shared_group_code,
            scope_type=query_object.scope_type,
        )
        if not requirement_rows:
            return []
        requirement_ids = [int(item['id']) for item in requirement_rows if item.get('id') is not None]
        link_rows = await MaterialRequirementDao.list_links_by_requirement_ids(db, requirement_ids)
        link_map: dict[int, list[MaterialRequirementPartLinkModel]] = {}
        for row in link_rows:
            requirement_id = int(row.get('requirement_id'))
            link_map.setdefault(requirement_id, []).append(MaterialRequirementPartLinkModel.model_validate(row))

        result: list[MaterialRequirementModel] = []
        for row in requirement_rows:
            row['linked_parts'] = link_map.get(int(row['id']), [])
            result.append(MaterialRequirementModel.model_validate(row))
        return cls._dedupe_requirement_models(result)

    @classmethod
    async def get_requirement_list_by_part_id_services(
        cls,
        db: AsyncSession,
        part_id: int,
    ) -> list[MaterialRequirementModel]:
        requirement_rows = await MaterialRequirementDao.list_requirements_by_part_id(db, part_id)
        if not requirement_rows:
            return []
        requirement_ids = [int(item.id) for item in requirement_rows if getattr(item, 'id', None) is not None]
        link_rows = await MaterialRequirementDao.list_links_by_requirement_ids(db, requirement_ids)
        link_map: dict[int, list[MaterialRequirementPartLinkModel]] = {}
        for row in link_rows:
            requirement_id = int(row.get('requirement_id'))
            link_map.setdefault(requirement_id, []).append(MaterialRequirementPartLinkModel.model_validate(row))

        result: list[MaterialRequirementModel] = []
        for row in requirement_rows:
            payload = {**row.__dict__}
            payload.pop('_sa_instance_state', None)
            payload['linked_parts'] = link_map.get(int(row.id), [])
            result.append(MaterialRequirementModel.model_validate(payload))
        return cls._dedupe_requirement_models(result)

    @classmethod
    def _select_best_remote_job(cls, mold_no: str, part_nos: list[str]) -> RemoteJobSelectionResult:
        candidates = cls._build_mold_candidates(mold_no)
        if not candidates:
            return RemoteJobSelectionResult()
        pattern_values = [f'%{candidate}%' for candidate in candidates]
        conn = psycopg2.connect(
            host=ExternalHoursDbConfig.remote_pg_host,
            port=ExternalHoursDbConfig.remote_pg_port,
            dbname=ExternalHoursDbConfig.remote_pg_db,
            user=ExternalHoursDbConfig.remote_pg_user,
            password=ExternalHoursDbConfig.remote_pg_password,
            connect_timeout=5,
        )
        with conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                cursor.execute(
                    """
                    WITH matched_jobs AS (
                        SELECT
                            j.job_id::text AS job_id,
                            j.dwg_file_name,
                            j.prt_file_name,
                            COALESCE(j.updated_at, j.created_at) AS sort_time
                        FROM public.jobs j
                        WHERE (
                            COALESCE(j.dwg_file_name, '') ILIKE ANY(%s)
                            OR COALESCE(j.prt_file_name, '') ILIKE ANY(%s)
                        )
                    )
                    SELECT
                        mj.job_id,
                        mj.dwg_file_name,
                        mj.prt_file_name,
                        COUNT(*) FILTER (WHERE s.part_code = ANY(%s)) AS overlap_count
                    FROM matched_jobs mj
                    JOIN public.subgraphs s ON s.job_id::text = mj.job_id
                    GROUP BY mj.job_id, mj.dwg_file_name, mj.prt_file_name, mj.sort_time
                    ORDER BY overlap_count DESC, mj.sort_time DESC
                    LIMIT 1
                    """,
                    (pattern_values, pattern_values, part_nos),
                )
                row = cursor.fetchone()
        if not row:
            return RemoteJobSelectionResult()
        return RemoteJobSelectionResult(
            job_id=row.get('job_id'),
            dwg_file_name=row.get('dwg_file_name'),
            prt_file_name=row.get('prt_file_name'),
            overlap_count=int(row.get('overlap_count') or 0),
        )

    @classmethod
    def _fetch_remote_job_rows(cls, job_id: str) -> list[dict[str, Any]]:
        conn = psycopg2.connect(
            host=ExternalHoursDbConfig.remote_pg_host,
            port=ExternalHoursDbConfig.remote_pg_port,
            dbname=ExternalHoursDbConfig.remote_pg_db,
            user=ExternalHoursDbConfig.remote_pg_user,
            password=ExternalHoursDbConfig.remote_pg_password,
            connect_timeout=5,
        )
        with conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                cursor.execute(
                    """
                    SELECT
                        s.job_id::text AS job_id,
                        s.subgraph_id,
                        s.part_code,
                        s.part_name,
                        f.has_material_preparation AS shared_group_code,
                        f.material,
                        f.quantity,
                        f.length_mm,
                        f.width_mm,
                        f.thickness_mm,
                        COALESCE(f.calculated_weight_kg, s.weight_kg) AS calculated_weight_kg
                    FROM public.subgraphs s
                    LEFT JOIN LATERAL (
                        SELECT
                            ft.has_material_preparation,
                            ft.material,
                            ft.quantity,
                            ft.length_mm,
                            ft.width_mm,
                            ft.thickness_mm,
                            ft.calculated_weight_kg
                        FROM public.features ft
                        WHERE ft.job_id = s.job_id
                          AND ft.subgraph_id = s.subgraph_id
                        ORDER BY
                            COALESCE(ft.version, 0) DESC,
                            COALESCE(ft.created_at, TIMESTAMP 'epoch') DESC,
                            ft.feature_id DESC
                        LIMIT 1
                    ) f ON TRUE
                    WHERE s.job_id::text = %s
                    ORDER BY
                        CASE WHEN f.has_material_preparation IS NOT NULL AND BTRIM(f.has_material_preparation) <> '' THEN 0 ELSE 1 END,
                        f.has_material_preparation NULLS LAST,
                        s.part_code,
                        s.subgraph_id
                    """,
                    (job_id,),
                )
                return list(cursor.fetchall())

    @classmethod
    def _build_mold_candidates(cls, mold_no: str | None) -> list[str]:
        normalized = cls._clean(mold_no)
        if not normalized:
            return []
        candidates: list[str] = []
        for item in [normalized, normalized.replace('-', '.'), normalized.replace('.', '-')]:
            if item and item not in candidates:
                candidates.append(item)
        return candidates

    @classmethod
    def _build_requirement_remark(
        cls,
        remote_job: RemoteJobSelectionResult,
        board_row: dict[str, Any],
        members: list[dict[str, Any]],
    ) -> str:
        remark_parts = []
        if remote_job.dwg_file_name:
            remark_parts.append(f'dwg={remote_job.dwg_file_name}')
        if remote_job.prt_file_name:
            remark_parts.append(f'prt={remote_job.prt_file_name}')
        if board_row.get('subgraph_id'):
            remark_parts.append(f'board_subgraph={board_row.get("subgraph_id")}')
        if members:
            member_codes = [cls._clean(item.get('part_code')) for item in members if cls._clean(item.get('part_code'))]
            if member_codes:
                remark_parts.append(f'members={",".join(member_codes)}')
        return '; '.join(remark_parts) if remark_parts else 'remote_cost_db_shared_group'

    @classmethod
    def _build_part_requirement_remark(
        cls,
        remote_job: RemoteJobSelectionResult,
        row: dict[str, Any],
    ) -> str:
        remark_parts = []
        if remote_job.dwg_file_name:
            remark_parts.append(f'dwg={remote_job.dwg_file_name}')
        if remote_job.prt_file_name:
            remark_parts.append(f'prt={remote_job.prt_file_name}')
        if row.get('subgraph_id'):
            remark_parts.append(f'subgraph={row.get("subgraph_id")}')
        if row.get('part_code'):
            remark_parts.append(f'part={row.get("part_code")}')
        return '; '.join(remark_parts) if remark_parts else 'remote_cost_db_part'

    @classmethod
    def _dedupe_requirement_models(
        cls,
        rows: list[MaterialRequirementModel],
    ) -> list[MaterialRequirementModel]:
        grouped: dict[str, MaterialRequirementModel] = {}
        for row in rows:
            key = '|'.join(
                [
                    str(row.mold_id or ''),
                    str(row.scope_type or ''),
                    str(row.source_job_id or ''),
                    str(row.shared_group_code or ''),
                    str(row.board_part_code or ''),
                    str(row.part_id or ''),
                ]
            )
            existing = grouped.get(key)
            if existing is None:
                grouped[key] = row
                continue

            existing_score = cls._score_requirement_model(existing)
            next_score = cls._score_requirement_model(row)
            merged_links = cls._merge_requirement_links(existing.linked_parts, row.linked_parts)
            chosen = row if next_score > existing_score else existing
            grouped[key] = chosen.model_copy(update={'linked_parts': merged_links})

        return list(grouped.values())

    @classmethod
    def _score_requirement_model(cls, row: MaterialRequirementModel) -> int:
        score = 0
        if row.mold_no or row.mold_name:
            score += 1
        if row.board_part_name:
            score += 1
        if row.material_name:
            score += 1
        if row.length is not None:
            score += 1
        if row.width is not None:
            score += 1
        if row.height is not None:
            score += 1
        if row.weight is not None:
            score += 1
        return score

    @classmethod
    def _merge_requirement_links(
        cls,
        left: list[MaterialRequirementPartLinkModel] | None,
        right: list[MaterialRequirementPartLinkModel] | None,
    ) -> list[MaterialRequirementPartLinkModel]:
        result: dict[str, MaterialRequirementPartLinkModel] = {}
        for item in [*(left or []), *(right or [])]:
            key = '|'.join(
                [
                    str(item.part_id or ''),
                    str(item.part_no or item.source_part_code or ''),
                    str(item.part_name or item.source_part_name or ''),
                ]
            )
            if key not in result:
                result[key] = item
        return list(result.values())

    @classmethod
    def _score_board_candidate(cls, row: dict[str, Any]) -> int:
        score = 0
        if cls._clean(row.get('part_name')):
            score += 1
        if cls._clean(row.get('material')):
            score += 1
        if cls._parse_decimal(row.get('length_mm')) is not None:
            score += 1
        if cls._parse_decimal(row.get('width_mm')) is not None:
            score += 1
        if cls._parse_decimal(row.get('thickness_mm')) is not None:
            score += 1
        if cls._parse_decimal(row.get('calculated_weight_kg')) is not None:
            score += 1
        return score

    @staticmethod
    def _clean(value: Any) -> str | None:
        text = str(value or '').strip()
        return text or None

    @staticmethod
    def _parse_decimal(value: Any) -> Decimal | None:
        if value in (None, ''):
            return None
        if isinstance(value, Decimal):
            return value
        try:
            return Decimal(str(value).strip())
        except Exception:
            return None
