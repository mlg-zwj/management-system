"use client";

import { useMemo, useState } from "react";
import {
  AlertTriangle,
  ChevronDown,
  ClipboardList,
  Loader2,
  MessageSquarePlus,
  RefreshCw,
  Search,
  Truck,
  X,
} from "lucide-react";

import type { ProcurementOrderAssignment } from "@/lib/api";

import {
  canSupplierReplyOrder,
  canSupplierShipOrder,
  groupSupplierOrdersByMold,
  supplierOrderDetailCount,
  supplierOrderNo,
  supplierOrderRequiresPrice,
  supplierOrderStatusLabel,
  supplierOrderTimeLabel,
  supplierOrderType,
  supplierTodoSections,
} from "./supplierOrderHomeModel";

type SupplierOrderHomeProps = {
  busy: boolean;
  hasActionCredential: boolean;
  orderPickerOpen: boolean;
  orders: ProcurementOrderAssignment[];
  ordersLoading: boolean;
  onCloseOrderPicker: () => void;
  onOpenNewSessionPicker: () => void;
  onOpenResidentSession: (order?: ProcurementOrderAssignment) => void;
  onRefresh: () => void;
  onStartExceptionSession: (order: ProcurementOrderAssignment) => void;
};

export function SupplierOrderHome({
  busy,
  hasActionCredential,
  orderPickerOpen,
  orders,
  ordersLoading,
  onCloseOrderPicker,
  onOpenNewSessionPicker,
  onOpenResidentSession,
  onRefresh,
  onStartExceptionSession,
}: SupplierOrderHomeProps) {
  const [view, setView] = useState<"todo" | "active">("todo");
  const [query, setQuery] = useState("");
  const [expandedGroups, setExpandedGroups] = useState<Record<string, boolean>>({});
  const todoSections = useMemo(() => supplierTodoSections(orders), [orders]);
  const activeGroups = useMemo(() => groupSupplierOrdersByMold(orders, query), [orders, query]);
  const acceptedOrders = useMemo(
    () => orders.filter((item) => item.status === "accepted"),
    [orders],
  );

  function toggleGroup(moldNo: string) {
    setExpandedGroups((current) => ({
      ...current,
      [moldNo]: !(current[moldNo] ?? false),
    }));
  }

  return (
    <section className="supplier-order-home">
      <div className="supplier-order-home-header">
        <div className="supplier-order-home-heading">
          <strong>我的供应商订单</strong>
          <span>待办只保留需要处理的事项；进行中订单按模号分组查看。</span>
        </div>
        <div className="supplier-order-home-actions">
          <button
            className="workflow-secondary-button"
            disabled={ordersLoading || busy || !hasActionCredential}
            type="button"
            onClick={onRefresh}
          >
            {ordersLoading ? <Loader2 className="spin" size={16} /> : <RefreshCw size={16} />}
            <span>刷新</span>
          </button>
          <button
            className="workflow-secondary-button"
            disabled={ordersLoading || busy || !hasActionCredential}
            type="button"
            onClick={onOpenNewSessionPicker}
          >
            <MessageSquarePlus size={16} />
            <span>新建会话</span>
          </button>
          <button
            className="workflow-primary-button supplier-resident-entry-button"
            disabled={busy || !hasActionCredential}
            type="button"
            onClick={() => onOpenResidentSession()}
          >
            {busy ? <Loader2 className="spin" size={16} /> : null}
            <span>{busy ? "打开中" : "打开待办事项"}</span>
          </button>
        </div>
      </div>

      <div className="supplier-order-home-tabs" role="tablist" aria-label="供应商订单视图">
        <button
          aria-selected={view === "todo"}
          data-active={view === "todo"}
          role="tab"
          type="button"
          onClick={() => setView("todo")}
        >
          待办
          <span>{todoSections.reduce((sum, section) => sum + section.orders.length, 0)}</span>
        </button>
        <button
          aria-selected={view === "active"}
          data-active={view === "active"}
          role="tab"
          type="button"
          onClick={() => setView("active")}
        >
          进行中订单
          <span>{activeGroups.reduce((sum, group) => sum + group.orders.length, 0)}</span>
        </button>
      </div>

      {view === "todo" ? (
        <SupplierTodoOrders
          busy={busy}
          hasActionCredential={hasActionCredential}
          ordersLoading={ordersLoading}
          sections={todoSections}
          onOpenResidentSession={onOpenResidentSession}
          onStartExceptionSession={onStartExceptionSession}
        />
      ) : (
        <SupplierActiveOrders
          busy={busy}
          expandedGroups={expandedGroups}
          groups={activeGroups}
          hasActionCredential={hasActionCredential}
          ordersLoading={ordersLoading}
          query={query}
          onOpenResidentSession={onOpenResidentSession}
          onQueryChange={setQuery}
          onStartExceptionSession={onStartExceptionSession}
          onToggleGroup={toggleGroup}
        />
      )}

      {orderPickerOpen ? (
        <SupplierOrderPicker
          busy={busy}
          hasActionCredential={hasActionCredential}
          orders={acceptedOrders}
          onClose={onCloseOrderPicker}
          onStartExceptionSession={onStartExceptionSession}
        />
      ) : null}
    </section>
  );
}

