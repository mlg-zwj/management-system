"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { useSearchParams } from "next/navigation";
import {
  listSupplierOrders,
  type ProcurementOrderAssignment,
} from "@/lib/api";
import { SupplierOrderHome } from "./SupplierOrderHome";
import { SupplierOrderSessionPanel } from "./SupplierOrderSessionPanel";
import { uniqueSupplierOrders } from "./supplierOrderHomeModel";

export function SupplierResidentWorkbench({
  busy,
  onOpenExceptionReport,
}: {
  busy: boolean;
  onOpenExceptionReport: (order: ProcurementOrderAssignment) => void;
}) {
  const searchParams = useSearchParams();
  const requestedOrderId = useMemo(
    () => (searchParams.get("supplierOrderId") ?? "").trim() || null,
    [searchParams],
  );
  const [orders, setOrders] = useState<ProcurementOrderAssignment[]>([]);
  const [ordersLoading, setOrdersLoading] = useState(false);
  const [selectedOrderId, setSelectedOrderId] = useState<string | null>(null);
  const [notice, setNotice] = useState("");
  const selectedOrder = useMemo(
    () => orders.find((order) => order.id === selectedOrderId) ?? null,
    [orders, selectedOrderId],
  );

  const loadOrders = useCallback(async () => {
    setOrdersLoading(true);
    setNotice("");
    try {
      const nextOrders = await listSupplierOrders();
      const uniqueOrders = uniqueSupplierOrders(nextOrders);
      setOrders(uniqueOrders);
      const requestedOrderExists = Boolean(
        requestedOrderId && uniqueOrders.some((order) => order.id === requestedOrderId),
      );
      setSelectedOrderId((current) => {
        if (requestedOrderExists) {
          return requestedOrderId;
        }
        return current && uniqueOrders.some((order) => order.id === current) ? current : null;
      });
      if (requestedOrderId && !requestedOrderExists) {
        setNotice("未在当前供应商实时订单列表中找到该订单，请刷新或从列表中重新选择。");
      }
    } catch (error) {
      setNotice(error instanceof Error ? error.message : "供应商订单读取失败，请刷新后重试。");
    } finally {
      setOrdersLoading(false);
    }
  }, [requestedOrderId]);

  useEffect(() => {
    void loadOrders();
  }, [loadOrders]);

  function openOrder(order?: ProcurementOrderAssignment) {
    if (!order) {
      void loadOrders();
      return;
    }
    setNotice("");
    setSelectedOrderId(order.id);
  }

  function openExceptionReport(order: ProcurementOrderAssignment) {
    setSelectedOrderId(order.id);
    onOpenExceptionReport(order);
  }

  function updateOrderFromAction(updated: ProcurementOrderAssignment) {
    setOrders((current) => {
      const next = current.map((order) => (order.id === updated.id ? updated : order));
      return uniqueSupplierOrders(next.some((order) => order.id === updated.id) ? next : [updated, ...current]);
    });
    setSelectedOrderId(updated.id);
    void loadOrders();
  }

  return (
    <section className="workflow-action-panel supplier-resident-realtime-workbench">
      <SupplierOrderHome
        busy={busy}
        hasActionCredential
        orderPickerOpen={false}
        orders={orders}
        ordersLoading={ordersLoading}
        onCloseOrderPicker={() => undefined}
        onOpenNewSessionPicker={() => setNotice("当前已在供应商常驻工作台，可直接选择订单处理。")}
        onOpenResidentSession={openOrder}
        onRefresh={() => void loadOrders()}
        onStartExceptionSession={openExceptionReport}
      />
      {notice ? <div className="settings-notice">{notice}</div> : null}
      {selectedOrder ? (
        <SupplierOrderSessionPanel
          assignment={selectedOrder}
          onOpenExceptionReport={openExceptionReport}
          onOrderUpdated={updateOrderFromAction}
        />
      ) : null}
    </section>
  );
}
