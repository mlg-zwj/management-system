import sys
import types
import unittest
from pathlib import Path

from sqlalchemy.orm import DeclarativeBase

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
sys.argv = [sys.argv[0]]


class _TestBase(DeclarativeBase):
    pass


config_database_stub = types.ModuleType('config.database')
config_database_stub.Base = _TestBase
sys.modules['config.database'] = config_database_stub

from module_admin.entity.do.partner_do import Partner
from module_admin.entity.do.purchase_request_split_group_do import PurchaseRequestSplitGroup
from module_admin.entity.do.receive_site_do import ReceiveSite
from module_admin.entity.do.supplier_receive_site_priority_do import SupplierReceiveSitePriority


class ReceiveSiteModelTestCase(unittest.TestCase):
    def test_receive_site_model_contains_required_columns(self):
        self.assertEqual(ReceiveSite.__tablename__, 'receive_site')
        self.assertIn('site_code', ReceiveSite.__table__.columns)
        self.assertIn('site_name', ReceiveSite.__table__.columns)
        self.assertIn('site_type', ReceiveSite.__table__.columns)
        self.assertIn('ref_id', ReceiveSite.__table__.columns)
        self.assertIn('province_code', ReceiveSite.__table__.columns)
        self.assertIn('city_code', ReceiveSite.__table__.columns)
        self.assertIn('address', ReceiveSite.__table__.columns)

    def test_supplier_receive_site_priority_model_contains_required_columns(self):
        self.assertEqual(SupplierReceiveSitePriority.__tablename__, 'supplier_receive_site_priority')
        self.assertIn('supplier_id', SupplierReceiveSitePriority.__table__.columns)
        self.assertIn('receive_site_id', SupplierReceiveSitePriority.__table__.columns)
        self.assertIn('priority_level', SupplierReceiveSitePriority.__table__.columns)
        self.assertIn('priority_type', SupplierReceiveSitePriority.__table__.columns)

    def test_split_group_and_partner_models_expose_receive_site_fields(self):
        self.assertIn('receive_site_id', PurchaseRequestSplitGroup.__table__.columns)
        self.assertIn('receive_site_name', PurchaseRequestSplitGroup.__table__.columns)
        self.assertIn('receive_site_type', PurchaseRequestSplitGroup.__table__.columns)
        self.assertIn('receive_address_snapshot', PurchaseRequestSplitGroup.__table__.columns)
        self.assertIn('province_code', Partner.__table__.columns)
        self.assertIn('city_code', Partner.__table__.columns)
        self.assertIn('district_code', Partner.__table__.columns)
        self.assertIn('address', Partner.__table__.columns)


if __name__ == '__main__':
    unittest.main()