function SupplierTodoOrders({
  busy,
  hasActionCredential,
  ordersLoading,
  sections,
  onOpenResidentSession,
  onStartExceptionSession,
}: {
  busy: boolean;
  hasActionCredential: boolean;
  ordersLoading: boolean;
  sections: ReturnType<typeof supplierTodoSections>;
  onOpenResidentSession: (order?: ProcurementOrderAssignment) => void;
  onStartExceptionSession: (order: ProcurementOrderAssignment) => void;
}) {
  if (sections.length === 0) {
    return (
      <div className="supplier-order-home-empty">
        {ordersLoading ? "正在读取订单..." : "当前没有需要立即处理的供应商待办。"}
      </div>
    );
  }
  return (
    <div className="supplier-order-home-list">
      {sections.map((section) => (
        <section className="supplier-order-home-section" key={section.key}>
          <div className="supplier-order-home-section-title">
            <strong>{section.title}</strong>
            <span>
              {section.orders.length} 项 · {section.hint}
            </span>
          </div>
          <div className="supplier-order-home-section-list">
            {section.orders.map((order) => (
              <SupplierOrderHomeItem
                busy={busy}
                hasActionCredential={hasActionCredential}
                key={order.id}
                order={order}
                ordersLoading={ordersLoading}
                onOpenResidentSession={onOpenResidentSession}
                onStartExceptionSession={onStartExceptionSession}
              />
            ))}
          </div>
        </section>
      ))}
    </div>
  );
}

function SupplierActiveOrders({
  busy,
  expandedGroups,
  groups,
  hasActionCredential,
  ordersLoading,
  query,
  onOpenResidentSession,
  onQueryChange,
  onStartExceptionSession,
  onToggleGroup,
}: {
  busy: boolean;
  expandedGroups: Record<string, boolean>;
  groups: ReturnType<typeof groupSupplierOrdersByMold>;
  hasActionCredential: boolean;
  ordersLoading: boolean;
  query: string;
  onOpenResidentSession: (order?: ProcurementOrderAssignment) => void;
  onQueryChange: (value: string) => void;
  onStartExceptionSession: (order: ProcurementOrderAssignment) => void;
  onToggleGroup: (moldNo: string) => void;
}) {
  return (
    <div className="supplier-active-orders">
      <label className="supplier-active-search">
        <Search size={16} />
        <input
          placeholder="按模号、订单号或供应商查询"
          value={query}
          onChange={(event) => onQueryChange(event.target.value)}
        />
      </label>
      {groups.length === 0 ? (
        <div className="supplier-order-home-empty">
          {ordersLoading ? "正在读取订单..." : "当前没有匹配的进行中订单。"}
        </div>
      ) : (
        <div className="supplier-active-group-list">
          {groups.map((group) => {
            const expanded = expandedGroups[group.moldNo] ?? false;
            return (
              <section className="supplier-active-group" key={group.moldNo}>
                <button
                  className="supplier-active-group-header"
                  type="button"
                  onClick={() => onToggleGroup(group.moldNo)}
                >
                  <ChevronDown size={17} data-open={expanded ? "true" : "false"} />
                  <strong>{group.moldNo}</strong>
                  <span>{group.orders.length} 单</span>
                  <span>{group.pendingShipmentCount} 单待发货</span>
                  {group.exceptionCount > 0 ? <span>{group.exceptionCount} 单异常</span> : null}
                </button>
                {expanded ? (
                  <div className="supplier-order-home-section-list">
                    {group.orders.map((order) => (
                      <SupplierOrderHomeItem
                        busy={busy}
                        hasActionCredential={hasActionCredential}
                        key={order.id}
                        order={order}
                        ordersLoading={ordersLoading}
                        onOpenResidentSession={onOpenResidentSession}
                        onStartExceptionSession={onStartExceptionSession}
                      />
                    ))}
                  </div>
                ) : null}
              </section>
            );
          })}
        </div>
      )}
    </div>
  );
}

