"use client";

import { useEffect, useState } from "react";
import { ChevronDown, ChevronRight, ClipboardList, Loader2, Send } from "lucide-react";
import type { BuyerProcurementTask, ProcurementSupplier } from "@/lib/api";
import type { BuyerTaskReceiveSiteOption } from "./types";
import {
  buyerTaskSplitDetailRow,
  buyerTaskSplitGroupView,
  initialBuyerTaskExpandedGroupKeys,
  nextBuyerTaskExpandedGroupKeys,
  rawSplitGroupKeys,
} from "./splitTaskDisplayModel";
import { PurchaseDrawingPreviewButton } from "./PurchaseDrawingPreview";
import { useBuyerSplitTaskPublishModel } from "./useBuyerSplitTaskPublishModel";
import { buyerTaskDisplayLabel } from "./purchaseWorkbenchSourceModel";

export function BuyerProcurementTaskPanel({
  busy,
  fallbackSuppliers,
  receiveSites,
  task,
  onPublish,
}: {
  busy: boolean;
  fallbackSuppliers?: ProcurementSupplier[];
  receiveSites?: BuyerTaskReceiveSiteOption[];
  task: BuyerProcurementTask;
  onPublish: (task: BuyerProcurementTask, groups: Record<string, unknown>[]) => void;
}) {
  const {
    canPublish,
    groupReceiveSites,
    isPublished,
    publishGroups,
    rawDetails: details,
    rawGroups: groups,
    receiveSiteOptions,
    setGroupReceiveSites,
  } = useBuyerSplitTaskPublishModel({
    fallbackSuppliers: fallbackSuppliers ?? [],
    receiveSites,
    task,
  });
  const groupKeys = rawSplitGroupKeys(groups);
  const [expandedGroupKeys, setExpandedGroupKeys] = useState<Record<string, boolean>>(
    () => initialBuyerTaskExpandedGroupKeys(groups),
  );
  const supplierCount = publishGroups.reduce(
    (sum, group) => sum + (Array.isArray(group.suppliers) ? group.suppliers.length : 0),
    0,
  );

  function toggleGroupExpanded(groupKey: string) {
    setExpandedGroupKeys((current) => ({ ...current, [groupKey]: !(current[groupKey] ?? false) }));
  }

  function selectGroupReceiveSite(groupKey: string, site: string) {
    setGroupReceiveSites((current) => ({ ...current, [groupKey]: site }));
  }

  useEffect(() => {
    setExpandedGroupKeys((current) => {
      return nextBuyerTaskExpandedGroupKeys(current, groups);
    });
  }, [groupKeys, task.id]);

  return (
    <section className="buyer-task-card">
      <div className="buyer-task-card-header">
        <div className="buyer-quote-icon">
          <ClipboardList size={17} />
        </div>
        <div>
          <strong>{buyerTaskDisplayLabel(task)}</strong>
          <span>{isPublished ? "询价已发布" : "待确认固定分组与收货地区"}</span>
        </div>
      </div>
      <div className="buyer-task-card-meta">
        <span>{details.length} 条明细</span>
        <span>
          候选供应商 {supplierCount} 家
        </span>
        <span>收货点 {receiveSiteOptions.length} 个</span>
        <span>询价 {task.quoteTtlHours ?? 24} 小时</span>
      </div>
      <div className="buyer-task-group-list">
        {groups.map((group, index) => {
          const { currentSite, details: groupDetails, detailCount, isExpanded, key, name } = buyerTaskSplitGroupView({
            allDetails: details,
            expandedGroupKeys,
            group,
            groupReceiveSites,
            index,
            receiveSiteOptions,
          });
          return (
            <section className="buyer-task-group-row" data-expanded={isExpanded} key={`${key}:${index}`}>
              <div className="buyer-task-group-main">
                <button
                  aria-expanded={isExpanded}
                  className="buyer-task-group-toggle"
                  type="button"
                  onClick={() => toggleGroupExpanded(key)}
                >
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
                        <span>{row.remark}</span>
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
      <div className="buyer-task-card-actions">
        <button
          className="workflow-primary-button"
          disabled={busy || !canPublish}
          type="button"
          onClick={() => onPublish(task, publishGroups)}
        >
          {busy ? <Loader2 className="spin" size={16} /> : <Send size={16} />}
          <span>{isPublished ? "已发布" : "确认拆单并发布询价"}</span>
        </button>
      </div>
    </section>
  );
}
