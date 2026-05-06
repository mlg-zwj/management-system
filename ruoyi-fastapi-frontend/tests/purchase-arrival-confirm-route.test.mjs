import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

test("arrival confirm inbound action routes to warehouse inbound page", () => {
  const source = readFileSync(
    resolve("src/views/purchase/arrivalConfirm/index.vue"),
    "utf8",
  );

  assert.match(
    source,
    /path:\s*"\/warehouse\/inbound"/,
    "openInbound should navigate to /warehouse/inbound",
  );
});