function SupplierOrderHomeItem({
  busy,
  hasActionCredential,
  order,
  ordersLoading,
  onOpenResidentSession,
  onStartExceptionSession,
}: {
  busy: boolean;
  hasActionCredential: boolean;
  order: ProcurementOrderAssignment;
  ordersLoading: boolean;
  onOpenResidentSession: (order?: ProcurementOrderAssignment) => void;
  onStartExceptionSession: (order: ProcurementOrderAssignment) => void;
}) {
  const timeLabel = supplierOrderTimeLabel(order);
  return (
    <article className="supplier-order-home-item">
      <div className="supplier-order-home-icon">
        <ClipboardList size={18} />
      </div>
      <div className="supplier-order-home-main">
        <div className="supplier-order-home-title">
          <strong>{supplierOrderNo(order)}</strong>
          <span>{supplierOrderStatusLabel(order.status)}</span>
        </div>
        <div className="supplier-order-home-meta">
          {timeLabel ? <span>{timeLabel}</span> : null}
          <span>{supplierOrderType(order)}</span>
          <span>{supplierOrderDetailCount(order)} 条明细</span>
          <span>{order.supplierName}</span>
        </div>
      </div>
      {canSupplierReplyOrder(order) ? (
        <button
          className="workflow-primary-button"
          disabled={busy || ordersLoading || !hasActionCredential}
          type="button"
          onClick={() => onOpenResidentSession(order)}
        >
          <ClipboardList size={16} />
          <span>{supplierOrderRequiresPrice(order) ? "提交报价" : "确认接单"}</span>
        </button>
      ) : canSupplierShipOrder(order) ? (
        <div className="supplier-order-home-item-actions">
          <button
            className="workflow-primary-button"
            disabled={busy || ordersLoading || !hasActionCredential}
            type="button"
            onClick={() => onOpenResidentSession(order)}
          >
            <Truck size={16} />
            <span>发货登记</span>
          </button>
          <button
            className="workflow-secondary-button danger"
            disabled={busy || !hasActionCredential}
            type="button"
            onClick={() => onStartExceptionSession(order)}
          >
            <AlertTriangle size={16} />
            <span>异常咨询</span>
          </button>
        </div>
      ) : (
        <button className="workflow-secondary-button" disabled type="button">
          <span>{supplierOrderStatusLabel(order.status)}</span>
        </button>
      )}
    </article>
  );
}

function SupplierOrderPicker({
  busy,
  hasActionCredential,
  orders,
  onClose,
  onStartExceptionSession,
}: {
  busy: boolean;
  hasActionCredential: boolean;
  orders: ProcurementOrderAssignment[];
  onClose: () => void;
  onStartExceptionSession: (order: ProcurementOrderAssignment) => void;
}) {
  return (
    <div className="supplier-session-picker-backdrop" role="presentation" onClick={onClose}>
      <div
        aria-labelledby="supplier-session-picker-title"
        aria-modal="true"
        className="supplier-session-picker"
        role="dialog"
        onClick={(event) => event.stopPropagation()}
      >
        <div className="supplier-session-picker-header">
          <div>
            <strong id="supplier-session-picker-title">选择订单</strong>
            <span>新会话会绑定到所选订单，用于异常或专项咨询。</span>
          </div>
          <button
            aria-label="关闭"
            className="chat-icon-button"
            disabled={busy}
            type="button"
            onClick={onClose}
          >
            <X size={18} />
          </button>
        </div>
        <div className="supplier-session-picker-list">
          {orders.map((order) => (
            <button
              className="supplier-session-picker-option"
              disabled={busy || !hasActionCredential}
              key={order.id}
              type="button"
              onClick={() => onStartExceptionSession(order)}
            >
              <div className="supplier-order-home-icon">
                <ClipboardList size={18} />
              </div>
              <div className="supplier-order-home-main">
                <div className="supplier-order-home-title">
                  <strong>{supplierOrderNo(order)}</strong>
                  <span>{supplierOrderStatusLabel(order.status)}</span>
                </div>
                <div className="supplier-order-home-meta">
                  <span>{supplierOrderType(order)}</span>
                  <span>{supplierOrderDetailCount(order)} 条明细</span>
                  <span>{order.supplierName}</span>
                </div>
              </div>
              <span className="supplier-session-picker-action">{busy ? "创建中" : "选择"}</span>
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
