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
const ERP_DRAWING_PREVIEW_PATH_PREFIXES = ["/design/upload/", "/entrust/drawing/", "/profile/"];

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
  const [previewMode, setPreviewMode] = useState<"image" | "frame">("frame");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const shouldFetchPreview = shouldFetchDrawingPreview(previewUrl);
  const frameUrl = shouldFetchPreview ? objectUrl : previewUrl;

  useEffect(() => {
    let active = true;
    let nextObjectUrl = "";
    setObjectUrl("");
    setPreviewMode("frame");
    setError("");
    if (!previewUrl || !shouldFetchPreview) {
      setPreviewMode(isImageDrawingPreview(info, previewUrl, "") ? "image" : "frame");
      setLoading(false);
      return () => undefined;
    }
    setLoading(true);
    fetch(previewUrl, { headers: authHeaders() })
      .then(async (response) => {
        const contentType = response.headers.get("content-type") || "";
        if (!response.ok) {
          throw new Error(await drawingPreviewResponseMessage(response));
        }
        const blob = await response.blob();
        await assertDrawingPreviewBlob(blob, contentType);
        return { blob, contentType: contentType || blob.type || "" };
      })
      .then(({ blob, contentType }) => {
        if (!active) {
          return;
        }
        nextObjectUrl = URL.createObjectURL(blob);
        setObjectUrl(nextObjectUrl);
        setPreviewMode(isImageDrawingPreview(info, previewUrl, contentType) ? "image" : "frame");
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
  }, [info, previewUrl, shouldFetchPreview]);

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
        ) : frameUrl && previewMode === "image" ? (
          <img className="purchase-drawing-preview-frame" src={frameUrl} alt="采购图纸预览" />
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
  if (/^(blob:|data:)/i.test(value) || value.startsWith("/api/procurement-agent/")) {
    return value;
  }
  try {
    const parsed = new URL(value, "http://agent.local");
    const path = `${parsed.pathname}${parsed.search}${parsed.hash}`;
    const erpPath = path.replace(/^\/(?:dev-api|prod-api)(?=\/)/, "");
    if (ERP_DRAWING_PREVIEW_PATH_PREFIXES.some((prefix) => erpPath.startsWith(prefix))) {
      return agentProxyPath(erpPath);
    }
  } catch {
    // fall through to the raw value below
  }
  return value;
}

function shouldFetchDrawingPreview(url: string) {
  return url.startsWith("/api/procurement-agent/");
}

function isImageDrawingPreview(info: DrawingPreviewInfo, previewUrl: string, contentType: string) {
  const normalizedType = contentType.toLowerCase();
  if (normalizedType.startsWith("image/")) {
    return true;
  }
  const sourceText = `${info.fileName ?? ""} ${previewUrl}`;
  return /\.(png|jpe?g|gif|webp|bmp)(?:$|[?#])/i.test(sourceText);
}

async function drawingPreviewResponseMessage(response: Response) {
  const fallback = `图纸预览加载失败：HTTP ${response.status}`;
  try {
    const text = await response.text();
    if (!text) {
      return fallback;
    }
    try {
      const payload = JSON.parse(text) as { detail?: unknown; message?: unknown; msg?: unknown };
      const detail = Array.isArray(payload.detail) ? payload.detail.join("; ") : payload.detail;
      return String(payload.msg ?? payload.message ?? detail ?? fallback);
    } catch {
      const normalizedText = text.trim().toLowerCase();
      return normalizedText.startsWith("<!doctype") || normalizedText.startsWith("<html") ? fallback : text;
    }
  } catch {
    return fallback;
  }
}

async function assertDrawingPreviewBlob(blob: Blob, contentType: string) {
  const normalizedType = String(contentType || blob.type || "").toLowerCase();
  const shouldInspectText =
    normalizedType.includes("application/json") ||
    normalizedType.startsWith("text/") ||
    (!normalizedType.startsWith("image/") &&
      !normalizedType.includes("pdf") &&
      blob.size > 0 &&
      blob.size < 16_384);
  if (shouldInspectText) {
    const text = await blob.text();
    const normalizedText = text.trim().toLowerCase();
    if (normalizedText.startsWith("<!doctype") || normalizedText.startsWith("<html")) {
      throw new Error("图纸预览加载失败：接口返回了页面内容，请检查预览地址或权限。");
    }
    try {
      const payload = JSON.parse(text) as {
        code?: unknown;
        detail?: unknown;
        message?: unknown;
        msg?: unknown;
        success?: unknown;
      };
      const detail = Array.isArray(payload.detail) ? payload.detail.join("; ") : payload.detail;
      if (payload.success === false || payload.code || payload.msg || payload.message || detail) {
        throw new Error(String(payload.msg ?? payload.message ?? detail ?? "图纸预览失败"));
      }
    } catch (error) {
      if (error instanceof SyntaxError) {
        return;
      }
      throw error;
    }
  }
  if (normalizedType.includes("text/html")) {
    throw new Error("图纸预览加载失败：接口返回了页面内容，请检查预览地址或权限。");
  }
}
