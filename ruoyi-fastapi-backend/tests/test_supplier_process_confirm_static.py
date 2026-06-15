import sys
import unittest
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
sys.argv = [sys.argv[0]]


class SupplierProcessConfirmStaticTestCase(unittest.TestCase):
    def test_controller_exposes_required_routes(self):
        content = (
            BACKEND_ROOT
            / 'module_admin'
            / 'controller'
            / 'supplier_process_confirm_controller.py'
        ).read_text(encoding='utf-8')

        self.assertIn("prefix='/supplier-process-confirm'", content)
        self.assertIn("'/create'", content)
        self.assertIn("'/confirm'", content)
        self.assertIn("'/supplier/list'", content)
        self.assertIn("'/cancel/execute'", content)
        self.assertIn("UserInterfaceAuthDependency('supplierProcessConfirm:create')", content)
        self.assertIn("UserInterfaceAuthDependency('supplierProcessConfirm:list')", content)
        self.assertIn("UserInterfaceAuthDependency('supplierProcessConfirm:cancel')", content)

    def test_service_contains_supplier_and_inbound_guards(self):
        content = (
            BACKEND_ROOT
            / 'module_admin'
            / 'service'
            / 'supplier_process_confirm_service.py'
        ).read_text(encoding='utf-8')

        self.assertIn("RESULT_PROCESSED = 'processed'", content)
        self.assertIn("RESULT_NOT_PROCESSED = 'not_processed'", content)
        self.assertIn('供应商尚未确认，不允许继续操作', content)
        self.assertIn('供应商已加工，不允许撤单/退单', content)
        self.assertIn('委外单已入库，不能直接撤单', content)
        self.assertIn('MaterialInboundDetail.outsource_order_id', content)
        self.assertIn('供应商待接单，内部直接撤单', content)
        self.assertIn('directCancel', content)

    def test_service_contains_direct_delivery_change_back_guard(self):
        content = (
            BACKEND_ROOT
            / 'module_admin'
            / 'service'
            / 'supplier_process_confirm_service.py'
        ).read_text(encoding='utf-8')

        self.assertIn("RECEIVE_MODE_DIRECT_TO_OUTSOURCE = 'direct_to_outsource'", content)
        self.assertIn("RECEIVE_MODE_COMPANY_WAREHOUSE = 'company_warehouse'", content)
        self.assertIn("PurchaseDirectDelivery.status == cls.DIRECT_DELIVERY_SHIPPING", content)
        self.assertIn('PurchaseDirectDelivery.supplier_delivery_time.is_(None)', content)
        self.assertIn('委外撤单，采购直送改送本公司仓库', content)

    def test_service_creates_targeted_process_confirm_notices(self):
        content = (
            BACKEND_ROOT
            / 'module_admin'
            / 'service'
            / 'supplier_process_confirm_service.py'
        ).read_text(encoding='utf-8')

        self.assertIn('MessageCenterService.create_targeted_business_notice', content)
        self.assertIn('NotificationRecipientService.resolve_supplier_partner_user_ids', content)
        self.assertIn('NotificationRecipientService.resolve_processor_partner_user_ids', content)
        self.assertIn('recipient_user_ids=recipient_ids', content)
        self.assertIn("business_type='supplier_process_confirm'", content)
        self.assertIn("route_path='/supplier/processConfirm/index'", content)

    def test_supplier_order_list_exposes_pending_cancel_confirm(self):
        content = (
            BACKEND_ROOT
            / 'module_admin'
            / 'service'
            / 'purchase_supplier_delivery_service.py'
        ).read_text(encoding='utf-8')

        self.assertIn('SupplierProcessConfirmDao.get_pending_by_sources', content)
        self.assertIn("row['pendingProcessConfirmId']", content)
        self.assertIn("row['hasPendingCancelConfirm']", content)


if __name__ == '__main__':
    unittest.main()
