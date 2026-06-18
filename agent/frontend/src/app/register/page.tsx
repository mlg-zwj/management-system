"use client";

/**
 * 注册页，在调用认证接口前执行本地校验。
 */

import Link from "next/link";
import { useRouter } from "next/navigation";
import { FormEvent, useState } from "react";
import {
  ArrowRight,
  Eye,
  EyeOff,
  Loader2,
  LockKeyhole,
  Phone,
  Sparkles,
  UserRound,
} from "lucide-react";
import { ApiError, registerUser } from "@/lib/api";
import { writeAuthSession } from "@/lib/auth";

const PHONE_PATTERN = /^1[3-9]\d{9}$/;
const ERP_ENTRY_URL = process.env.NEXT_PUBLIC_ERP_ENTRY_URL || "http://127.0.0.1:18080";
const STANDALONE_AUTH_ENABLED = process.env.NEXT_PUBLIC_AGENT_STANDALONE_AUTH === "true";

export default function RegisterPage() {
  const router = useRouter();
  const [username, setUsername] = useState("");
  const [phone, setPhone] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const nextUsername = username.trim();
    const nextPhone = phone.trim();
    setError("");

    if (nextUsername.length < 2) {
      setError("用户名至少需要 2 个字符");
      return;
    }
    if (!PHONE_PATTERN.test(nextPhone)) {
      setError("请输入正确的手机号");
      return;
    }
    if (password.length < 6) {
      setError("密码至少需要 6 位");
      return;
    }
    if (password !== confirmPassword) {
      setError("两次输入的密码不一致");
      return;
    }

    setBusy(true);
    try {
      const response = await registerUser({
        username: nextUsername,
        phone: nextPhone,
        password,
      });
      writeAuthSession(response);
      router.replace("/");
    } catch (requestError) {
      setError(requestError instanceof ApiError ? requestError.message : "注册失败，请稍后重试");
    } finally {
      setBusy(false);
    }
  }

  if (!STANDALONE_AUTH_ENABLED) {
    return (
      <main className="auth-page">
        <section className="auth-brand-panel">
          <div className="auth-brand-mark">
            <Sparkles size={30} />
          </div>
          <div>
            <h1>ERP Agent</h1>
            <p>ERP 内嵌协同模块</p>
          </div>
          <div className="auth-brand-copy">
            <h2>账号由 ERP 管理</h2>
            <p>Agent 不再开放独立注册。用户、角色和权限以 ERP 为准。</p>
          </div>
        </section>

        <section className="auth-form-panel">
          <div className="auth-card compact">
            <div className="auth-heading">
              <span>入口已收敛</span>
              <h2>请从 ERP 登录</h2>
              <p>当前地址是 Agent 开发调试端口，不是正式业务入口。</p>
            </div>
            <a className="auth-submit" href={ERP_ENTRY_URL}>
              <ArrowRight size={18} />
              <span>打开 ERP 登录</span>
            </a>
          </div>
        </section>
      </main>
    );
  }

  return (
    <main className="auth-page">
      <section className="auth-brand-panel">
        <div className="auth-brand-mark">
          <Sparkles size={30} />
        </div>
        <div>
          <h1>Agent</h1>
          <p>普通 AI 聊天工作台</p>
        </div>
        <div className="auth-brand-copy">
          <h2>创建你的工作账号</h2>
          <p>账号写入 Docker PostgreSQL，后续会话、文件和管理员能力都可以围绕用户统一管理。</p>
        </div>
        <div className="auth-schema-card">
          <span>用户字段</span>
          <strong>用户名 / 手机号 / 密码哈希 / 状态</strong>
          <small>密码只保存 PBKDF2 哈希，不保存明文。</small>
        </div>
      </section>

      <section className="auth-form-panel">
        <div className="auth-card compact">
          <div className="auth-heading">
            <span>注册</span>
            <h2>创建账号</h2>
            <p>手机号用于登录和用户管理展示。</p>
          </div>

          <form className="auth-form" onSubmit={handleSubmit}>
            {error ? <div className="auth-error">{error}</div> : null}
            <label>
              <span>用户名</span>
              <div className="auth-field">
                <UserRound size={18} />
                <input
                  autoComplete="username"
                  disabled={busy}
                  placeholder="例如 KuaiKaiche"
                  value={username}
                  onChange={(event) => setUsername(event.target.value)}
                  required
                />
              </div>
            </label>

            <label>
              <span>手机号</span>
              <div className="auth-field">
                <Phone size={18} />
                <input
                  autoComplete="tel"
                  disabled={busy}
                  inputMode="numeric"
                  maxLength={11}
                  pattern="^1[3-9][0-9]{9}$"
                  placeholder="请输入 11 位手机号"
                  type="tel"
                  value={phone}
                  onChange={(event) => setPhone(event.target.value)}
                  required
                />
              </div>
            </label>

            <label>
              <span>密码</span>
              <div className="auth-field">
                <LockKeyhole size={18} />
                <input
                  autoComplete="new-password"
                  disabled={busy}
                  placeholder="至少 6 位"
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

            <label>
              <span>确认密码</span>
              <div className="auth-field">
                <LockKeyhole size={18} />
                <input
                  autoComplete="new-password"
                  disabled={busy}
                  placeholder="请再次输入密码"
                  type={showPassword ? "text" : "password"}
                  value={confirmPassword}
                  onChange={(event) => setConfirmPassword(event.target.value)}
                  required
                />
              </div>
            </label>

            <button className="auth-submit" disabled={busy} type="submit">
              {busy ? <Loader2 className="spin" size={18} /> : <ArrowRight size={18} />}
              <span>{busy ? "注册中..." : "立即注册"}</span>
            </button>
          </form>

          <div className="auth-switch">
            已有账号？
            <Link href="/login">立即登录</Link>
          </div>
        </div>
      </section>
    </main>
  );
}
