"use client";

import { useMemo, useState } from "react";
import { createPortal } from "react-dom";
import { CheckCircle2, X } from "lucide-react";
import type {
  InteractionRequest,
  InteractionState,
  InteractionSubmission,
} from "@/components/AiRichMessage";

type LaunchNode = Record<string, unknown>;
type CandidateUser = {
  label: string;
  value: string;
  roleName?: string;
};

type DesignApprovalLaunchDrawerProps = {
  interaction: InteractionRequest;
  state?: InteractionState;
  onSubmit?: (submission: InteractionSubmission) => void;
};

const DESIGN_ORDER_TYPES = [
  {
    value: "new_model",
    label: "新模",
    description: "设计主管 -> 采购主管",
  },
  {
    value: "repair_other",
    label: "修改模",
    description: "设计主管 -> 总经理 -> 采购主管",
  },
] as const;

function record(value: unknown): Record<string, unknown> | null {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : null;
}

function records(value: unknown): Record<string, unknown>[] {
  return Array.isArray(value) ? value.filter((item): item is Record<string, unknown> => Boolean(record(item))) : [];
}

function text(value: unknown, fallback = "") {
  if (value === null || value === undefined) {
    return fallback;
  }
  const result = String(value).trim();
  return result || fallback;
}

function numericText(value: unknown) {
  const result = text(value);
  return /^\d+$/.test(result) ? result : "";
}

function launchConfigs(interaction: InteractionRequest) {
  const values = record(interaction.values) ?? {};
  const nested = record(values.launchConfigs);
  if (nested && Object.keys(nested).length > 0) {
    return nested;
  }
  const config = record(values.launchConfig);
  const byType = record(config?.byDesignOrderType);
  if (byType && Object.keys(byType).length > 0) {
    return byType;
  }
  return config ? { new_model: config } : {};
}

function processName(config: Record<string, unknown> | null, fallback: string) {
  const process = record(config?.process);
  return text(process?.processName ?? process?.process_name, fallback);
}

function nodeCode(node: LaunchNode) {
  return text(node.nodeCode ?? node.node_code);
}

function nodeName(node: LaunchNode) {
  return text(node.nodeName ?? node.node_name, "审批节点");
}

function nodeType(node: LaunchNode) {
  return text(node.nodeType ?? node.node_type);
}

function approverType(node: LaunchNode) {
  return text(node.approverType ?? node.approver_type);
}

function nodeOrder(node: LaunchNode, index: number) {
  const raw = Number(node.nodeOrder ?? node.node_order);
  return Number.isFinite(raw) ? raw : index;
}

function approvalNodes(config: Record<string, unknown> | null) {
  return records(config?.nodes)
    .map((node, index) => ({ node, index }))
    .filter(({ node }) => nodeType(node) === "approval")
    .sort((a, b) => nodeOrder(a.node, a.index) - nodeOrder(b.node, b.index))
    .map(({ node }) => node);
}

function candidateUsers(node: LaunchNode): CandidateUser[] {
  const users: CandidateUser[] = [];
  const seen = new Set<string>();
  const add = (user: Record<string, unknown>, roleName?: string) => {
    const userId = numericText(user.userId ?? user.user_id);
    if (!userId || seen.has(userId)) {
      return;
    }
    seen.add(userId);
    users.push({
      value: userId,
      label: text(user.nickName ?? user.nick_name ?? user.userName ?? user.user_name, userId),
      roleName: text(roleName ?? user.roleName ?? user.role_name),
    });
  };
  records(node.candidateUsers ?? node.candidate_users).forEach((user) => add(user));
  records(node.roles).forEach((role) => {
    const roleName = text(role.roleName ?? role.role_name);
    records(role.candidateUsers ?? role.candidate_users).forEach((user) => add(user, roleName));
  });
  return users;
}

function nodeRequiresUser(node: LaunchNode) {
  return ["role", "user"].includes(approverType(node));
}

function selectedUserName(node: LaunchNode, userId: string) {
  return candidateUsers(node).find((item) => item.value === userId)?.label ?? userId;
}

