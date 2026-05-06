import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const source = readFileSync(
  resolve("src/views/design/upload/index.vue"),
  "utf8",
);

assert.match(source, /<upload-drop-zone/i, "page should render UploadDropZone");
assert.match(source, /<upload-result-card/i, "page should render UploadResultCard");
