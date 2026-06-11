/**
 * Next.js 根布局，挂载全局样式、本地设置桥接和应用外壳。
 */

import type { Metadata } from "next";
import { Suspense } from "react";
import { AppShell } from "@/components/AppShell";
import { LocalSettingsBridge } from "@/components/LocalSettingsBridge";
import "./globals.css";

export const metadata: Metadata = {
  title: "Platform1",
  description: "Plain chat workspace",
};

const settingsBootstrapScript = `
(function () {
  try {
    var defaults = { accentColor: "green", density: "comfortable", fontScale: "100", language: "zh-CN", reduceMotion: false, theme: "system" };
    var raw = window.localStorage.getItem("platform1-local-settings");
    var settings = raw ? Object.assign(defaults, JSON.parse(raw)) : defaults;
    var theme = settings.theme === "system"
      ? (window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light")
      : (settings.theme === "dark" ? "dark" : "light");
    var fontScale = Number(settings.fontScale);
    document.documentElement.lang = settings.language || "zh-CN";
    document.documentElement.dataset.theme = theme;
    document.documentElement.dataset.density = settings.density || "comfortable";
    document.documentElement.dataset.accent = settings.accentColor || "green";
    document.documentElement.dataset.motion = settings.reduceMotion ? "reduced" : "standard";
    document.documentElement.style.setProperty("--font-scale", Number.isFinite(fontScale) ? String(fontScale / 100) : "1");
  } catch (error) {}
})();
`;

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="zh-CN" suppressHydrationWarning>
      <body>
        <script dangerouslySetInnerHTML={{ __html: settingsBootstrapScript }} />
        <LocalSettingsBridge />
        <Suspense fallback={<div className="route-loading">正在进入工作台...</div>}>
          <AppShell>{children}</AppShell>
        </Suspense>
      </body>
    </html>
  );
}
