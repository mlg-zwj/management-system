"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { CheckCircle2, Plus, X } from "lucide-react";
import type {
  InteractionRequest,
  InteractionState,
  InteractionSubmission,
} from "@/components/AiRichMessage";
import { agentProxyPath } from "@/lib/apiTransport";

type LaunchNode = Record<string, unknown>;
type LaunchRenderNode = { node: LaunchNode; terminal?: boolean };
type CandidateUser = {
  label: string;
  value: string;
  roleName?: string;
  deptName?: string;
  postNames: string[];
};
type PickerFilters = Record<string, { deptName: string; postName: string }>;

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
    value: "repair_model",
    label: "修模",
    description: "设计主管 -> 总经理 -> 采购主管",
  },
  {
    value: "change_model",
    label: "改模",
    description: "设计主管 -> 总经理 -> 采购主管",
  },
] as const;

const DESIGN_ORDER_PROCESS_CODES: Record<(typeof DESIGN_ORDER_TYPES)[number]["value"], string> = {
  new_model: "design_new_model_approval",
  repair_model: "design_modify_model_approval",
  change_model: "design_modify_model_approval",
};

type DesignApprovalBusinessType = (typeof DESIGN_ORDER_TYPES)[number]["value"];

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

function textList(value: unknown) {
  return Array.isArray(value)
    ? value.map((item) => text(item)).filter(Boolean)
    : text(value)
      ? [text(value)]
      : [];
}

function uniqueTexts(values: string[]) {
  return Array.from(new Set(values.map((item) => item.trim()).filter(Boolean)));
}

function unwrapConfig(value: unknown): Record<string, unknown> | null {
  let current = record(value);
  for (let index = 0; index < 3 && current; index += 1) {
    if (record(current.process) || Array.isArray(current.nodes) || record(current.byDesignOrderType)) {
      return current;
    }
    current = record(current.data);
  }
  return current;
}

function normalizeConfigMap(source: Record<string, unknown> | null): Record<string, unknown> {
  const result: Record<string, unknown> = {};
  if (!source) {
    return result;
  }
  Object.entries(source).forEach(([key, value]) => {
    const config = unwrapConfig(value);
    if (!config) {
      return;
    }
    result[key] = config;
    const process = record(config.process);
    const processCode = text(process?.processCode ?? process?.process_code);
    if (processCode === "design_new_model_approval") {
      result.new_model = config;
    }
    if (processCode === "design_modify_model_approval") {
      result.repair_other = config;
    }
  });
  return result;
}

function launchConfigs(interaction: InteractionRequest) {
  const values = record(interaction.values) ?? {};
  const nested = normalizeConfigMap(record(values.launchConfigs));
  if (nested && Object.keys(nested).length > 0) {
    return nested;
  }
  const config = unwrapConfig(values.launchConfig);
  const byType = normalizeConfigMap(record(config?.byDesignOrderType));
  if (byType && Object.keys(byType).length > 0) {
    return byType;
  }
  return config ? { new_model: config } : {};
}

function initialBusinessType(interaction: InteractionRequest): DesignApprovalBusinessType {
  const values = record(interaction.values) ?? {};
  const subType = text(values.designOrderSubType ?? values.design_order_sub_type);
  if (subType === "repair_model" || subType === "change_model") {
    return subType;
  }
  return text(values.designOrderType ?? values.design_order_type) === "repair_other" ? "repair_model" : "new_model";
}

function erpDesignOrderType(value: DesignApprovalBusinessType) {
  return value === "new_model" ? "new_model" : "repair_other";
}

function erpDesignOrderSubType(value: DesignApprovalBusinessType) {
  return value === "new_model" ? "" : value;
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

function selectionMode(node: LaunchNode) {
  return text(node.selectionMode ?? node.selection_mode, "role_auto");
}

function allowSubmitterOverride(node: LaunchNode) {
  return node.allowSubmitterOverride === true || node.allow_submitter_override === true;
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
      deptName: text(user.deptName ?? user.dept_name),
      postNames: textList(user.postNames ?? user.post_names),
    });
  };
  records(node.candidateUsers ?? node.candidate_users).forEach((user) => add(user));
  records(node.roles).forEach((role) => {
    const roleName = text(role.roleName ?? role.role_name);
    records(role.candidateUsers ?? role.candidate_users).forEach((user) => add(user, roleName));
  });
  return users;
}

function nodeCanSelectUser(node: LaunchNode) {
  const hasCandidates = candidateUsers(node).length > 0;
  return (
    selectionMode(node) === "role_user_select" ||
    ((allowSubmitterOverride(node) || approverType(node) === "role") && hasCandidates)
  );
}

function nodeRequiresUser(node: LaunchNode) {
  return selectionMode(node) === "role_user_select";
}

function selectedUserName(node: LaunchNode, userId: string) {
  return candidateUsers(node).find((item) => item.value === userId)?.label ?? userId;
}

