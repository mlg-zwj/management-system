"use client";

/**
 * 登录页，负责用户认证并恢复应用会话。
 */

import Link from "next/link";
import { useRouter } from "next/navigation";
import { FormEvent, useState } from "react";
import {
  ArrowRight,
  Cpu,
  Eye,
  EyeOff,
  Loader2,
  LockKeyhole,
  ShieldCheck,
  Sparkles,
  UserRound,
} from "lucide-react";
import { ApiError, loginUser } from "@/lib/api";
import { writeAuthSession } from "@/lib/auth";

export default function LoginPage() {
  const router = useRouter();
  const [identifier, setIdentifier] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setBusy(true);
    try {
      const response = await loginUser({ identifier: identifier.trim(), password });
      writeAuthSession(response);
      router.replace("/");
    } catch (requestError) {
      setError(requestError instanceof ApiError ? requestError.message : "登录失败，请稍后重试");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="auth-page">
      <section className="auth-brand-panel">
        <div className="auth-brand-mark">
          <Sparkles size={30} />
        </div>
        <div>
          <h1>Platform1</h1>
          <p>普通 AI 聊天工作台</p>
        </div>
        <div className="auth-brand-copy">
          <h2>轻量对话平台</h2>
          <p>集中管理账号与会话，让普通 AI 对话保持同一套工作空间。</p>
        </div>
        <div className="auth-feature-list">
          <span>
            <Cpu size={18} />
            普通聊天
          </span>
          <span>
            <ShieldCheck size={18} />
            用户数据隔离
          </span>
        </div>
      </section>

      <section className="auth-form-panel">
        <div className="auth-card">
          <div className="auth-heading">
            <span>登录</span>
            <h2>欢迎回来</h2>
            <p>使用用户名或手机号进入 Platform1。</p>
          </div>

          <form className="auth-form" onSubmit={handleSubmit}>
            {error ? <div className="auth-error">{error}</div> : null}
            <label>
              <span>用户名或手机号</span>
              <div className="auth-field">
                <UserRound size={18} />
                <input
                  autoComplete="username"
                  disabled={busy}
                  placeholder="请输入用户名或手机号"
                  value={identifier}
                  onChange={(event) => setIdentifier(event.target.value)}
                  required
                />
              </div>
            </label>

            <label>
              <span>密码</span>
              <div className="auth-field">
                <LockKeyhole size={18} />
                <input
                  autoComplete="current-password"
                  disabled={busy}
                  placeholder="请输入密码"
                  type={showPassword ? "text" : "password"}
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                  required
                />
                <button
                  aria-label={showPassword ? "隐藏密码" : "显示密码"}
                  type="button"
                  onClick={() => setShowPassword((value) => !value)}
                >
                  {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
                </button>
              </div>
            </label>

            <button className="auth-submit" disabled={busy || !identifier.trim() || !password} type="submit">
              {busy ? <Loader2 className="spin" size={18} /> : <ArrowRight size={18} />}
              <span>{busy ? "登录中..." : "登录"}</span>
            </button>
          </form>

          <div className="auth-switch">
            还没有账号？
            <Link href="/register">立即注册</Link>
          </div>
        </div>
      </section>
    </main>
  );
}
