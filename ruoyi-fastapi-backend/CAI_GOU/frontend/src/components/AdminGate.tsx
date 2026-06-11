"use client";

/**
 * 管理面板使用的管理员令牌存储和轻量访问门禁。
 */

import { FormEvent, ReactNode, useEffect, useState } from "react";
import { Settings } from "lucide-react";

const ADMIN_TOKEN_KEY = "platform1-admin-token";

export function saveAdminToken(token: string) {
  if (typeof window === "undefined") {
    return;
  }
  window.localStorage.setItem(ADMIN_TOKEN_KEY, token);
}

export function readAdminToken() {
  if (typeof window === "undefined") {
    return "";
  }
  return window.localStorage.getItem(ADMIN_TOKEN_KEY) ?? "";
}

export function AdminGate({
  children,
}: {
  children: (token: string) => ReactNode;
}) {
  const [token, setToken] = useState("");
  const [draft, setDraft] = useState("");

  useEffect(() => {
    const savedToken = readAdminToken();
    setToken(savedToken);
    setDraft(savedToken);
  }, []);

  function unlock(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const nextToken = draft.trim();
    if (!nextToken) {
      return;
    }
    saveAdminToken(nextToken);
    setToken(nextToken);
  }

  if (token) {
    return <>{children(token)}</>;
  }

  return (
    <div className="admin-page">
      <section className="admin-gate-panel">
        <div className="admin-gate-icon">
          <Settings size={22} />
        </div>
        <div>
          <div className="eyebrow">管理员模块</div>
          <h1>需要管理员权限</h1>
          <p>状态快照和故障归因只面向管理员。请在设置中或这里输入管理员 Token 后继续。</p>
        </div>
        <form className="admin-gate-form" onSubmit={unlock}>
          <input
            className="input"
            value={draft}
            onChange={(event) => setDraft(event.target.value)}
            placeholder="输入管理员 Token"
            type="password"
          />
          <button className="button" disabled={!draft.trim()} type="submit">
            进入
          </button>
        </form>
      </section>
    </div>
  );
}
