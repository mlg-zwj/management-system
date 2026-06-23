"use client";

import { useEffect, useMemo, useState } from "react";
import { Eye, Loader2, X } from "lucide-react";
import { agentProxyPath, authHeaders } from "@/lib/apiTransport";
import { compactDisplayText, firstCompactText } from "./utils";

type DrawingSource = Record<string, unknown> | null | undefined;

type DrawingPreviewInfo = {
  fileName?: string;
  materialName?: string;
  previewUrl?: string;
  source?: string;
  status?: string;
  statusLabel: string;
};

const DRAWING_STATUS_KEYS = ["drawingStatus", "drawing_status"];
const DRAWING_STATUS_LABEL_KEYS = ["drawingStatusLabel", "drawing_status_label", "drawingFlag", "drawing_flag"];
const DRAWING_SOURCE_KEYS = ["drawingSource", "drawing_source", "drawingCategory", "drawing_category"];
const DRAWING_PREVIEW_URL_KEYS = ["drawingPreviewUrl", "drawing_preview_url"];
const DRAWING_FILE_NAME_KEYS = ["drawingFileName", "drawing_file_name", "drawingName", "drawing_name"];
const MATERIAL_NAME_KEYS = ["materialName", "material_name", "partName", "part_name", "itemName", "item_name", "name"];

export function purchaseDrawingPreviewInfo(source: DrawingSource): DrawingPreviewInfo | null {
  if (!source) {
    return null;
  }
  const records = [source];
  const status = firstCompactText(records, DRAWING_STATUS_KEYS) ?? undefined;
  const statusLabel = firstCompactText(records, DRAWING_STATUS_LABEL_KEYS);
  const previewUrl = firstCompactText(records, DRAWING_PREVIEW_URL_KEYS) ?? undefined;
  const drawingSource = firstCompactText(records, DRAWING_SOURCE_KEYS) ?? undefined;
  const fileName = firstCompactText(records, DRAWING_FILE_NAME_KEYS) ?? undefined;
  if (!status && !statusLabel && !previewUrl && !drawingSource && !fileName) {
    return null;
  }
  return {
    fileName,
    materialName: firstCompactText(records, MATERIAL_NAME_KEYS) ?? undefined,
    previewUrl,
    source: drawingSource,
    status,
    statusLabel: statusLabel ?? (status === "no_drawing" ? "无图" : previewUrl ? "有图" : "未标记"),
  };
}

export function PurchaseDrawingPreviewButton({
  source,
  emptyLabel = "未同步",
}: {
  source: DrawingSource;
  emptyLabel?: string;
}) {
  const [open, setOpen] = useState(false);
  const info = useMemo(() => purchaseDrawingPreviewInfo(source), [source]);
  if (!info) {
    return <span className="purchase-drawing-preview-muted">{emptyLabel}</span>;
  }
  const resolvedPreviewUrl = info.previewUrl ? resolveDrawingPreviewUrl(info.previewUrl) : "";
  return (
    <span className="purchase-drawing-preview-trigger">
      <span className="purchase-drawing-preview-status" data-status={info.status || "unknown"}>
        {info.statusLabel}
      </span>
      {info.source ? <span className="purchase-drawing-preview-source">{info.source}</span> : null}
      {resolvedPreviewUrl ? (
        <button className="purchase-drawing-preview-button" type="button" onClick={() => setOpen(true)}>
          <Eye size={13} />
          <span>预览</span>
        </button>
      ) : null}
      {open ? (
        <DrawingPreviewDialog
          info={info}
          previewUrl={resolvedPreviewUrl}
          onClose={() => setOpen(false)}
        />
      ) : null}
    </span>
  );
}

function DrawingPreviewDialog({
  info,
  previewUrl,
  onClose,
}: {
  info: DrawingPreviewInfo;
  previewUrl: string;
  onClose: () => void;
}) {
  const [objectUrl, setObjectUrl] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const shouldFetchPreview = shouldFetchDrawingPreview(previewUrl);
  const frameUrl = shouldFetchPreview ? objectUrl : previewUrl;

  useEffect(() => {
    let active = true;
    let nextObjectUrl = "";
    setObjectUrl("");
    setError("");
    if (!previewUrl || !shouldFetchPreview) {
      setLoading(false);
      return () => undefined;
    }
    setLoading(true);
    fetch(previewUrl, { headers: authHeaders() })
      .then(async (response) => {
        if (!response.ok) {
          throw new Error(`图纸预览加载失败：HTTP ${response.status}`);
        }
        return response.blob();
      })
      .then((blob) => {
        if (!active) {
          return;
        }
        nextObjectUrl = URL.createObjectURL(blob);
        setObjectUrl(nextObjectUrl);
      })
      .catch((previewError) => {
        if (!active) {
          return;
        }
        setError(previewError instanceof Error ? previewError.message : "图纸预览加载失败");
      })
      .finally(() => {
        if (active) {
          setLoading(false);
        }
      });
    return () => {
      active = false;
      if (nextObjectUrl) {
        URL.revokeObjectURL(nextObjectUrl);
      }
    };
  }, [previewUrl, shouldFetchPreview]);

  return (
    <div className="purchase-drawing-preview-backdrop" role="presentation" onClick={onClose}>
      <div
        aria-labelledby="purchase-drawing-preview-title"
        aria-modal="true"
        className="purchase-drawing-preview-dialog"
        role="dialog"
        onClick={(event) => event.stopPropagation()}
      >
        <div className="purchase-drawing-preview-dialog-header">
          <div>
            <span>图纸预览</span>
            <h2 id="purchase-drawing-preview-title">{info.materialName || info.fileName || "采购图纸"}</h2>
          </div>
          <button aria-label="关闭" className="chat-icon-button" type="button" onClick={onClose}>
            <X size={18} />
          </button>
        </div>
        <div className="purchase-drawing-preview-dialog-meta">
          <span className="purchase-drawing-preview-status" data-status={info.status || "unknown"}>
            {info.statusLabel}
          </span>
          {info.source ? <span>{info.source}</span> : null}
          {info.fileName ? <span>{info.fileName}</span> : null}
        </div>
        {loading ? (
          <div className="purchase-drawing-preview-empty">
            <Loader2 className="spin" size={18} />
            <span>正在加载图纸预览...</span>
          </div>
        ) : error ? (
          <div className="purchase-drawing-preview-empty">{error}</div>
        ) : frameUrl ? (
          <iframe className="purchase-drawing-preview-frame" src={frameUrl} title="采购图纸预览" />
        ) : (
          <div className="purchase-drawing-preview-empty">当前明细没有可预览的图纸地址。</div>
        )}
      </div>
    </div>
  );
}

function resolveDrawingPreviewUrl(url: string) {
  const value = compactDisplayText(url);
  if (!value) {
    return "";
  }
  if (/^(https?:|blob:|data:)/i.test(value) || value.startsWith("/api/procurement-agent/")) {
    return value;
  }
  if (value.startsWith("/design/upload/") || value.startsWith("/entrust/drawing/")) {
    return agentProxyPath(value);
  }
  return value;
}

function shouldFetchDrawingPreview(url: string) {
  return url.startsWith("/api/procurement-agent/");
}