function userMetaText(user?: CandidateUser) {
  if (!user) {
    return "";
  }
  return uniqueTexts([user.deptName ?? "", ...user.postNames, user.roleName ?? ""]).join(" / ");
}

function renderNodes(nodes: LaunchNode[]): LaunchRenderNode[] {
  if (nodes.length === 0) {
    return [];
  }
  return [
    ...nodes.map((node) => ({ node })),
    {
      terminal: true,
      node: {
        nodeCode: "END",
        nodeName: "结束",
        nodeType: "end",
      },
    },
  ];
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
  const [designOrderType, setDesignOrderType] = useState<DesignApprovalBusinessType>(() => initialBusinessType(interaction));
  const [approverValues, setApproverValues] = useState<Record<string, string>>({});
  const [openPickerNode, setOpenPickerNode] = useState("");
  const [pickerFilters, setPickerFilters] = useState<PickerFilters>({});
  const [fetchedConfigs, setFetchedConfigs] = useState<Record<string, unknown>>({});
  const [loadingConfig, setLoadingConfig] = useState(false);
  const configRequestRef = useRef("");
  const [remark, setRemark] = useState("");
  const [error, setError] = useState("");
  const configs = useMemo(() => launchConfigs(interaction), [interaction]);
  const mergedConfigs = useMemo(() => ({ ...configs, ...fetchedConfigs }), [configs, fetchedConfigs]);
  const currentConfig = record(mergedConfigs[erpDesignOrderType(designOrderType)]);
  const currentNodes = useMemo(() => approvalNodes(currentConfig), [currentConfig]);
  const currentRenderNodes = useMemo(() => renderNodes(currentNodes), [currentNodes]);
  const selectedType = DESIGN_ORDER_TYPES.find((item) => item.value === designOrderType) ?? DESIGN_ORDER_TYPES[0];

  useEffect(() => {
    if (!open || currentNodes.length > 0) {
      return;
    }
    const processCode = DESIGN_ORDER_PROCESS_CODES[designOrderType];
    const requestKey = `${designOrderType}:${processCode}`;
    if (configRequestRef.current === requestKey) {
      return;
    }
    configRequestRef.current = requestKey;
    setLoadingConfig(true);
    fetch(agentProxyPath(`/workflow/process/${processCode}/launchConfig`), {
      headers: { accept: "application/json" },
    })
      .then(async (response) => {
        if (!response.ok) {
          throw new Error(await response.text());
        }
        return response.json() as Promise<unknown>;
      })
      .then((payload) => {
        if (configRequestRef.current !== requestKey) {
          return;
        }
        const config = unwrapConfig(payload);
        if (config) {
      setFetchedConfigs((current) => ({ ...current, [erpDesignOrderType(designOrderType)]: config }));
        }
      })
      .catch((fetchError: unknown) => {
        if (configRequestRef.current === requestKey) {
          setError(fetchError instanceof Error ? fetchError.message : "审批流程配置读取失败");
        }
      })
      .finally(() => {
        if (configRequestRef.current === requestKey) {
          configRequestRef.current = "";
          setLoadingConfig(false);
        }
      });
  }, [currentNodes.length, designOrderType, open]);

  if (submitted) {
    return null;
  }

  function updateType(nextType: DesignApprovalBusinessType) {
    setDesignOrderType(nextType);
    setApproverValues({});
    setOpenPickerNode("");
    setPickerFilters({});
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
      .filter(nodeCanSelectUser)
      .map((node) => ({
        nodeCode: nodeCode(node),
        userIds: [Number(approverValues[nodeCode(node)])].filter(Number.isFinite),
        roleIds: [],
      }))
      .filter((item) => item.nodeCode && item.userIds.length > 0);
    const selectedApprovers = currentNodes
      .map((node) => {
        const code = nodeCode(node);
        const selectedUserId = approverValues[code] ?? "";
        const selectedUser = candidateUsers(node).find((user) => user.value === selectedUserId);
        return {
          nodeCode: code,
          nodeName: nodeName(node),
          userIds: [Number(selectedUserId)].filter(Number.isFinite),
          userNames: selectedUser ? [selectedUser.label] : [],
        };
      })
      .filter((item) => item.nodeCode && item.userIds.length > 0);
    onSubmit?.({
      interaction,
      value: null,
      values: {
        ...(interaction.values ?? {}),
        accepted: true,
        designOrderType: erpDesignOrderType(designOrderType),
        designOrderSubType: erpDesignOrderSubType(designOrderType),
        remark,
        approverOverrides,
        selectedApprovers,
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
                      currentRenderNodes.map(({ node, terminal }) => {
                        const code = nodeCode(node);
                        const users = candidateUsers(node);
                        const isDeptHead = approverType(node) === "dept_head";
                        const selectable = nodeCanSelectUser(node);
                        const autoText = isDeptHead ? "按发起人所属部门主管自动解析" : "按流程角色自动匹配";
                        const selectHelp = isDeptHead
                          ? "不选则自动匹配部门主管，也可以指定本节点审批人"
                          : "请选择本节点审批人";
                        const selectedUserId = approverValues[code] ?? "";
                        const selectedName = selectedUserId ? selectedUserName(node, selectedUserId) : "";
                        const selectedUser = users.find((user) => user.value === selectedUserId);
                        const pickerOpen = openPickerNode === code;
                        const filters = pickerFilters[code] ?? { deptName: "", postName: "" };
                        const deptOptions = uniqueTexts(users.map((user) => user.deptName ?? ""));
                        const postOptions = uniqueTexts(users.flatMap((user) => user.postNames));
                        const visibleUsers = users.filter((user) => {
                          const deptMatched = !filters.deptName || user.deptName === filters.deptName;
                          const postMatched = !filters.postName || user.postNames.includes(filters.postName);
                          return deptMatched && postMatched;
                        });
                        return (
                          <div
                            className="design-approval-launch-node"
                            data-terminal={terminal ? "true" : "false"}
                            key={code || nodeName(node)}
                          >
                            <span className="design-approval-launch-dot" />
                            <div className="design-approval-launch-node-main">
                              <strong>{nodeName(node)}</strong>
                              {terminal ? (
                                <span className="design-approval-launch-auto">
                                  <CheckCircle2 size={14} />
                                  流程结束
                                </span>
                              ) : (
                                <small>
                                  {selectable ? selectHelp : autoText}
                                </small>
                              )}
                              {!terminal && selectable ? (
                                <div className="design-approval-people-picker">
                                  {selectedName ? (
                                    <div className="design-approval-selected-person">
                                      <span>{selectedName.slice(0, 2)}</span>
                                      <div>
                                        <strong>{selectedName}</strong>
                                        <small>{userMetaText(selectedUser) || nodeName(node)}</small>
                                      </div>
                                      <button
                                        disabled={disabled}
                                        type="button"
                                        onClick={() => setOpenPickerNode(pickerOpen ? "" : code)}
                                      >
                                        更换
                                      </button>
                                    </div>
                                  ) : (
                                    <button
                                      className="design-approval-add-person"
                                      disabled={disabled || users.length === 0}
                                      type="button"
                                      onClick={() => setOpenPickerNode(pickerOpen ? "" : code)}
                                    >
                                      <Plus size={14} />
                                      添加人员
                                    </button>
                                  )}
                                  {pickerOpen ? (
                                    <div className="design-approval-people-menu">
                                      <div className="design-approval-people-filters">
                                        <select
                                          aria-label="按部门筛选"
                                          value={filters.deptName}
                                          onChange={(event) =>
                                            setPickerFilters((current) => ({
                                              ...current,
                                              [code]: { ...filters, deptName: event.target.value },
                                            }))
                                          }
                                        >
                                          <option value="">全部部门</option>
                                          {deptOptions.map((deptName) => (
                                            <option key={deptName} value={deptName}>
                                              {deptName}
                                            </option>
                                          ))}
                                        </select>
                                        <select
                                          aria-label="按岗位筛选"
                                          value={filters.postName}
                                          onChange={(event) =>
                                            setPickerFilters((current) => ({
                                              ...current,
                                              [code]: { ...filters, postName: event.target.value },
                                            }))
                                          }
                                        >
                                          <option value="">全部岗位</option>
                                          {postOptions.map((postName) => (
                                            <option key={postName} value={postName}>
                                              {postName}
                                            </option>
                                          ))}
                                        </select>
                                      </div>
                                      {visibleUsers.map((user) => (
                                        <button
                                          data-active={selectedUserId === user.value ? "true" : "false"}
                                          key={user.value}
                                          type="button"
                                          onClick={() => {
                                            setApproverValues((current) => ({ ...current, [code]: user.value }));
                                            setOpenPickerNode("");
                                            setError("");
                                          }}
                                        >
                                          <span>{user.label.slice(0, 2)}</span>
                                          <div>
                                            <strong>{user.label}</strong>
                                            <small>{userMetaText(user) || nodeName(node)}</small>
                                          </div>
                                        </button>
                                      ))}
                                      {visibleUsers.length === 0 ? (
                                        <p className="design-approval-people-empty">当前筛选下暂无人员</p>
                                      ) : null}
                                    </div>
                                  ) : null}
                                </div>
                              ) : !terminal ? (
                                <span className="design-approval-launch-auto">
                                  <CheckCircle2 size={14} />
                                  自动匹配
                                </span>
                              ) : null}
                              {!terminal && selectable && users.length === 0 ? <em>暂无可选人员，请检查流程角色配置。</em> : null}
                            </div>
                          </div>
                        );
                      })
                    ) : (
                      <p className="approval-drawer-empty">
                        {loadingConfig ? "正在读取审批节点..." : "暂未读取到审批节点，请检查流程定义。"}
                      </p>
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