export function DesignApprovalLaunchDrawer({
  interaction,
  state,
  onSubmit,
}: DesignApprovalLaunchDrawerProps) {
  const submitted = state?.submitted === true;
  const submitting = state?.submitting === true;
  const disabled = submitted || submitting;
  const [open, setOpen] = useState(false);
  const [designOrderType, setDesignOrderType] = useState<"new_model" | "repair_other">("new_model");
  const [approverValues, setApproverValues] = useState<Record<string, string>>({});
  const [remark, setRemark] = useState("");
  const [error, setError] = useState("");
  const configs = useMemo(() => launchConfigs(interaction), [interaction]);
  const currentConfig = record(configs[designOrderType]);
  const currentNodes = useMemo(() => approvalNodes(currentConfig), [currentConfig]);
  const selectedType = DESIGN_ORDER_TYPES.find((item) => item.value === designOrderType) ?? DESIGN_ORDER_TYPES[0];

  if (submitted) {
    return null;
  }

  function updateType(nextType: "new_model" | "repair_other") {
    setDesignOrderType(nextType);
    setApproverValues({});
    setError("");
  }

  function submit() {
    if (disabled) {
      return;
    }
    const missing = currentNodes.find((node) => nodeRequiresUser(node) && !approverValues[nodeCode(node)]);
    if (missing) {
      setError(`请先选择${nodeName(missing)}人员`);
      return;
    }
    const approverOverrides = currentNodes
      .filter(nodeRequiresUser)
      .map((node) => ({
        nodeCode: nodeCode(node),
        userIds: [Number(approverValues[nodeCode(node)])].filter(Number.isFinite),
        roleIds: [],
      }))
      .filter((item) => item.nodeCode && item.userIds.length > 0);
    onSubmit?.({
      interaction,
      value: null,
      values: {
        ...(interaction.values ?? {}),
        accepted: true,
        designOrderType,
        remark,
        approverOverrides,
      },
      option: null,
    });
  }

  return (
    <>
      <div className="design-approval-launch-card">
        <div>
          <strong>{interaction.title ?? "提交设计审批"}</strong>
          <span>{interaction.message ?? "请选择业务类型并配置审批人员。"}</span>
        </div>
        <button disabled={disabled} type="button" onClick={() => setOpen(true)}>
          {submitting ? "提交中..." : "配置审批流"}
        </button>
      </div>
      {open
        ? createPortal(
            <aside aria-label="提交设计审批" className="design-approval-launch-drawer">
              <div className="design-approval-launch-backdrop" onClick={() => setOpen(false)} />
              <section className="design-approval-launch-panel">
                <header className="approval-tool-header">
                  <div>
                    <span>设计上传</span>
                    <h2>提交设计审批</h2>
                    <p>先选择新模或修改模，再为角色审批节点添加人员。</p>
                  </div>
                  <button aria-label="关闭" type="button" onClick={() => setOpen(false)}>
                    <X size={18} />
                  </button>
                </header>

                <section className="design-approval-launch-type">
                  {DESIGN_ORDER_TYPES.map((item) => (
                    <button
                      data-active={designOrderType === item.value ? "true" : "false"}
                      key={item.value}
                      type="button"
                      onClick={() => updateType(item.value)}
                    >
                      <strong>{item.label}</strong>
                      <span>{item.description}</span>
                    </button>
                  ))}
                </section>

                <section className="approval-drawer-card">
                  <div className="approval-drawer-card-heading">
                    <strong>{processName(currentConfig, selectedType.label + "审批")}</strong>
                    <span>{selectedType.description}</span>
                  </div>
                  <div className="design-approval-launch-flow">
                    {currentNodes.length > 0 ? (
                      currentNodes.map((node) => {
                        const code = nodeCode(node);
                        const users = candidateUsers(node);
                        const isDeptHead = approverType(node) === "dept_head";
                        const required = nodeRequiresUser(node);
                        return (
                          <div className="design-approval-launch-node" key={code || nodeName(node)}>
                            <span className="design-approval-launch-dot" />
                            <div className="design-approval-launch-node-main">
                              <strong>{nodeName(node)}</strong>
                              <small>
                                {isDeptHead ? "按发起人所属部门主管自动解析" : "请选择本节点审批人"}
                              </small>
                              {required ? (
                                <select
                                  disabled={disabled || users.length === 0}
                                  value={approverValues[code] ?? ""}
                                  onChange={(event) => {
                                    setApproverValues((current) => ({ ...current, [code]: event.target.value }));
                                    setError("");
                                  }}
                                >
                                  <option value="">添加审批人员</option>
                                  {users.map((user) => (
                                    <option key={user.value} value={user.value}>
                                      {user.label}{user.roleName ? `（${user.roleName}）` : ""}
                                    </option>
                                  ))}
                                </select>
                              ) : (
                                <span className="design-approval-launch-auto">
                                  <CheckCircle2 size={14} />
                                  自动匹配
                                </span>
                              )}
                              {required && approverValues[code] ? (
                                <em>已选择 {selectedUserName(node, approverValues[code])}</em>
                              ) : null}
                              {required && users.length === 0 ? <em>暂无可选人员，请检查流程角色配置。</em> : null}
                            </div>
                          </div>
                        );
                      })
                    ) : (
                      <p className="approval-drawer-empty">暂未读取到审批节点，请检查流程定义。</p>
                    )}
                  </div>
                </section>

                <label className="approval-drawer-comment">
                  <span>审批说明</span>
                  <textarea
                    disabled={disabled}
                    placeholder="填写设计上传说明，提交后同步到审批记录"
                    value={remark}
                    onChange={(event) => setRemark(event.target.value)}
                  />
                </label>
                {error ? <div className="approval-tool-error">{error}</div> : null}

                <footer className="approval-drawer-actions">
                  <div className="approval-drawer-action-buttons">
                    <button className="approval-drawer-reject" disabled={disabled} type="button" onClick={() => setOpen(false)}>
                      取消
                    </button>
                    <button className="approval-drawer-approve" disabled={disabled || currentNodes.length === 0} type="button" onClick={submit}>
                      {submitting ? "提交中..." : "提交设计审批"}
                    </button>
                  </div>
                </footer>
              </section>
            </aside>,
            document.body,
          )
        : null}
    </>
  );
}
