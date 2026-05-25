import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const request = readFileSync(resolve("src/utils/request.js"), "utf8");

assert.match(request, /function\s+resolveResponseMessage/);
assert.match(request, /typeof\s+data\s*===\s*['"]string['"]/);
assert.match(request, /resolveResponseMessage\(code,\s*res\.data\)/);
