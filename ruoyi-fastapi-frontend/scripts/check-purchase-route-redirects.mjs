import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const routerPath = resolve("src/router/index.js");
const routerSource = readFileSync(routerPath, "utf8");

const requiredRedirects = [
  ["/purchase/split-workbench", "/purchase/split-workbench/index"],
  ["/purchase/decision", "/purchase/decision/index"],
  ["/purchase/arrival-confirm", "/purchase/arrival-confirm/index"],
  ["/purchase/overview", "/purchase/overview/index"],
];

const missing = requiredRedirects.filter(([path, redirect]) => {
  const escapedPath = path.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const escapedRedirect = redirect.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const blockPattern = new RegExp(
    `path:\\s*'${escapedPath}',[\\s\\S]*?redirect:\\s*'${escapedRedirect}'`,
    "m",
  );
  return !blockPattern.test(routerSource);
});

if (missing.length) {
  const details = missing
    .map(([path, redirect]) => `${path} -> ${redirect}`)
    .join("\n");
  throw new Error(`Missing route redirects:\n${details}`);
}

console.log("Purchase parent route redirects are configured.");
