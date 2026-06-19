from __future__ import annotations

from backend.app.modules.procurement.adapters.buyer_receive_sites import (
    fallback_receive_sites,
    normalize_receive_sites,
)


def test_normalize_receive_sites_accepts_nested_erp_rows_and_dedupes() -> None:
    sites = normalize_receive_sites(
        {
            "data": {
                "rows": [
                    {
                        "siteId": "8",
                        "siteName": "即墨",
                        "siteType": "factory",
                        "addressSnapshot": "即墨厂区",
                    },
                    {"receiveSiteId": 8, "receiveSiteName": "即墨重复"},
                    {"receiveSiteId": "OS-1", "receiveSiteName": "委外A", "receiveSiteType": "outsource"},
                ]
            }
        }
    )

    assert sites == [
        {
            "receiveSiteId": 8,
            "receiveSiteName": "即墨",
            "receiveSiteType": "factory",
            "receiveAddressSnapshot": "即墨厂区",
            "siteTypeLabel": "本厂",
        },
        {
            "receiveSiteId": "OS-1",
            "receiveSiteName": "委外A",
            "receiveSiteType": "outsource",
            "receiveAddressSnapshot": "委外A",
            "siteTypeLabel": "委外点",
        },
    ]


def test_fallback_receive_sites_accepts_config_json_or_default() -> None:
    assert fallback_receive_sites(
        '[{"receiveSiteId": 3, "receiveSiteName": "苏州", "receiveSiteType": "factory"}]'
    )[0] == {
        "receiveSiteId": 3,
        "receiveSiteName": "苏州",
        "receiveSiteType": "factory",
        "receiveAddressSnapshot": "苏州",
        "siteTypeLabel": "本厂",
    }
    assert fallback_receive_sites("bad-json")[0]["receiveSiteName"] == "青岛"
