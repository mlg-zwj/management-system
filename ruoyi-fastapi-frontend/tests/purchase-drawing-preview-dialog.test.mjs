import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import {
  extractEntrustDrawingId,
  isDxfDrawingFile,
  isImageDrawingFile,
  isPdfDrawingFile,
  normalizeDrawingPreviewUrl,
} from "../src/views/purchase/components/purchaseDrawingPreview.js";

const __dirname = dirname(fileURLToPath(import.meta.url));
const dialogSource = readFileSync(
  resolve(__dirname, "../src/views/purchase/components/PurchaseDrawingPreviewDialog.vue"),
  "utf8",
);

assert.equal(
  normalizeDrawingPreviewUrl("/design/upload/standard-drawing-preview?fileName=A01.png", "/dev-api"),
  "/dev-api/design/upload/standard-drawing-preview?fileName=A01.png",
  "relative design preview URLs should use the current API base",
);
assert.equal(
  normalizeDrawingPreviewUrl("/dev-api/design/upload/standard-drawing-preview?fileName=A01.png", "/dev-api"),
  "/dev-api/design/upload/standard-drawing-preview?fileName=A01.png",
  "preview URLs already using the API base should not be prefixed twice",
);
assert.equal(
  normalizeDrawingPreviewUrl("http://localhost:18080/design/upload/misumi-drawing-preview?fileName=A.pdf", "/dev-api", "http://localhost:18080"),
  "/dev-api/design/upload/misumi-drawing-preview?fileName=A.pdf",
  "same-origin absolute frontend URLs should be converted through the API base",
);
assert.equal(
  normalizeDrawingPreviewUrl("http://127.0.0.1:9099/design/upload/misumi-drawing-preview?fileName=A.pdf", "/dev-api", "http://localhost:18080"),
  "http://127.0.0.1:9099/design/upload/misumi-drawing-preview?fileName=A.pdf",
  "absolute backend URLs should be preserved",
);
assert.equal(extractEntrustDrawingId("/entrust/drawing/preview-file/88"), 88, "entrust preview URLs should expose drawing id");
assert.equal(extractEntrustDrawingId("/dev-api/entrust/drawing/preview-file/88?x=1"), 88, "API-prefixed entrust preview URLs should expose drawing id");
assert.equal(extractEntrustDrawingId("/design/upload/standard-drawing-preview?fileName=A01.png"), null, "design preview URLs should not be treated as entrust drawings");
assert.equal(isImageDrawingFile("A01.png"), true, "PNG drawings should be treated as image previews");
assert.equal(isPdfDrawingFile("卸料板导柱导套一概要.pdf"), true, "PDF drawings should be treated as frame previews");
assert.equal(isDxfDrawingFile("part.dwg"), true, "DWG drawings should use the DXF preview flow");

assert.match(dialogSource, /fetch\(fetchUrl/, "purchase drawing dialog should fetch the preview file instead of embedding the raw backend URL");
assert.match(dialogSource, /headers: token \? \{ Authorization: `Bearer \$\{token\}` \} : \{\}/, "purchase drawing dialog should allow public previews without requiring a token");
assert.match(dialogSource, /URL\.createObjectURL\(blob\)/, "purchase drawing dialog should render fetched files through a blob URL");
assert.match(dialogSource, /URL\.revokeObjectURL/, "purchase drawing dialog should release blob URLs on close");
assert.match(dialogSource, /text\/html/, "purchase drawing dialog should reject HTML error pages instead of embedding them");
assert.match(dialogSource, /DxfPreview/, "purchase drawing dialog should support entrust DXF previews");
assert.doesNotMatch(dialogSource, /:src="previewUrl"/, "purchase drawing dialog should not iframe the raw preview URL");
