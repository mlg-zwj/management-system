import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const testDir = dirname(fileURLToPath(import.meta.url));

test("work order generate dialog keeps title and table headers visible while scrolling", () => {
  const source = readFileSync(
    resolve(testDir, "../src/views/production/workOrder/index.vue"),
    "utf8",
  );

  assert.match(source, /class="generate-work-order-dialog"/, "generate dialog should keep a dedicated class");
  assert.match(
    source,
    /generate-work-order-dialog[\s\S]*\.el-dialog__header[\s\S]*position:\s*sticky;[\s\S]*top:\s*0;/,
    "generate dialog title should stick to the top while the dialog scrolls",
  );
  assert.match(
    source,
    /:height="candidateDialogTableHeight"/,
    "generate candidate table should use Element Plus fixed-header scrolling",
  );
  assert.match(
    source,
    /const candidateDialogTableHeight = computed\(\(\) => \{/,
    "generate candidate table height should be computed for the dialog viewport",
  );
  assert.match(
    source,
    /\.generate-dialog-body \{[\s\S]*display:\s*flex;[\s\S]*overflow:\s*hidden;/,
    "generate dialog body should let the table body own vertical scrolling",
  );
  assert.match(
    source,
    /generate-work-order-dialog[\s\S]*overflow:\s*hidden;/,
    "generate dialog wrapper should not add a second vertical scrollbar",
  );
  assert.match(
    source,
    /--candidate-sticky-project-top:\s*0px;/,
    "project sticky offset should stay aligned with the top of the table body",
  );
  assert.match(
    source,
    /--candidate-sticky-mold-top:\s*44px;/,
    "mold sticky offset should leave room for the two-line project group row",
  );
  assert.match(
    source,
    /candidate-tree-row\.is-project\)[\s\S]*position:\s*sticky;[\s\S]*top:\s*var\(--candidate-sticky-project-top\);/,
    "project group rows should stick while part rows scroll",
  );
  assert.match(
    source,
    /candidate-tree-row\.is-mold\)[\s\S]*position:\s*sticky;[\s\S]*top:\s*var\(--candidate-sticky-mold-top\);/,
    "mold group rows should stick under the project group row while part rows scroll",
  );
  assert.match(
    source,
    /candidate-tree-row\.is-project \.el-table__cell[\s\S]*background:\s*#fff;/,
    "sticky group cells should keep the original white row background",
  );
  assert.doesNotMatch(source, /linear-gradient\(to bottom/, "sticky group rows should not draw duplicate divider lines");
  assert.match(
    source,
    /ref="generateCandidateTableRef"/,
    "generate candidate table should be addressable for layout refresh after expanding rows",
  );
  assert.match(
    source,
    /function relayoutGenerateCandidateTable\(\)[\s\S]*doLayout/,
    "expanding or collapsing tree rows should refresh Element Plus table layout",
  );
  assert.doesNotMatch(
    source,
    /background:\s*#f8fbff;/,
    "sticky group rows should not introduce a new blue-tinted style",
  );
  assert.match(
    source,
    /generate-candidate-table \.el-scrollbar__bar\.is-vertical[\s\S]*top:\s*0;[\s\S]*bottom:\s*0;[\s\S]*z-index:\s*20;/,
    "table scrollbar should stay fully visible above sticky group rows",
  );
});
