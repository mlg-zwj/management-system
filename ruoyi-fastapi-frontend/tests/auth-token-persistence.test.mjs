import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const testDir = dirname(fileURLToPath(import.meta.url));

test("auth token persists across scanned work order pages", () => {
  const source = readFileSync(resolve(testDir, "../src/utils/auth.js"), "utf8");

  assert.match(source, /const TokenKey = 'Admin-Token'/, "token key should stay compatible");
  assert.match(source, /let memoryToken = ''/, "token should keep an in-memory fallback for mobile scanned pages");
  assert.match(source, /getStorageToken\(sessionStorage\)/, "getToken should fall back to sessionStorage");
  assert.match(source, /getStorageToken\(localStorage\)/, "getToken should fall back to localStorage");
  assert.match(source, /const TokenCookieOptions = \{ expires: TokenExpires, path: '\/' \}/, "token cookie should be persistent and available to all routes");
  assert.match(source, /Cookies\.set\(TokenKey,\s*token,\s*TokenCookieOptions\)/, "setToken should write a persistent cookie");
  assert.match(source, /setStorageToken\(sessionStorage,\s*token\)/, "setToken should also write sessionStorage");
  assert.match(source, /setStorageToken\(localStorage,\s*token\)/, "setToken should also write localStorage");
  assert.match(source, /removeStorageToken\(sessionStorage\)/, "removeToken should clear sessionStorage");
  assert.match(source, /removeStorageToken\(localStorage\)/, "removeToken should clear localStorage");
  assert.match(source, /Cookies\.remove\(TokenKey,\s*\{ path: '\/' \}\)/, "removeToken should clear the route-wide token cookie");
});
