from __future__ import annotations

from module_entrust.service.entrust_order_display import display_order_status_label


def test_display_order_status_label_matches_menu_shipping() -> None:
    label = display_order_status_label(
        {
            'status': 'open',
            'stage': 'shipping',
            'material_preparation': 'our_side',
            'material_supply_status': 'shipped',
        }
    )
    assert label == '成品在途'


def test_display_order_status_label_shows_material_supply_in_receiving_stage() -> None:
    label = display_order_status_label(
        {
            'status': 'open',
            'stage': 'material_receiving',
            'material_preparation': 'our_side',
            'material_supply_status': 'shipped',
        }
    )
    assert label == '已发货'
