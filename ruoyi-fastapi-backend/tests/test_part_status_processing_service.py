import asyncio
import sys
from types import SimpleNamespace
from datetime import datetime

sys.argv = [sys.argv[0]]

from module_admin.entity.vo.part_status_vo import PartProcessingQueryModel
from module_admin.service.part_status_service import PartStatusService


def _run(awaitable):
    return asyncio.run(awaitable)


def test_part_processing_service_returns_summary_and_operations(monkeypatch):
    async def fake_collect_processing_rows(query_db, mold_no, part_no, project_no):
        assert mold_no == 'M250238-P4'
        assert part_no == 'UB-07'
        assert project_no == 'M250238'
        return [
            {
                'reference': 'OP-1',
                'work_order_no': 'WO202606120001',
                'project_code': 'M250238',
                'mold_code': 'M250238-P4',
                'part_code': 'M250238-P4-UB-07',
                'operation_name': 'M250238-P4-UB-07 CNC',
                'process_name': 'CNC',
                'operation_sequence': 10,
                'face_detail': 'A',
                'resources': 'CNC01, CNC02',
                'plan_hours': 1.25,
                'quantity': 10,
                'quantity_completed': 5,
                'unit': 'pcs',
                'startdate': datetime(2026, 6, 12, 8, 0, 0),
                'enddate': datetime(2026, 6, 12, 10, 0, 0),
                'actual_start': datetime(2026, 6, 12, 8, 5, 0),
                'actual_end': None,
                'operationplan_status': 'confirmed',
                'is_outsourced': False,
                'outsource_id': '',
                'latest_report_type': 'progress',
                'latest_report_time': datetime(2026, 6, 12, 9, 0, 0),
                'latest_report_progress': 50,
                'latest_report_remark': 'half done',
            },
            {
                'reference': 'OP-2',
                'work_order_no': 'WO202606120001',
                'project_code': 'M250238',
                'mold_code': 'M250238-P4',
                'part_code': 'M250238-P4-UB-07',
                'operation_name': 'M250238-P4-UB-07 EDM',
                'process_name': 'EDM',
                'operation_sequence': 20,
                'resources': '',
                'quantity': 10,
                'quantity_completed': 10,
                'operationplan_status': 'completed',
                'is_outsourced': False,
                'latest_report_type': 'complete',
            },
        ]

    async def fake_get_part(query_db, mold_no, part_no):
        return SimpleNamespace(
            id=1,
            part_no=part_no,
            part_name='上垫板',
            mold_no=mold_no,
            process_id='PROC-1',
            process_name='标准加工',
            category='模板',
            material='45#',
            hardness='HRC',
            surface_treatment='',
            dimension='100x80x20',
            length=100,
            width=80,
            height=20,
            weight=1.25,
            drawing_no='DRW-1',
            drawing_version='A',
            quantity=1,
            completed_quantity=0,
            status='machining',
            nc_program_status_label='已齐套',
        )

    monkeypatch.setattr(PartStatusService, '_collect_processing_rows', fake_collect_processing_rows)
    monkeypatch.setattr(PartStatusService, '_get_part', fake_get_part)

    result = _run(
        PartStatusService.get_part_processing_services(
            object(),
            PartProcessingQueryModel(moldNo='M250238-P4', partNo='UB-07', projectNo='M250238'),
        )
    )

    assert result['query'] == {
        'moldNo': 'M250238-P4',
        'partNo': 'UB-07',
        'projectNo': 'M250238',
    }
    assert result['summary']['operationCount'] == 2
    assert result['summary']['completedCount'] == 1
    assert result['summary']['runningCount'] == 1
    assert result['summary']['progress'] == 75
    assert result['part']['partName'] == '上垫板'
    assert result['part']['material'] == '45#'
    assert result['operations'][0]['equipment'] == 'CNC01'
    assert result['operations'][0]['resources'] == ['CNC01', 'CNC02']
    assert result['operations'][0]['status'] == 'running'
    assert result['operations'][0]['latestReportTime'] == '2026-06-12T09:00:00'
