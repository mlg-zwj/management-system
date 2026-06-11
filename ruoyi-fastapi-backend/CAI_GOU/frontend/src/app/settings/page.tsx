"use client";

/**
 * 设置页，负责本地 UI 偏好、会话保留、环境信息和管理员用户控制。
 */

import Link from "next/link";
import { useEffect, useState } from "react";
import {
  Archive,
  ArrowLeft,
  Brush,
  Check,
  CircleGauge,
  Clock,
  Download,
  Globe2,
  HardDrive,
  KeyRound,
  Languages,
  ListFilter,
  MonitorCog,
  Plus,
  RefreshCw,
  ServerCog,
  Settings,
  ShieldCheck,
  Trash2,
  Upload,
} from "lucide-react";
import { readAdminToken, saveAdminToken } from "@/components/AdminGate";
import {
  createProcurementSupplier,
  importProcurementSuppliers,
  listProcurementPurchaseOrders,
  listProcurementSuppliers,
  listUsers,
  submitProcurementQuotesToErp,
  updateProcurementSupplier,
  updateUserStatus,
  type ProcurementPurchaseOrder,
  type ProcurementSupplier,
} from "@/lib/api";
import type { AuthUser } from "@/lib/auth";
import { defaultLocalSettings, readLocalSettings, writeLocalSettings, type LocalSettings } from "@/lib/localSettings";
import { useSessionStore } from "@/stores/session";

type SettingsTab =
  | "general"
  | "appearance"
  | "language"
  | "sessions"
  | "admin"
  | "environment";

const tabs: Array<{
  id: SettingsTab;
  label: string;
  icon: typeof Settings;
}> = [
  { id: "general", label: "常规", icon: Settings },
  { id: "appearance", label: "外观", icon: Brush },
  { id: "language", label: "中英文", icon: Languages },
  { id: "sessions", label: "Session 管理", icon: CircleGauge },
  { id: "admin", label: "管理员", icon: ShieldCheck },
  { id: "environment", label: "环境", icon: ServerCog },
];

type OptionCardProps = {
  active?: boolean;
  description: string;
  icon: typeof Settings;
  label: string;
  onClick?: () => void;
};

function OptionCard({ active = false, description, icon: Icon, label, onClick }: OptionCardProps) {
  return (
    <button className="settings-option-card" data-active={active} onClick={onClick} type="button">
      <Icon size={20} />
      <span>
        <strong>{label}</strong>
        <small>{description}</small>
      </span>
      <span className="settings-radio">{active ? <Check size={14} /> : null}</span>
    </button>
  );
}

function SwitchRow({
  checked,
  description,
  label,
  onChange,
}: {
  checked: boolean;
  description: string;
  label: string;
  onChange: () => void;
}) {
  return (
    <div className="settings-row">
      <div>
        <strong>{label}</strong>
        <span>{description}</span>
      </div>
      <button className="settings-switch" data-checked={checked} onClick={onChange} type="button">
        <span />
      </button>
    </div>
  );
}

function SelectRow({
  description,
  label,
  onChange,
  options,
  value,
}: {
  description: string;
  label: string;
  onChange: (value: string) => void;
  options: Array<{ label: string; value: string }>;
  value: string;
}) {
  return (
    <label className="settings-row">
      <div>
        <strong>{label}</strong>
        <span>{description}</span>
      </div>
      <select className="settings-select" value={value} onChange={(event) => onChange(event.target.value)}>
        {options.map((option) => (
          <option key={option.value} value={option.value}>
            {option.label}
          </option>
        ))}
      </select>
    </label>
  );
}

function RangeRow({
  description,
  label,
  max,
  min,
  onChange,
  step = 1,
  suffix = "",
  value,
}: {
  description: string;
  label: string;
  max: number;
  min: number;
  onChange: (value: string) => void;
  step?: number;
  suffix?: string;
  value: string;
}) {
  return (
    <label className="settings-row">
      <div>
        <strong>{label}</strong>
        <span>{description}</span>
      </div>
      <div className="settings-range-control">
        <input
          max={max}
          min={min}
          onChange={(event) => onChange(event.target.value)}
          step={step}
          type="range"
          value={value}
        />
        <strong>{value}{suffix}</strong>
      </div>
    </label>
  );
}

