import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const testDir = dirname(fileURLToPath(import.meta.url));

test("401 relogin redirects to login without clearing the scanned-page token", () => {
  const source = readFileSync(
    resolve(testDir, "../src/utils/request.js"),
    "utf8",
  );

  assert.match(source, /function buildLoginRedirectPath\(\)/, "request interceptor should preserve current route for relogin");
  assert.match(source, /function redirectToLogin\(\)/, "request interceptor should centralize login redirection");
  assert.match(
    source,
    /if \(!getToken\(\)\) \{[\s\S]*redirectToLogin\(\)[\s\S]*return[\s\S]*\}/,
    "401 confirm should not call logout API when there is no token",
  );
  assert.doesNotMatch(
    source,
    /useUserStore\(\)\.logOut\(\)/,
    "401 relogin should not call logout because it clears a token that may still be valid for the next scanned work order",
  );
  assert.match(
    source,
    /redirectToLogin\(\)/,
    "401 confirm should still send the user back to login with the current scan route",
  );
  assert.doesNotMatch(
    source,
    /location\.href\s*=\s*['"]\/index['"]/,
    "relogin should not lose the current scan work order route by going to /index",
  );
});
