from types import SimpleNamespace

from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.vo.purchase_decision_vo import PurchaseDecisionAutoRouteResultModel


class PurchaseSplitAutoRouteService:
    @staticmethod
    def _build_auto_route_user(operator_id: int | None, operator_name: str | None):
        return SimpleNamespace(
            roles=['purchase_user'],
            user=SimpleNamespace(
                user_id=int(operator_id or 0),
                nick_name=operator_name,
                user_name=operator_name or 'system',
                admin=int(operator_id or 0) == 1,
                role=[],
            ),
        )

    @staticmethod
    def _persisted_group_id(persisted_group) -> int:
        return int(persisted_group['id']) if isinstance(persisted_group, dict) else int(persisted_group.id)

    @staticmethod
    def _persisted_group_no(persisted_group) -> str | None:
        return str(persisted_group.get('group_no')) if isinstance(persisted_group, dict) else getattr(persisted_group, 'group_no', None)

    @staticmethod
    def _auto_route_supplier_ids(group: dict, candidate_payloads: list[dict]) -> list[int]:
        supplier_ids: list[int] = []
        if group.get('supplier_id') is not None:
            supplier_ids.append(int(group['supplier_id']))
        for payload in candidate_payloads:
            partner_id = payload.get('partner_id')
            if partner_id is not None:
                supplier_ids.append(int(partner_id))
        result = []
        seen = set()
        for supplier_id in supplier_ids:
            if supplier_id in seen:
                continue
            seen.add(supplier_id)
            result.append(supplier_id)
        return result

    @staticmethod
    def _auto_route_strategy(group: dict) -> str:
        if (
            group.get('process_type') == 'direct_order'
            or group.get('final_confirmed_price') is not None
            or group.get('price_status') == 'priced'
        ):
            return 'direct_order'
        return 'inquiry'

    @staticmethod
    def _load_action_service():
        from module_admin.service.procurement_agent_action_service import ProcurementAgentActionService

        return ProcurementAgentActionService

    @classmethod
    async def _auto_route_confirmed_split_groups(
        cls,
        db: AsyncSession,
        *,
        groups: list[dict],
        persisted_groups: list,
        candidate_payloads_by_group_id: dict[int, list[dict]],
        operator_id: int | None,
        operator_name: str | None,
    ) -> list[PurchaseDecisionAutoRouteResultModel]:
        if not groups or not persisted_groups:
            return []

        action_service = cls._load_action_service()
        current_user = cls._build_auto_route_user(operator_id, operator_name)
        route_results: list[PurchaseDecisionAutoRouteResultModel] = []
        for group, persisted_group in zip(groups, persisted_groups):
            group_id = cls._persisted_group_id(persisted_group)
            group_no = cls._persisted_group_no(persisted_group)
            candidate_payloads = candidate_payloads_by_group_id.get(group_id, [])
            supplier_ids = cls._auto_route_supplier_ids(group, candidate_payloads)
            strategy = cls._auto_route_strategy(group)
            if not supplier_ids:
                route_results.append(
                    PurchaseDecisionAutoRouteResultModel(
                        group_id=group_id,
                        group_no=group_no,
                        strategy=strategy,
                        status='failed',
                        message='自动路由缺少候选供应商',
                    )
                )
                continue

            payload = {
                'requestKey': f'auto-route:split:{group_id}:{strategy}',
                'groupId': group_id,
                'supplierIds': supplier_ids,
                'deliveryDate': group.get('delivery_date'),
                'pricingMode': group.get('pricing_mode'),
                'suggestedPrice': group.get('suggested_price'),
                'finalConfirmedPrice': group.get('final_confirmed_price'),
                'pricingRemark': group.get('pricing_remark') or '拆单完成后系统自动决策路由',
            }
            try:
                if strategy == 'direct_order':
                    payload['createOrder'] = True
                    payload['autoAwardPriced'] = True
                    result = await action_service.dispatch_quote(
                        db,
                        payload=payload,
                        current_user=current_user,
                    )
                    auto_routed = bool(result.get('autoRouted'))
                    route_preview = result.get('routePreview') or {}
                    route_status = route_preview.get('routeStatus') or result.get('routeReason')
                    if result.get('blocked') or route_status == 'blocked':
                        route_results.append(
                            PurchaseDecisionAutoRouteResultModel(
                                group_id=group_id,
                                group_no=group_no,
                                strategy='direct_order',
                                status='blocked',
                                message='ERP 路由预览阻断，需人工处理',
                            )
                        )
                        continue
                    if result.get('manualReview') or route_status == 'manual_review' or not auto_routed:
                        route_results.append(
                            PurchaseDecisionAutoRouteResultModel(
                                group_id=group_id,
                                group_no=group_no,
                                strategy='direct_order',
                                status='manual_review',
                                message='已有价格但未能自动下单，需人工复核供应商、价格或交期',
                            )
                        )
                        continue
                    order_payload = result.get('order') or {}
                    order_rows = order_payload.get('orders') if isinstance(order_payload, dict) else []
                    first_order = order_rows[0] if isinstance(order_rows, list) and order_rows else {}
                    route_results.append(
                        PurchaseDecisionAutoRouteResultModel(
                            group_id=group_id,
                            group_no=group_no,
                            strategy='direct_order',
                            status='routed',
                            message='已有价格，已自动生成采购订单并派发供应商接单',
                            dispatch_id=result.get('dispatchId'),
                            order_id=result.get('orderId'),
                            order_no=first_order.get('orderNo') or first_order.get('order_no'),
                        )
                    )
                else:
                    payload['autoAwardPriced'] = True
                    result = await action_service.dispatch_quote(
                        db,
                        payload=payload,
                        current_user=current_user,
                    )
                    auto_routed = bool(result.get('autoRouted'))
                    route_preview = result.get('routePreview') or {}
                    route_status = route_preview.get('routeStatus') or result.get('routeReason')
                    if result.get('blocked') or route_status == 'blocked':
                        route_results.append(
                            PurchaseDecisionAutoRouteResultModel(
                                group_id=group_id,
                                group_no=group_no,
                                strategy='inquiry',
                                status='blocked',
                                message='ERP 路由预览阻断，需人工处理',
                            )
                        )
                        continue
                    if result.get('manualReview') or route_status == 'manual_review':
                        route_results.append(
                            PurchaseDecisionAutoRouteResultModel(
                                group_id=group_id,
                                group_no=group_no,
                                strategy='inquiry',
                                status='manual_review',
                                message='ERP 路由预览要求人工复核，未自动发布询价',
                            )
                        )
                        continue
                    route_results.append(
                        PurchaseDecisionAutoRouteResultModel(
                            group_id=group_id,
                            group_no=group_no,
                            strategy='direct_order' if auto_routed else 'inquiry',
                            status='routed',
                            message='路由预览发现已有价格，已自动派单' if auto_routed else '无完整价格，已自动发布询价',
                            dispatch_id=result.get('dispatchId'),
                            dispatch_ids=[int(item) for item in result.get('dispatchIds', [])],
                            order_id=result.get('orderId'),
                            order_no=(result.get('order') or {}).get('orders', [{}])[0].get('orderNo')
                            if isinstance(result.get('order'), dict) and (result.get('order') or {}).get('orders')
                            else None,
                        )
                    )
            except Exception as exc:
                if hasattr(db, 'rollback'):
                    await db.rollback()
                route_results.append(
                    PurchaseDecisionAutoRouteResultModel(
                        group_id=group_id,
                        group_no=group_no,
                        strategy=strategy,
                        status='failed',
                        message=str(exc),
                    )
                )
        return route_results
