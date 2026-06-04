from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def test_workshop_virtual_equipment_display_deduplicates_code_and_name():
    page = (
        ROOT
        / 'ruoyi-fastapi-frontend'
        / 'src'
        / 'views'
        / 'warehouse'
        / 'workshopVirtual'
        / 'index.vue'
    ).read_text(encoding='utf-8')

    assert 'new Set(values)' in page
    assert "[row.equipmentCode, row.equipmentName].filter(Boolean).join(' ')" not in page
