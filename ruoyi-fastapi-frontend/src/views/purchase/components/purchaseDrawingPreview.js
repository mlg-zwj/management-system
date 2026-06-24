function normalizeBaseApi(baseApi = "") {
  return String(baseApi || "").trim().replace(/\/+$/, "");
}

function currentOrigin() {
  if (typeof window === "undefined" || !window.location?.origin) {
    return "";
  }
  return window.location.origin;
}

function relativePathFromUrl(value, origin = currentOrigin()) {
  const raw = String(value || "").trim();
  if (!raw) return "";
  if (!/^https?:\/\//i.test(raw)) return raw;
  try {
    const parsed = new URL(raw);
    if (origin && parsed.origin === origin) {
      return `${parsed.pathname}${parsed.search}${parsed.hash}`;
    }
  } catch (_) {
    return raw;
  }
  return raw;
}

export function normalizeDrawingPreviewUrl(rawUrl, baseApi = "", origin = currentOrigin()) {
  const raw = String(rawUrl || "").trim();
  if (!raw) return "";
  if (/^(blob|data):/i.test(raw)) return raw;

  const normalizedBase = normalizeBaseApi(baseApi);
  const pathOrUrl = relativePathFromUrl(raw, origin);
  if (/^https?:\/\//i.test(pathOrUrl)) return pathOrUrl;
  if (!normalizedBase) return pathOrUrl.startsWith("/") ? pathOrUrl : `/${pathOrUrl}`;

  const baseWithoutSlash = normalizedBase.replace(/^\//, "");
  if (
    pathOrUrl === normalizedBase ||
    pathOrUrl.startsWith(`${normalizedBase}/`) ||
    pathOrUrl.startsWith(`${normalizedBase}?`) ||
    (!pathOrUrl.startsWith("/") &&
      (pathOrUrl === baseWithoutSlash || pathOrUrl.startsWith(`${baseWithoutSlash}/`)))
  ) {
    return pathOrUrl.startsWith("/") ? pathOrUrl : `/${pathOrUrl}`;
  }
  return `${normalizedBase}${pathOrUrl.startsWith("/") ? pathOrUrl : `/${pathOrUrl}`}`;
}

function pathFromAnyUrl(rawUrl) {
  const raw = String(rawUrl || "").trim();
  if (!raw) return "";
  try {
    return new URL(raw, "http://local").pathname;
  } catch (_) {
    return raw.split(/[?#]/)[0];
  }
}

export function extractEntrustDrawingId(rawUrl) {
  const path = pathFromAnyUrl(rawUrl);
  const match = path.match(/\/entrust\/drawing\/preview-file\/(\d+)(?:\/|$)/);
  return match ? Number(match[1]) : null;
}

export function isImageDrawingFile(value = "") {
  return /\.(png|jpe?g|gif|webp|bmp)$/i.test(String(value || "").split(/[?#]/)[0]);
}

export function isPdfDrawingFile(value = "") {
  return /\.pdf$/i.test(String(value || "").split(/[?#]/)[0]);
}

export function isDxfDrawingFile(value = "") {
  return /\.(dxf|dwg)$/i.test(String(value || "").split(/[?#]/)[0]);
}

export function isImageContentType(contentType = "") {
  return String(contentType || "").toLowerCase().startsWith("image/");
}

export function isPdfContentType(contentType = "") {
  return String(contentType || "").toLowerCase().includes("application/pdf");
}

export function isDxfContentType(contentType = "") {
  const normalized = String(contentType || "").toLowerCase();
  return (
    normalized.includes("application/dxf") ||
    normalized.includes("application/x-dxf") ||
    normalized.includes("image/vnd.dxf")
  );
}
