import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const source = readFileSync(resolve("src/views/purchase/splitWorkbench/index.vue"), "utf8");

if (!/drawerData\.value\?\.groups/.test(source) || !/receiveSiteName\s*=\s*matched\?\.siteName/.test(source)) {
  throw new Error("Split workbench receive-site selection is not written back to the source groups.");
}

console.log("Split workbench receive-site binding check passed.");
