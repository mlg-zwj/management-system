import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const source = readFileSync(resolve("src/views/design/density/index.vue"), "utf8");

assert.match(source, /材质密度/);
assert.match(source, /materialMark/);
assert.match(source, /density/);
assert.match(source, /design:density:add/);
assert.match(source, /design:density:edit/);
assert.match(source, /design:density:remove/);
assert.match(source, /<pagination/);
assert.match(source, /const total = ref\(0\)/);
assert.match(source, /total\.value = response\.total/);
