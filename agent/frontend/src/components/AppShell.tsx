"use client";

/**
 * 应用外壳，负责私有路由守卫，并为页面包裹共享导航框架。
 */

import { useEffect, useState } from "react";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { AppSidebar } from "@/components/AppSidebar";
import { EmbeddedErpConversationBridge } from "@/components/EmbeddedErpConversationBridge";
import { TopFrostedNav } from "@/components/TopFrostedNav";
import {
  EMBEDDED_HOST_EVENT,
  ERP_EMBEDDED_HOST,
  ERP_TOKEN_EVENT,
  readEmbeddedHost,
  useAuthSession,
  withEmbeddedErpParams,
} from "@/lib/auth";

const PUBLIC_ROUTES = new Set(["/login", "/register"]);

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const searchParams = useSearchParams();
  const { ready, token } = useAuthSession();
  const [embeddedHost, setEmbeddedHost] = useState("");
  const isPublicRoute = PUBLIC_ROUTES.has(pathname);
  const isErpEmbeddedFromUrl =
    searchParams.get("embedded") === ERP_EMBEDDED_HOST ||
    Boolean(
      searchParams.get("erpToken") ||
        searchParams.get("procurementToken") ||
        searchParams.get("token") ||
        searchParams.get("handoff") ||
        searchParams.get("erpHandoff"),
    );
  const isErpEmbedded = embeddedHost === ERP_EMBEDDED_HOST || isErpEmbeddedFromUrl;
  const pageContentClassName =
    pathname === "/chat"
      ? "nc-dashboard-page-content is-chat-landing"
      : pathname === "/todo"
        ? "nc-dashboard-page-content is-todo-page"
        : "nc-dashboard-page-content";

  useEffect(() => {
    function syncEmbeddedHost() {
      setEmbeddedHost(readEmbeddedHost());
    }

    syncEmbeddedHost();
    window.addEventListener(EMBEDDED_HOST_EVENT, syncEmbeddedHost);
    window.addEventListener(ERP_TOKEN_EVENT, syncEmbeddedHost);
    window.addEventListener("storage", syncEmbeddedHost);
    return () => {
      window.removeEventListener(EMBEDDED_HOST_EVENT, syncEmbeddedHost);
      window.removeEventListener(ERP_TOKEN_EVENT, syncEmbeddedHost);
      window.removeEventListener("storage", syncEmbeddedHost);
    };
  }, [pathname]);

  useEffect(() => {
    if (!ready) {
      return;
    }
    if (!token && !isPublicRoute && !isErpEmbedded) {
      router.replace("/login");
      return;
    }
    if (token && isPublicRoute && !isErpEmbedded) {
      router.replace(withEmbeddedErpParams("/"));
    }
  }, [embeddedHost, isErpEmbedded, isPublicRoute, ready, router, token]);

  if (isPublicRoute) {
    return <>{children}</>;
  }

  if (!isErpEmbedded && (!ready || !token)) {
    return <div className="route-loading">正在进入工作台...</div>;
  }

  return (
    <div className={isErpEmbedded ? "nc-dashboard-shell nc-dashboard-surface is-erp-embedded" : "nc-dashboard-shell nc-dashboard-surface"}>
      {isErpEmbedded ? <EmbeddedErpConversationBridge /> : null}
      <AppSidebar />
      <main className="nc-dashboard-main">
        <TopFrostedNav />
        <div className={pageContentClassName}>{children}</div>
      </main>
    </div>
  );
}