export default function SettingsPage() {
  const [activeTab, setActiveTab] = useState<SettingsTab>("general");
  const [settings, setSettings] = useState<LocalSettings>(defaultLocalSettings);
  const [settingsReady, setSettingsReady] = useState(false);
  const [adminToken, setAdminToken] = useState("");
  const [adminSaved, setAdminSaved] = useState(false);
  const [users, setUsers] = useState<AuthUser[]>([]);
  const [usersLoading, setUsersLoading] = useState(false);
  const [usersNotice, setUsersNotice] = useState("");
  const [suppliers, setSuppliers] = useState<ProcurementSupplier[]>([]);
  const [suppliersLoading, setSuppliersLoading] = useState(false);
  const [suppliersNotice, setSuppliersNotice] = useState("");
  const [purchaseOrders, setPurchaseOrders] = useState<ProcurementPurchaseOrder[]>([]);
  const [purchaseOrdersLoading, setPurchaseOrdersLoading] = useState(false);
  const [purchaseOrdersNotice, setPurchaseOrdersNotice] = useState("");
  const [supplierForm, setSupplierForm] = useState({
    supplierCode: "",
    supplierName: "",
    category: "",
    supplierRank: "",
    authUserId: "",
  });
  const [sessionCacheNotice, setSessionCacheNotice] = useState("");
  const sessions = useSessionStore((state) => state.sessions);
  const clearSessions = useSessionStore((state) => state.clearSessions);
  const applySessionSettings = useSessionStore((state) => state.applyLocalSettings);

  useEffect(() => {
    setAdminToken(readAdminToken());
    setSettings(readLocalSettings());
    setSettingsReady(true);
  }, []);

  useEffect(() => {
    if (!settingsReady) {
      return;
    }
    writeLocalSettings(settings);
    applySessionSettings(settings);
  }, [applySessionSettings, settings, settingsReady]);

  function updateSetting<Key extends keyof LocalSettings>(key: Key, value: LocalSettings[Key]) {
    setSettings((current) => ({ ...current, [key]: value }));
  }

  function persistAdminToken() {
    saveAdminToken(adminToken.trim());
    setAdminSaved(true);
    window.setTimeout(() => setAdminSaved(false), 1800);
  }

  async function loadUsers() {
    const token = adminToken.trim();
    if (!token) {
      setUsersNotice("请先输入管理员 Token。");
      return;
    }
    setUsersLoading(true);
    setUsersNotice("");
    try {
      setUsers(await listUsers(token));
      setUsersNotice("用户列表已更新。");
    } catch (error) {
      setUsersNotice(error instanceof Error ? error.message : "用户列表读取失败。");
    } finally {
      setUsersLoading(false);
    }
  }

  async function toggleUserActive(user: AuthUser) {
    const token = adminToken.trim();
    if (!token) {
      setUsersNotice("请先输入管理员 Token。");
      return;
    }
    setUsersLoading(true);
    setUsersNotice("");
    try {
      const updatedUser = await updateUserStatus(user.id, { is_active: !user.is_active }, token);
      setUsers((current) => current.map((item) => (item.id === updatedUser.id ? updatedUser : item)));
      setUsersNotice(updatedUser.is_active ? "账号已启用。" : "账号已停用。");
    } catch (error) {
      setUsersNotice(error instanceof Error ? error.message : "用户状态更新失败。");
    } finally {
      setUsersLoading(false);
    }
  }

  async function changeUserRole(user: AuthUser, role: "admin" | "buyer" | "supplier" | "user") {
    const token = adminToken.trim();
    if (!token) {
      setUsersNotice("请先输入管理员 Token。");
      return;
    }
    setUsersLoading(true);
    setUsersNotice("");
    try {
      const updatedUser = await updateUserStatus(user.id, { role }, token);
      setUsers((current) => current.map((item) => (item.id === updatedUser.id ? updatedUser : item)));
      setUsersNotice("用户角色已更新。");
    } catch (error) {
      setUsersNotice(error instanceof Error ? error.message : "用户角色更新失败。");
    } finally {
      setUsersLoading(false);
    }
  }

  async function loadSuppliers() {
    setSuppliersLoading(true);
    setSuppliersNotice("");
    try {
      setSuppliers(await listProcurementSuppliers());
      setSuppliersNotice("供应商列表已更新。");
    } catch (error) {
      setSuppliersNotice(error instanceof Error ? error.message : "供应商列表读取失败。");
    } finally {
      setSuppliersLoading(false);
    }
  }

  async function createSupplier() {
    if (!supplierForm.supplierCode.trim() || !supplierForm.supplierName.trim()) {
      setSuppliersNotice("请填写供应商编码和名称。");
      return;
    }
    setSuppliersLoading(true);
    setSuppliersNotice("");
    try {
      const supplier = await createProcurementSupplier({
        supplierCode: supplierForm.supplierCode.trim(),
        supplierName: supplierForm.supplierName.trim(),
        category: supplierForm.category.trim() || null,
        supplierRank: supplierForm.supplierRank.trim() ? Number(supplierForm.supplierRank) : null,
        authUserId: supplierForm.authUserId.trim() || null,
        isActive: true,
      });
      setSuppliers((current) => [...current, supplier]);
      setSupplierForm({
        supplierCode: "",
        supplierName: "",
        category: "",
        supplierRank: "",
        authUserId: "",
      });
      setSuppliersNotice("供应商已新增。");
    } catch (error) {
      setSuppliersNotice(error instanceof Error ? error.message : "供应商新增失败。");
    } finally {
      setSuppliersLoading(false);
    }
  }

  async function importSupplierFile(file: File | null) {
    if (!file) {
      return;
    }
    setSuppliersLoading(true);
    setSuppliersNotice("");
    try {
      const result = await importProcurementSuppliers(file);
      setSuppliersNotice(
        `导入完成：新增 ${String(result.created ?? 0)}，更新 ${String(result.updated ?? 0)}。`,
      );
      setSuppliers(await listProcurementSuppliers());
    } catch (error) {
      setSuppliersNotice(error instanceof Error ? error.message : "供应商导入失败。");
    } finally {
      setSuppliersLoading(false);
    }
  }

  async function bindSupplierUser(supplier: ProcurementSupplier, authUserId: string) {
    setSuppliersLoading(true);
    setSuppliersNotice("");
    try {
      const updated = await updateProcurementSupplier(supplier.id, {
        authUserId: authUserId || null,
      });
      setSuppliers((current) => current.map((item) => (item.id === updated.id ? updated : item)));
      setSuppliersNotice("供应商用户绑定已更新。");
    } catch (error) {
      setSuppliersNotice(error instanceof Error ? error.message : "供应商绑定失败。");
    } finally {
      setSuppliersLoading(false);
    }
  }

  async function loadPurchaseOrders() {
    setPurchaseOrdersLoading(true);
    setPurchaseOrdersNotice("");
    try {
      setPurchaseOrders(await listProcurementPurchaseOrders());
      setPurchaseOrdersNotice("采购订单列表已更新。");
    } catch (error) {
      setPurchaseOrdersNotice(error instanceof Error ? error.message : "采购订单读取失败。");
    } finally {
      setPurchaseOrdersLoading(false);
    }
  }

  async function submitOrderQuotes(order: ProcurementPurchaseOrder) {
    setPurchaseOrdersLoading(true);
    setPurchaseOrdersNotice("");
    try {
      const updated = await submitProcurementQuotesToErp(order.id);
      setPurchaseOrders((current) =>
        current.map((item) => (item.id === updated.id ? updated : item)),
      );
      setPurchaseOrdersNotice("已创建 ERP 报价回调任务。");
    } catch (error) {
      setPurchaseOrdersNotice(error instanceof Error ? error.message : "报价提交失败。");
    } finally {
      setPurchaseOrdersLoading(false);
    }
  }

  function quoteCount(order: ProcurementPurchaseOrder) {
    const quoteResults = order.payload.quoteResults;
    return Array.isArray(quoteResults) ? quoteResults.length : 0;
  }

  function assignmentSummary(order: ProcurementPurchaseOrder) {
    const assignments = order.assignments ?? [];
    const accepted = assignments.filter((item) => item.status === "accepted").length;
    const quoted = assignments.filter((item) => item.status === "quoted").length;
    const published = assignments.filter((item) => item.status === "published").length;
    return `供应商 ${assignments.length}，报价 ${quoted}，待回复 ${published}，接单 ${accepted}`;
  }

  function clearSessionCache() {
    if (settings.confirmBeforeClear && !window.confirm("确认清空本地会话缓存？")) {
      return;
    }
    window.localStorage.removeItem("platform1-session");
    clearSessions();
    setSessionCacheNotice("本地会话缓存已清理，刷新后生效。");
  }

  function exportSessionCache() {
    const rawSession = window.localStorage.getItem("platform1-session") ?? "{}";
    const blob = new Blob([rawSession], { type: "application/json" });
    const url = window.URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = `platform1-sessions-${new Date().toISOString().slice(0, 10)}.json`;
    anchor.click();
    window.URL.revokeObjectURL(url);
    setSessionCacheNotice("本地会话缓存已导出。");
  }

  return (
    <div className="settings-page">
      <aside className="settings-local-sidebar" aria-label="设置导航">
        <Link className="settings-back-link" href="/chat">
          <ArrowLeft size={18} />
          <span>返回应用</span>
        </Link>
        <nav className="settings-local-nav">
          {tabs.map((tab) => {
            const Icon = tab.icon;
            return (
              <button
                className="settings-local-tab"
                data-active={activeTab === tab.id}
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                type="button"
              >
                <Icon size={18} />
                <span>{tab.label}</span>
              </button>
            );
          })}
        </nav>
      </aside>

      <main className="settings-main-panel">
        {activeTab === "general" ? (
          <section className="settings-section">
            <div className="settings-heading">
              <span>常规</span>
              <h1>对话行为</h1>
              <p>控制默认打开位置、会话恢复和本地历史保留策略。</p>
            </div>
            <div className="settings-card">
              <SelectRow
                description="访问根地址或登录后进入的位置；旧 Session 没有可用记录时回到新会话。"
                label="默认打开目标"
                value={settings.defaultTarget}
                onChange={(value) => updateSetting("defaultTarget", value as LocalSettings["defaultTarget"])}
                options={[
                  { label: "新会话", value: "new" },
                  { label: "旧 Session", value: "last" },
                ]}
              />
              <SwitchRow
                checked={settings.autoSaveSession}
                description="发送消息和刷新状态时保留本地会话记录。"
                label="自动保存会话"
                onChange={() => updateSetting("autoSaveSession", !settings.autoSaveSession)}
              />
            </div>
          </section>
        ) : null}

        {activeTab === "appearance" ? (
          <section className="settings-section">
            <div className="settings-heading">
              <span>外观</span>
              <h1>界面外观</h1>
              <p>主题、强调色、字体缩放和密度会立即应用到当前工作台。</p>
            </div>
            <div className="settings-option-grid three">
              <OptionCard
                active={settings.theme === "system"}
                description="跟随 Windows 或浏览器主题。"
                icon={MonitorCog}
                label="跟随系统"
                onClick={() => updateSetting("theme", "system")}
              />
              <OptionCard
                active={settings.theme === "light"}
                description="浅色、低干扰的工作台界面。"
                icon={Brush}
                label="浅色"
                onClick={() => updateSetting("theme", "light")}
              />
              <OptionCard
                active={settings.theme === "dark"}
                description="适合夜间使用，界面保持低亮度高对比。"
                icon={HardDrive}
                label="深色"
                onClick={() => updateSetting("theme", "dark")}
              />
            </div>
            <div className="settings-card">
              <SelectRow
                description="控制选中态、按钮和状态提示的主色。"
                label="强调色"
                value={settings.accentColor}
                onChange={(value) => updateSetting("accentColor", value)}
                options={[
                  { label: "青绿", value: "green" },
                  { label: "蓝色", value: "blue" },
                  { label: "石墨", value: "slate" },
                ]}
              />
              <RangeRow
                description="影响页面主体文字和设置页控件字号。"
                label="字体缩放"
                min={90}
                max={115}
                step={5}
                suffix="%"
                value={settings.fontScale}
                onChange={(value) => updateSetting("fontScale", value)}
              />
              <SwitchRow
                checked={settings.reduceMotion}
                description="关闭大部分 hover、切换和加载动画，适合长时间工作。"
                label="减少动态效果"
                onChange={() => updateSetting("reduceMotion", !settings.reduceMotion)}
              />
            </div>
            <div className="settings-card">
              <SelectRow
                description="影响左侧会话列表和输入区的间距。"
                label="显示密度"
                value={settings.density}
                onChange={(value) => updateSetting("density", value)}
                options={[
                  { label: "舒适", value: "comfortable" },
                  { label: "紧凑", value: "compact" },
                ]}
              />
            </div>
          </section>
        ) : null}

        {activeTab === "language" ? (
          <section className="settings-section">
            <div className="settings-heading">
              <span>中英文</span>
              <h1>语言与术语</h1>
              <p>控制界面语言、技术术语和日志进入前端时的翻译策略。</p>
            </div>
            <div className="settings-option-grid two">
              <OptionCard
                active={settings.language === "zh-CN"}
                description="会话、状态、管理员页优先显示中文。"
                icon={Languages}
                label="中文界面"
                onClick={() => updateSetting("language", "zh-CN")}
              />
              <OptionCard
                active={settings.language === "en-US"}
                description="保留英文技术词，适合对外协作演示。"
                icon={Globe2}
                label="English"
                onClick={() => updateSetting("language", "en-US")}
              />
            </div>
            <div className="settings-card">
              <SelectRow
                description="决定语言设置影响哪些区域。"
                label="语言作用范围"
                value={settings.languageScope}
                onChange={(value) => updateSetting("languageScope", value)}
                options={[
                  { label: "界面文案", value: "ui" },
                  { label: "界面 + 状态日志", value: "ui_logs" },
                  { label: "全部可翻译内容", value: "all" },
                ]}
              />
              <SelectRow
                description="控制 Session、Token 等词的显示方式。"
                label="技术术语"
                value={settings.terminology}
                onChange={(value) => updateSetting("terminology", value)}
                options={[
                  { label: "中文优先", value: "cn" },
                  { label: "中英双语", value: "bilingual" },
                  { label: "保留英文", value: "en" },
                ]}
              />
              <SelectRow
                description="控制侧边栏和日志中的时间显示方式。"
                label="时间格式"
                value={settings.dateTimeFormat}
                onChange={(value) => updateSetting("dateTimeFormat", value)}
                options={[
                  { label: "相对时间", value: "relative" },
                  { label: "日期 + 时间", value: "datetime" },
                  { label: "仅日期", value: "date" },
                ]}
              />
              <SwitchRow
                checked={settings.logLocalization}
                description="后端日志进入前端时优先转换成更容易读懂的中文状态。"
                label="日志中文化"
                onChange={() => updateSetting("logLocalization", !settings.logLocalization)}
              />
            </div>
          </section>
        ) : null}

        {activeTab === "sessions" ? (
          <section className="settings-section">
            <div className="settings-heading">
              <span>Session 管理</span>
              <h1>会话保留与恢复</h1>
              <p>控制左侧最近会话和本地缓存策略。</p>
            </div>
            <div className="settings-summary-grid">
              <div>
                <Clock size={18} />
                <span>本地会话</span>
                <strong>{sessions.length}</strong>
              </div>
              <div>
                <ListFilter size={18} />
                <span>侧边栏显示</span>
                <strong>{settings.recentLimit} 条</strong>
              </div>
              <div>
                <Archive size={18} />
                <span>保留周期</span>
                <strong>{settings.sessionRetentionDays} 天</strong>
              </div>
            </div>
            <div className="settings-card">
              <SelectRow
                description="左侧侧边栏默认显示的会话总数，超过后显示展开全部。"
                label="最近会话显示数量"
                value={settings.recentLimit}
                onChange={(value) => updateSetting("recentLimit", value)}
                options={[
                  { label: "10 条", value: "10" },
                  { label: "20 条", value: "20" },
                  { label: "50 条", value: "50" },
                ]}
              />
              <SelectRow
                description="新会话进入历史列表时的标题来源。"
                label="标题生成方式"
                value={settings.sessionTitleMode}
                onChange={(value) => updateSetting("sessionTitleMode", value)}
                options={[
                  { label: "按首条消息自动生成", value: "auto" },
                  { label: "固定显示新对话", value: "fixed" },
                  { label: "保留后端标题", value: "backend" },
                ]}
              />
              <SelectRow
                description="侧边栏会话列表的分组方式。"
                label="会话分组"
                value={settings.sessionGroupMode}
                onChange={(value) => updateSetting("sessionGroupMode", value)}
                options={[
                  { label: "按时间分组", value: "time" },
                  { label: "仅显示最近", value: "flat" },
                ]}
              />
              <SelectRow
                description="超过该天数的本地会话可作为清理候选。"
                label="本地保留周期"
                value={settings.sessionRetentionDays}
                onChange={(value) => updateSetting("sessionRetentionDays", value)}
                options={[
                  { label: "7 天", value: "7" },
                  { label: "30 天", value: "30" },
                  { label: "90 天", value: "90" },
                  { label: "永久保留", value: "0" },
                ]}
              />
              <SwitchRow
                checked={settings.restoreSession}
                description="保留当前 Session 编号；默认目标选择旧 Session 时会自动保留。"
                label="刷新后保持当前会话"
                onChange={() => updateSetting("restoreSession", !settings.restoreSession)}
              />
              <SwitchRow
                checked={settings.confirmBeforeClear}
                description="清空本地会话缓存前要求再次确认。"
                label="清空前确认"
                onChange={() => updateSetting("confirmBeforeClear", !settings.confirmBeforeClear)}
              />
              <div className="settings-row">
                <div>
                  <strong>当前缓存</strong>
                  <span>{sessions.length} 条本地会话记录，可导出或清空。</span>
                </div>
                <div className="settings-button-group">
                  <button className="settings-secondary-button" onClick={exportSessionCache} type="button">
                    <Download size={16} />
                    导出
                  </button>
                  <button className="settings-secondary-button danger" onClick={clearSessionCache} type="button">
                    <Trash2 size={16} />
                    清空
                  </button>
                </div>
              </div>
              {sessionCacheNotice ? <div className="settings-notice">{sessionCacheNotice}</div> : null}
            </div>
          </section>
        ) : null}

        {activeTab === "admin" ? (
          <section className="settings-section">
            <div className="settings-heading">
              <span>管理员</span>
              <h1>账号管理</h1>
              <p>保留基础用户管理入口，普通用户不会在主界面看到。</p>
            </div>
            <div className="settings-card">
              <label className="settings-token-row">
                <div>
                  <strong>管理员 Token</strong>
                  <span>保存后可读取用户列表并调整账号状态。</span>
                </div>
                <input
                  className="settings-input"
                  value={adminToken}
                  onChange={(event) => setAdminToken(event.target.value)}
                  placeholder="输入管理员 Token"
                  type="password"
                />
              </label>
              <div className="settings-row">
                <div>
                  <strong>权限保存</strong>
                  <span>Token 仅保存到当前浏览器本地存储。</span>
                </div>
                <button className="settings-secondary-button" onClick={persistAdminToken} type="button">
                  <KeyRound size={16} />
                  {adminSaved ? "已保存" : "保存 Token"}
                </button>
              </div>
              <div className="settings-row">
                <div>
                  <strong>用户管理</strong>
                  <span>读取认证库，可查看账号并停用或启用登录权限。</span>
                </div>
                <button
                  className="settings-secondary-button"
                  disabled={usersLoading}
                  onClick={() => void loadUsers()}
                  type="button"
                >
                  <RefreshCw size={16} />
                  {usersLoading ? "读取中" : "刷新用户"}
                </button>
              </div>
              {usersNotice ? <div className="settings-notice">{usersNotice}</div> : null}
              {users.length > 0 ? (
                <div className="settings-user-list">
                  {users.map((user) => (
                    <div className="settings-user-card" key={user.id}>
                      <div className="settings-user-main">
                        <strong>{user.username}</strong>
                        <span>{user.phone || user.email}</span>
                        <small>
                          {user.role} · {new Date(user.created_at).toLocaleString()}
                        </small>
                      </div>
                      <div className="settings-user-actions">
                        <select
                          className="settings-user-role"
                          disabled={usersLoading}
                          onChange={(event) =>
                            void changeUserRole(
                              user,
                              event.target.value as "admin" | "buyer" | "supplier" | "user",
                            )
                          }
                          value={user.role}
                        >
                          <option value="user">普通用户</option>
                          <option value="buyer">采购人员</option>
                          <option value="supplier">供应商</option>
                          <option value="admin">管理员</option>
                        </select>
                        <span className="settings-user-status" data-active={user.is_active}>
                          {user.is_active ? "可登录" : "已停用"}
                        </span>
                        <button
                          className="settings-secondary-button"
                          disabled={usersLoading}
                          onClick={() => void toggleUserActive(user)}
                          type="button"
                        >
                          {user.is_active ? "停用" : "启用"}
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              ) : null}
              <div className="settings-row">
                <div>
                  <strong>供应商列表</strong>
                  <span>导入供应商主数据，并绑定到 supplier 角色用户。</span>
                </div>
                <div className="settings-button-group">
                  <label className="settings-secondary-button">
                    <Upload size={16} />
                    导入 Excel
                    <input
                      hidden
                      type="file"
                      accept=".xlsx,.csv"
                      onChange={(event) => {
                        void importSupplierFile(event.target.files?.[0] ?? null);
                        event.target.value = "";
                      }}
                    />
                  </label>
                  <button
                    className="settings-secondary-button"
                    disabled={suppliersLoading}
                    onClick={() => void loadSuppliers()}
                    type="button"
                  >
                    <RefreshCw size={16} />
                    {suppliersLoading ? "读取中" : "刷新供应商"}
                  </button>
                </div>
              </div>
              <div className="settings-supplier-create">
                <input
                  className="settings-input"
                  placeholder="供应商编码"
                  value={supplierForm.supplierCode}
                  onChange={(event) =>
                    setSupplierForm((current) => ({ ...current, supplierCode: event.target.value }))
                  }
                />
                <input
                  className="settings-input"
                  placeholder="供应商名称"
                  value={supplierForm.supplierName}
                  onChange={(event) =>
                    setSupplierForm((current) => ({ ...current, supplierName: event.target.value }))
                  }
                />
                <input
                  className="settings-input"
                  placeholder="品类"
                  value={supplierForm.category}
                  onChange={(event) =>
                    setSupplierForm((current) => ({ ...current, category: event.target.value }))
                  }
                />
                <input
                  className="settings-input"
                  placeholder="排序"
                  value={supplierForm.supplierRank}
                  onChange={(event) =>
                    setSupplierForm((current) => ({ ...current, supplierRank: event.target.value }))
                  }
                />
                <select
                  className="settings-input"
                  value={supplierForm.authUserId}
                  onChange={(event) =>
                    setSupplierForm((current) => ({ ...current, authUserId: event.target.value }))
                  }
                >
                  <option value="">未绑定用户</option>
                  {users
                    .filter((user) => user.role === "supplier")
                    .map((user) => (
                      <option key={user.id} value={user.id}>
                        {user.username}
                      </option>
                    ))}
                </select>
                <button
                  className="settings-secondary-button"
                  disabled={suppliersLoading}
                  onClick={() => void createSupplier()}
                  type="button"
                >
                  <Plus size={16} />
                  新增
                </button>
              </div>
              {suppliersNotice ? <div className="settings-notice">{suppliersNotice}</div> : null}
              {suppliers.length > 0 ? (
                <div className="settings-user-list">
                  {suppliers.map((supplier) => (
                    <div className="settings-user-card" key={supplier.id}>
                      <div className="settings-user-main">
                        <strong>{supplier.supplierName}</strong>
                        <span>
                          {supplier.supplierCode}
                          {supplier.category ? ` · ${supplier.category}` : ""}
                        </span>
                        <small>
                          排序 {supplier.supplierRank ?? "-"} · {supplier.isActive ? "启用" : "停用"}
                        </small>
                      </div>
                      <div className="settings-user-actions">
                        <select
                          className="settings-user-role"
                          disabled={suppliersLoading}
                          value={supplier.authUserId ?? ""}
                          onChange={(event) => void bindSupplierUser(supplier, event.target.value)}
                        >
                          <option value="">未绑定用户</option>
                          {users
                            .filter((user) => user.role === "supplier")
                            .map((user) => (
                              <option key={user.id} value={user.id}>
                                {user.username}
                              </option>
                            ))}
                        </select>
                      </div>
                    </div>
                  ))}
                </div>
              ) : null}
              <div className="settings-row">
                <div>
                  <strong>采购订单协同</strong>
                  <span>查看 ERP 推送或本地发布的订单，提交已收集报价给 ERP 比价。</span>
                </div>
                <button
                  className="settings-secondary-button"
                  disabled={purchaseOrdersLoading}
                  onClick={() => void loadPurchaseOrders()}
                  type="button"
                >
                  <RefreshCw size={16} />
                  {purchaseOrdersLoading ? "读取中" : "刷新订单"}
                </button>
              </div>
              {purchaseOrdersNotice ? <div className="settings-notice">{purchaseOrdersNotice}</div> : null}
              {purchaseOrders.length > 0 ? (
                <div className="settings-user-list">
                  {purchaseOrders.map((order) => {
                    const quotes = quoteCount(order);
                    const canSubmitQuotes =
                      quotes > 0 &&
                      ["quote_collecting", "awaiting_backend_order", "quote_expired"].includes(order.status);
                    return (
                      <div className="settings-user-card" key={order.id}>
                        <div className="settings-user-main">
                          <strong>{order.orderNo}</strong>
                          <span>
                            {order.businessStage || "quote"} · {order.status}
                            {order.requestKey ? ` · ${order.requestKey}` : ""}
                          </span>
                          <small>
                            {assignmentSummary(order)}
                            {order.quoteExpiresAt ? ` · 截止 ${new Date(order.quoteExpiresAt).toLocaleString()}` : ""}
                          </small>
                        </div>
                        <div className="settings-user-actions">
                          <span className="settings-user-status" data-active={quotes > 0}>
                            {quotes} 份报价
                          </span>
                          <button
                            className="settings-secondary-button"
                            disabled={purchaseOrdersLoading || !canSubmitQuotes}
                            onClick={() => void submitOrderQuotes(order)}
                            type="button"
                          >
                            提交 ERP
                          </button>
                        </div>
                      </div>
                    );
                  })}
                </div>
              ) : null}
            </div>
          </section>
        ) : null}

        {activeTab === "environment" ? (
          <section className="settings-section">
            <div className="settings-heading">
              <span>环境</span>
              <h1>本地运行配置</h1>
              <p>用于确认当前前端、后端服务的默认连接方式。</p>
            </div>
            <div className="settings-card">
              <div className="settings-env-row">
                <span>前端</span>
                <strong>Next.js 本地工作台</strong>
                <code>http://当前主机:19081</code>
              </div>
              <div className="settings-env-row">
                <span>后端 API</span>
                <strong>FastAPI Service</strong>
                <code>{process.env.NEXT_PUBLIC_API_BASE || "http://当前主机:19080"}</code>
              </div>
              <div className="settings-env-row">
                <span>文件空间</span>
                <strong>当前 Session 目录</strong>
                <code>workspace/session/&lt;session_id&gt;</code>
              </div>
            </div>
          </section>
        ) : null}
      </main>
    </div>
  );
}
