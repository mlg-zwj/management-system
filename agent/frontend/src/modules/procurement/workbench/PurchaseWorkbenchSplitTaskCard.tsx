"use client";

import { ChevronDown, ChevronRight, Loader2, Send } from "lucide-react";
import type { BuyerProcurementTask } from "@/lib/api";
import type { BuyerTaskReceiveSiteOption, PurchaseWorkbenchGroup } from "./types";
import {
  buyerTaskSplitDetailRow,
  buyerTaskSplitGroupView,
  rawSplitGroupKeys,
  splitPublishSupplierCount,
} from "./splitTaskDisplayModel";
import { PurchaseDrawingPreviewButton } from "./PurchaseDrawingPreview";
import { useBuyerSplitTaskPublishModel } from "./useBuyerSplitTaskPublishModel";
import { useSplitTaskGroupExpansion } from "./useSplitTaskGroupExpansion";

export function PurchaseWorkbenchSplitTaskCard({
  busy,
  group,
  relatedGroups,
  receiveSites,
  onPublish,
}: {
  busy: boolean;
  group: PurchaseWorkbenchGroup;
  relatedGroups: PurchaseWorkbenchGroup[];
  receiveSites: BuyerTaskReceiveSiteOption[];
  onPublish: (task: BuyerProcurementTask, groups: Record<string, unknown>[]) => void;
}) {
  const task = group.buyerTask;
  const {
    canPublish,
    groupReceiveSites,
    isPublished,
    publishGroups,
    rawDetails,
    rawGroups,
    receiveSiteOptions,
    setGroupReceiveSites,
  } = useBuyerSplitTaskPublishModel({ receiveSites, task });
  const displayDetailCount = rawDetails.length;
  const { expandedGroupKeys, toggleGroupExpanded } = useSplitTaskGroupExpansion(
    rawGroups,
    group.buyerTaskGroupKey ?? "",
    task?.id,
  );

  function selectGroupReceiveSite(groupKey: string, site: string) {
    setGroupReceiveSites((current) => ({ ...current, [groupKey]: site }));
  }

  if (!task) {
    return (
      <section className="purchase-workbench-task-card" data-kind="split">
        <div className="purchase-workbench-task-card-main">
          <div className="purchase-workbench-task-card-title">
            <strong>拆单处理</strong>
            <span className="purchase-workbench-status" data-tone={group.statusTone}>
              {group.statusLabel}
            </span>
          </div>
          <p>订单中心未同步到可直接提交的采购任务，请刷新订单中心后再处理拆单。</p>
        </div>
        <button disabled type="button">
          <Send size={14} />
          <span>等待任务同步</span>
        </button>
      </section>
    );
  }

  return (
    <section className="purchase-workbench-split-card">
      <div className="purchase-workbench-task-card-main">
        <div className="purchase-workbench-task-card-title">
          <strong>拆单处理</strong>
          <span className="purchase-workbench-status" data-tone={group.statusTone}>
            {group.statusLabel}
          </span>
        </div>
        <p>选择每个固定分组的收货地区后提交，系统会自动进入询价或已有价直采派单。</p>
        <dl>
          <div>
            <dt>明细</dt>
            <dd>{displayDetailCount} 条</dd>
          </div>
          <div>
            <dt>固定分组</dt>
            <dd>{rawGroups.length} 个</dd>
          </div>
          <div>
            <dt>询价时效</dt>
            <dd>{task.quoteTtlHours ?? 24} 小时</dd>
          </div>
          <div>
            <dt>后续流向</dt>
            <dd>{group.routeStatusLabel ?? "系统判定"}</dd>
          </div>
        </dl>
      </div>
      <div className="purchase-workbench-split-groups">
        {rawGroups.map((item, index) => {
          const { currentSite, details: groupDetails, detailCount, key, name } = buyerTaskSplitGroupView({
            allDetails: rawDetails,
            expandedGroupKeys,
            group: item,
            groupReceiveSites,
            index,
            receiveSiteOptions,
          });
          const supplierCount = splitPublishSupplierCount(key, publishGroups);
          const isExpanded = expandedGroupKeys[key] ?? false;
          return (
            <section className="purchase-workbench-split-group" data-expanded={isExpanded} key={`${key}:${index}`}>
              <div className="buyer-task-group-main">
                <button
                  aria-expanded={isExpanded}
                  className="buyer-task-group-toggle"
                  type="button"
                  onClick={() => toggleGroupExpanded(key)}
                >
                  <strong>{name}</strong>
                  <span>{detailCount} 条明细</span>
                  <span>{supplierCount > 0 ? `${supplierCount} 家候选供应商` : "暂无候选供应商"}</span>
                  {isExpanded ? <ChevronDown size={16} /> : <ChevronRight size={16} />}
                  <span className="buyer-task-group-summary">
                    <strong>{name}</strong>
                    <span>{detailCount} 条明细</span>
                  </span>
                </button>
                <div className="buyer-task-site-toggle" role="radiogroup" aria-label={`${name}收货地区`}>
                  {receiveSiteOptions.map((site) => (
                    <button
                      aria-checked={currentSite === site.value}
                      className="workflow-secondary-button compact"
                      data-active={currentSite === site.value}
                      disabled={isPublished}
                      key={site.value}
                      role="radio"
                      type="button"
                      onClick={() => selectGroupReceiveSite(key, site.value)}
                    >
                      <span>{site.label}</span>
                    </button>
                  ))}
                </div>
              </div>
              {isExpanded ? (
                <div className="workflow-detail-table buyer-task-group-detail-table">
                  <div className="workflow-detail-row" data-header="true">
                    <span>序号</span>
                    <span>名称</span>
                    <span>规格</span>
                    <span>数量</span>
                    <span>图纸</span>
                    <span>备注</span>
                  </div>
                  {groupDetails.map((detail, detailIndex) => {
                    const row = buyerTaskSplitDetailRow(detail, detailIndex);
                    return (
                      <div className="workflow-detail-row" key={`${key}:${row.keyPart}:${detailIndex}`}>
                        <span>{row.indexLabel}</span>
                        <strong>{row.name}</strong>
                        <span>{row.specification}</span>
                        <span>{row.quantity}</span>
                        <PurchaseDrawingPreviewButton source={detail} />
                        <span>{row.remark || row.keyPart}</span>
                      </div>
                    );
                  })}
                  {groupDetails.length === 0 ? <div className="workflow-detail-empty">当前分组暂无明细。</div> : null}
                </div>
              ) : null}
            </section>
          );
        })}
      </div>
      <div className="purchase-workbench-split-actions">
        <button
          className="workflow-primary-button"
          disabled={busy || !canPublish}
          type="button"
          onClick={() => onPublish(task, publishGroups)}
        >
          {busy ? <Loader2 className="spin" size={16} /> : <Send size={16} />}
          <span>{isPublished ? "已发布" : "确认拆单，自动询价/派单"}</span>
        </button>
      </div>
    </section>
  );
}
