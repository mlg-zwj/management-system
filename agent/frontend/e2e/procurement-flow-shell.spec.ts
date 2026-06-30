import { once } from "node:events";
import http, { type IncomingMessage, type ServerResponse } from "node:http";
import { expect, test } from "@playwright/test";

type StandardEvent = {
  type: string;
  seq: number;
  layer: "frontend" | "api" | "agent" | "llm" | "infra";
  trace_id: string | null;
  session_id: string;
  error_code: string | null;
  payload: Record<string, unknown>;
};

type SessionFixture = {
  session_id: string;
  user_id: string;
  title: string;
  state: Record<string, unknown>;
};

const API_PORT = Number(process.env.PLAYWRIGHT_API_PORT ?? "19180");

class ProcurementMockApi {
  private readonly sessions = new Map<string, SessionFixture>();
  private readonly events = new Map<string, StandardEvent[]>();
  private readonly streams = new Map<string, Set<ServerResponse>>();
  private server: http.Server | null = null;
  private nextSeq = 1;
  uploadBodies: string[] = [];
  sessionBodies: Record<string, unknown>[] = [];
  moldZipUploadSessionIds: string[] = [];
  messageBodies: Record<string, unknown>[] = [];
  approvalActions: Record<string, unknown>[] = [];
  buyerTaskPublishBodies: Record<string, unknown>[] = [];
  purchaseOrders: Record<string, unknown>[] = [];

  setSession(session: SessionFixture) {
    this.sessions.set(session.session_id, session);
    this.events.set(session.session_id, []);
  }

  async start() {
    this.server = http.createServer((request, response) => {
      void this.handle(request, response);
    });
    this.server.listen(API_PORT, "127.0.0.1");
    await once(this.server, "listening");
  }

  async stop() {
    for (const clients of this.streams.values()) {
      for (const response of clients) {
        response.end();
      }
    }
    this.streams.clear();
    if (!this.server) {
      return;
    }
    const server = this.server;
    this.server = null;
    server.close();
    await once(server, "close");
  }

  private async handle(request: IncomingMessage, response: ServerResponse) {
    const url = new URL(request.url ?? "/", `http://127.0.0.1:${API_PORT}`);
    this.addCorsHeaders(response);
    if (request.method === "OPTIONS") {
      response.writeHead(204);
      response.end();
      return;
    }

    const sessionId = this.sessionIdFromPath(url.pathname);
    if (request.method === "GET" && url.pathname === "/api/auth/erp-context") {
      this.json(response, {
        scopeType: "buyer",
        userId: "erp-user-e2e",
        userName: "erp-user-e2e",
        nickName: "ERP用户",
        roleKeys: ["purchase_user"],
        permissions: ["procurement:buyer:task"],
        partnerId: null,
        partnerName: null,
        dept: {},
        site: {},
        displayRole: "buyer",
        availableRoleResidents: [
          {
            key: "purchase_user",
            label: "采购人员",
            title: "采购人员常驻会话",
            matchedRoleKeys: ["purchase_user"],
            matchedPermissions: [],
            source: "e2e",
            isPrimary: true,
            capabilities: { buyerTasks: true, workbenchLayout: "buyer_task_board" },
            allowedSkills: [],
            proactiveTopics: [],
          },
        ],
      });
      return;
    }

    if (request.method === "POST" && url.pathname === "/api/sessions") {
      const body = await this.readJson(request);
      this.sessionBodies.push(body);
      const sessionId = "created-chat-e2e";
      const roleContextKey = typeof body.roleContextKey === "string" ? body.roleContextKey : "";
      const session = sessionFixture(sessionId, roleContextKey || "purchase_user", {
        title: body.title,
        sessionKind: "chat",
        roleContextKey,
        roleContextLabel: body.roleContextLabel,
        roleContextTitle: body.roleContextTitle,
        messages: [],
      });
      session.title = typeof body.title === "string" ? body.title : "新对话";
      this.setSession(session);
      this.json(response, session);
      return;
    }

    if (request.method === "GET" && url.pathname.startsWith("/api/sessions/role-resident/")) {
      const roleKey = decodeURIComponent(url.pathname.split("/").pop() ?? "");
      this.json(response, this.ensureRoleResidentSession(roleKey));
      return;
    }

    if (request.method === "GET" && sessionId && url.pathname === `/api/sessions/${sessionId}`) {
      this.json(response, this.sessions.get(sessionId) ?? null, this.sessions.has(sessionId) ? 200 : 404);
      return;
    }

    if (request.method === "GET" && url.pathname.startsWith("/api/sessions/sidebar-summaries/")) {
      const roleKey = decodeURIComponent(url.pathname.split("/").pop() ?? "");
      this.json(response, this.sidebarSummaries(roleKey));
      return;
    }

    if (request.method === "GET" && url.pathname.startsWith("/api/sessions/role-queue/")) {
      const roleKey = decodeURIComponent(url.pathname.split("/").pop() ?? "");
      this.json(response, {
        roleKey,
        label: roleKey,
        pendingCount: normalizedPurchaseRole(roleKey) ? 1 : 0,
        hasPending: normalizedPurchaseRole(roleKey),
        items: normalizedPurchaseRole(roleKey)
          ? [{ id: "purchase-user-task-e2e", kind: "buyer_procurement_task", title: "待拆单：PR-E2E-STAFF" }]
          : [],
      });
      return;
    }

    if (request.method === "GET" && sessionId && url.pathname === `/api/sessions/${sessionId}/events/snapshot`) {
      this.json(response, this.events.get(sessionId) ?? []);
      return;
    }

    if (request.method === "GET" && sessionId && url.pathname === `/api/sessions/${sessionId}/events`) {
      this.streamEvents(request, response, sessionId, Number(url.searchParams.get("last_seq") ?? "0"));
      return;
    }

    if (request.method === "POST" && sessionId && url.pathname === `/api/sessions/${sessionId}/messages`) {
      const body = await this.readJson(request);
      this.messageBodies.push(body);
      const content = typeof body.content === "string" ? body.content : "";
      this.publish(sessionId, "message.user.created", { role: "user", content });
      this.publish(sessionId, "message.assistant.created", {
        role: "assistant",
        content: `已收到：${content}`,
      });
      this.json(response, this.agentResponse(sessionId, "message.sent"));
      return;
    }

    if (request.method === "POST" && sessionId && url.pathname === `/api/sessions/${sessionId}/procurement/approval/bootstrap`) {
      this.publishList(sessionId);
      this.json(response, this.agentResponse(sessionId, "approval.bootstrap"));
      return;
    }

    if (request.method === "POST" && sessionId && url.pathname === `/api/sessions/${sessionId}/procurement/approval/detail`) {
      const body = await this.readJson(request);
      this.publishApprovalDetail(sessionId, body);
      this.json(response, this.agentResponse(sessionId, "approval.detail"));
      return;
    }

    if (request.method === "POST" && sessionId && url.pathname === `/api/sessions/${sessionId}/procurement/approval/action`) {
      const body = await this.readJson(request);
      this.approvalActions.push(body);
      this.removeCurrentApprovalRow(sessionId, body);
      this.json(response, this.agentResponse(sessionId, "approval.action"));
      return;
    }

    if (request.method === "POST" && sessionId && url.pathname === `/api/sessions/${sessionId}/procurement/design-upload/parse`) {
      this.uploadBodies.push((await this.readBody(request)).toString("utf8"));
      this.json(response, this.agentResponse(sessionId, "design-upload.parse"));
      return;
    }

    if (request.method === "POST" && sessionId && url.pathname === `/api/sessions/${sessionId}/production/mold-zip/import`) {
      await this.readBody(request);
      this.moldZipUploadSessionIds.push(sessionId);
      this.json(response, {
        taskId: "mold-zip-task-e2e",
        status: "pending",
        currentStage: "pending",
        zipFileName: "M250238-P4.zip",
      });
      return;
    }

    if (request.method === "GET" && sessionId && url.pathname === `/api/sessions/${sessionId}/production/work-orders/candidates`) {
      this.json(response, {
        data: [
          {
            partId: 101,
            projectNo: "M250238",
            moldId: 201,
            moldNo: "M250238-P4",
            partNo: "P4-001",
            partName: "下模板",
            partQuantity: 1,
            remainingQuantity: 1,
            processName: "CNC",
            operationCount: 3,
            bomVersion: "BOM-1",
            bomCount: 8,
            shortageItemCount: 0,
            ncProgramStatus: "ready",
            ncProgramStatusLabel: "已就绪",
            selectable: true,
            blockReason: "",
            simulatedPlanQuantity: 1,
          },
          {
            partId: 102,
            projectNo: "M250238",
            moldId: 201,
            moldNo: "M250238-P4",
            partNo: "P4-002",
            partName: "上模板",
            partQuantity: 1,
            remainingQuantity: 1,
            processName: "CNC",
            operationCount: 2,
            bomVersion: "BOM-1",
            bomCount: 5,
            shortageItemCount: 0,
            ncProgramStatus: "ready",
            ncProgramStatusLabel: "已就绪",
            selectable: true,
            blockReason: "",
            simulatedPlanQuantity: 1,
          },
          {
            partId: 103,
            projectNo: "M250238",
            moldId: 201,
            moldNo: "M250238-P4",
            partNo: "P4-003",
            partName: "冲头",
            partQuantity: 1,
            remainingQuantity: 1,
            processName: "磨床",
            operationCount: 1,
            bomVersion: "BOM-1",
            bomCount: 2,
            shortageItemCount: 0,
            ncProgramStatus: "ready",
            ncProgramStatusLabel: "已就绪",
            selectable: true,
            blockReason: "",
            simulatedPlanQuantity: 1,
          },
        ],
      });
      return;
    }

    if (request.method === "POST" && sessionId && url.pathname === `/api/sessions/${sessionId}/production/work-orders/generate`) {
      await this.readJson(request);
      this.json(response, {
        generatedWorkOrderCount: 3,
        skippedPartCount: 0,
        generatedDetails: [
          { orderNo: "WO202606230001", partNo: "P4-001", partName: "下模板", moldNo: "M250238-P4", planQuantity: 1 },
          { orderNo: "WO202606230002", partNo: "P4-002", partName: "上模板", moldNo: "M250238-P4", planQuantity: 1 },
          { orderNo: "WO202606230003", partNo: "P4-003", partName: "冲头", moldNo: "M250238-P4", planQuantity: 1 },
        ],
      });
      return;
    }

    if (request.method === "GET" && url.pathname === "/api/procurement/buyer-tasks/receive-sites") {
      this.json(response, [
        {
          receiveSiteId: 2,
          receiveSiteName: "江苏",
          receiveSiteType: "factory",
          receiveAddressSnapshot: "江苏工厂",
        },
        {
          receiveSiteId: 1,
          receiveSiteName: "青岛",
          receiveSiteType: "factory",
          receiveAddressSnapshot: "青岛工厂",
        },
      ]);
      return;
    }

    if (request.method === "GET" && url.pathname === "/api/procurement/purchase-orders") {
      this.json(response, this.purchaseOrders);
      return;
    }

    if (
      request.method === "POST" &&
      (url.pathname.includes("/procurement/buyer-tasks/") || url.pathname.includes("/procurement/split-requests/"))
    ) {
      if (url.pathname.endsWith("/publish-inquiry")) {
        this.buyerTaskPublishBodies.push(await this.readJson(request));
      }
      const quoteOrder = {
        id: "order-e2e",
        orderNo: "PG-E2E-001",
        status: "published",
        businessStage: "quote",
        payload: { requiresPrice: true },
      };
      const assignment = {
        id: "supplier-assignment-e2e",
        supplierName: "供应商A",
        status: "pending",
        payload: { dispatchId: 701, requiresPrice: true },
      };
      this.json(response, {
        task: { id: "buyer-task-e2e", status: "route_resolved" },
        orders: [quoteOrder],
        assignments: [assignment],
        erpSplit: {
          requestId: 362,
          requestNo: "PR-E2E-PURCHASE",
          groupCount: 1,
          groups: [{ groupId: 501, groupNo: "PG-E2E-001" }],
        },
        routePreviews: [
          {
            groupId: 501,
            groupNo: "PG-E2E-001",
            routeStatus: "inquiry_required",
            priceStatus: "unpriced",
            shouldDispatchQuote: true,
            routeReason: "候选供应商没有可用价格，需要先发起询价",
            candidateSuppliers: [{ supplierId: 101, supplierCode: "S001", supplierName: "供应商A" }],
          },
        ],
        routeActions: [
          {
            groupId: 501,
            groupNo: "PG-E2E-001",
            action: "dispatch_quote",
            status: "routed",
            message: "ERP 已发布询价，Agent 已生成供应商报价待办投影。",
            projection: { orders: [quoteOrder], assignments: [assignment] },
          },
        ],
      });
      return;
    }

    this.json(response, { detail: `Unhandled mock route: ${request.method} ${url.pathname}` }, 404);
  }

  private addCorsHeaders(response: ServerResponse) {
    response.setHeader("access-control-allow-origin", "*");
    response.setHeader("access-control-allow-methods", "GET,POST,PUT,PATCH,DELETE,OPTIONS");
    response.setHeader("access-control-allow-headers", "authorization,content-type,x-procurement-token,x-trace-id");
  }

  private sessionIdFromPath(pathname: string) {
    const match = pathname.match(/^\/api\/sessions\/([^/]+)/);
    return match?.[1] ? decodeURIComponent(match[1]) : "";
  }

  private streamEvents(request: IncomingMessage, response: ServerResponse, sessionId: string, lastSeq: number) {
    response.writeHead(200, {
      "content-type": "text/event-stream",
      "cache-control": "no-cache",
      connection: "keep-alive",
      "access-control-allow-origin": "*",
    });
    for (const event of this.events.get(sessionId) ?? []) {
      if (event.seq > lastSeq) {
        response.write(`data: ${JSON.stringify(event)}\n\n`);
      }
    }
    const clients = this.streams.get(sessionId) ?? new Set<ServerResponse>();
    clients.add(response);
    this.streams.set(sessionId, clients);
    request.on("close", () => {
      clients.delete(response);
    });
  }

  private publish(sessionId: string, type: string, payload: Record<string, unknown>) {
    const event: StandardEvent = {
      type,
      seq: this.nextSeq++,
      layer: "agent",
      trace_id: null,
      session_id: sessionId,
      error_code: null,
      payload,
    };
    const history = this.events.get(sessionId) ?? [];
    history.push(event);
    this.events.set(sessionId, history);
    for (const response of this.streams.get(sessionId) ?? []) {
      response.write(`data: ${JSON.stringify(event)}\n\n`);
    }
  }

  private sidebarSummaries(roleKey: string) {
    const normalized = roleKey.trim().toLowerCase();
    return [...this.sessions.values()]
      .filter((session) => this.sidebarSessionVisibleForRole(session, normalized))
      .map((session) => {
        const state = session.state;
        return {
          sessionId: session.session_id,
          title: session.title || "会话",
          roleResidentKey: typeof state.roleResidentKey === "string" ? state.roleResidentKey : null,
          conversationKind: sidebarConversationKind(state),
          hasUnread: Boolean(state.hasUnread || state.unread),
          updatedAt: typeof state.updatedAt === "string" ? state.updatedAt : "2026-06-19T12:00:00.000Z",
        };
      });
  }

  private sidebarSessionVisibleForRole(session: SessionFixture, roleKey: string) {
    const state = session.state;
    const sessionKind = typeof state.sessionKind === "string" ? state.sessionKind : "";
    const sessionRole = typeof state.roleResidentKey === "string" ? state.roleResidentKey : "";
    if (!roleKey) {
      return true;
    }
    if (normalizedPurchaseRole(roleKey) && sessionKind === "buyer_supplier_order") {
      return true;
    }
    if (normalizedPurchaseRole(roleKey) && normalizedPurchaseRole(sessionRole)) {
      return true;
    }
    return sessionRole === roleKey || sessionKind === `${roleKey}_resident`;
  }

  private ensureRoleResidentSession(roleKey: string) {
    const normalized = roleKey.trim().toLowerCase();
    const existing = [...this.sessions.values()].find((session) => {
      const state = session.state;
      return state.roleResidentKey === normalized || state.sessionKind === `${normalized}_resident`;
    });
    if (existing) {
      return existing;
    }
    const session = sessionFixture(`${normalized}-resident-e2e`, normalized, {
      sessionKind: `${normalized}_resident`,
      messages: [],
    });
    this.setSession(session);
    return session;
  }

  private publishList(sessionId: string) {
    const state = this.sessions.get(sessionId)?.state ?? {};
    const profile = approvalProfileForState(state);
    if (!profile) {
      return;
    }
    const key = approvalStateKey(profile);
    this.publish(sessionId, approvalEventType(profile, "list_loaded"), {
      approvalState: state[key] as Record<string, unknown>,
    });
  }

  private publishApprovalDetail(sessionId: string, body: Record<string, unknown>) {
    const state = this.sessions.get(sessionId)?.state ?? {};
    const profile: ApprovalProfile = approvalProfileForState(state) || "design_manager";
    const requestNo = String(body.requestNo ?? this.currentRows(state, profile)[0]?.requestNo ?? "PR-E2E-001");
    const requestId = String(body.requestId ?? this.currentRows(state, profile)[0]?.requestId ?? "262");
    this.publish(sessionId, "message.assistant.created", {
      content: "",
      widgets: [
        {
          id: `approval-detail:${profile}:${requestId}`,
          type: profile === "purchase_manager" ? "procurement.purchase_manager_approval.detail" : "procurement.design_manager_approval.detail",
          title: requestNo,
          subtitle: "当前申请",
          badges: [profile === "purchase_manager" ? "采购主管审批" : "设计主管审批"],
          stats: [{ label: "明细", value: "1" }],
          sections: [
            {
              title: "明细预览",
              rows: [{ name: "下模板", specification: "706L*705W*70T", quantity: 1 }],
            },
          ],
        },
      ],
      interaction: {
        id: `approval-action:${profile}:${requestId}`,
        type: "form",
        actionType: "procurement.approval.action",
        values: {
          requestId,
          requestNo,
          taskId: body.taskId ?? "9001",
          sourceMode: body.sourceMode ?? "design_upload",
          profile,
          rejectSupported: profile === "purchase_manager",
        },
      },
    });
  }

  private removeCurrentApprovalRow(sessionId: string, body: Record<string, unknown>) {
    const session = this.sessions.get(sessionId);
    if (!session) {
      return;
    }
    const profile: ApprovalProfile = approvalProfileForState(session.state) || "design_manager";
    const key = approvalStateKey(profile);
    const approvalState = asRecord(session.state[key]);
    const requestId = String(body.requestId ?? "");
    const rows = getRows(approvalState.rows).filter((row) => String(row.requestId) !== requestId);
    const nextApprovalState = {
      ...approvalState,
      rows,
      total: rows.length,
      status: approvalStatus(profile, "listed"),
    };
    session.state = {
      ...session.state,
      status: approvalStatus(profile, "listed"),
      [key]: nextApprovalState,
    };
    this.sessions.set(sessionId, session);
    this.publish(sessionId, approvalEventType(profile, "submitted"), {
      action: body.action ?? "approve",
      requestId,
      requestNo: body.requestNo ?? "PR-E2E-001",
      approvalState: nextApprovalState,
    });
  }

  private currentRows(state: Record<string, unknown>, profile: ApprovalProfile) {
    return getRows(asRecord(state[approvalStateKey(profile)]).rows);
  }

  private agentResponse(sessionId: string, decision: string) {
    return {
      session_id: sessionId,
      decision,
      assistant_message: "ok",
      status: "ok",
    };
  }

  private json(response: ServerResponse, payload: unknown, status = 200) {
    response.writeHead(status, { "content-type": "application/json" });
    response.end(JSON.stringify(payload));
  }

  private async readJson(request: IncomingMessage): Promise<Record<string, unknown>> {
    const body = (await this.readBody(request)).toString("utf8");
    return body ? (JSON.parse(body) as Record<string, unknown>) : {};
  }

  private readBody(request: IncomingMessage): Promise<Buffer> {
    return new Promise((resolve, reject) => {
      const chunks: Buffer[] = [];
      request.on("data", (chunk: Buffer) => chunks.push(chunk));
      request.on("end", () => resolve(Buffer.concat(chunks)));
      request.on("error", reject);
    });
  }
}

type ApprovalProfile = "design_manager" | "purchase_manager";

function approvalProfileForState(state: Record<string, unknown>): ApprovalProfile | "" {
  const role = String(state.roleResidentKey ?? "").toLowerCase();
  if (role.includes("purchase_manager")) {
    return "purchase_manager";
  }
  if (role.includes("design_manager")) {
    return "design_manager";
  }
  return "";
}

function approvalStateKey(profile: ApprovalProfile) {
  return profile === "purchase_manager" ? "purchase_manager_approval" : "design_order_transfer";
}

function approvalEventType(profile: ApprovalProfile, phase: "list_loaded" | "submitted") {
  const prefix = profile === "purchase_manager" ? "workflow.procurement.purchase_approval" : "workflow.procurement.design_order_transfer";
  return `${prefix}.${phase}`;
}

function approvalStatus(profile: ApprovalProfile, phase: "listed") {
  return profile === "purchase_manager" ? `purchase_manager_approval_${phase}` : `design_order_transfer_${phase}`;
}

function asRecord(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value) ? (value as Record<string, unknown>) : {};
}

function getRows(value: unknown): Record<string, unknown>[] {
  return Array.isArray(value) ? value.filter((item): item is Record<string, unknown> => Boolean(asRecord(item))) : [];
}

function sessionFixture(sessionId: string, roleResidentKey: string, state: Record<string, unknown>): SessionFixture {
  return {
    session_id: sessionId,
    user_id: `user-${roleResidentKey}`,
    title: `${roleResidentKey} 常驻会话`,
    state: {
      status: "created",
      roleResidentKey,
      roleResidentLabel: roleResidentKey,
      roleResidentTitle: `${roleResidentKey} 常驻会话`,
      ...state,
    },
  };
}

function sidebarConversationKind(state: Record<string, unknown>) {
  const sessionKind = typeof state.sessionKind === "string" ? state.sessionKind : "";
  if (sessionKind.endsWith("_resident")) {
    return "todo";
  }
  if (["buyer_supplier_order", "supplier_order_followup", "supplier_order_session"].includes(sessionKind)) {
    return "supplier_order";
  }
  return "chat";
}

function normalizedPurchaseRole(roleKey: string) {
  return [
    "purchase_user",
    "purchase_manager",
  ].includes(roleKey.trim().toLowerCase());
}

function approvalState(row: Record<string, unknown>) {
  return {
    status: "listed",
    rows: [row],
    total: 1,
    pageNum: 1,
    pageSize: 20,
  };
}

function pendingSplitPurchaseOrder(input: {
  id: string;
  requestId: string | number;
  requestNo: string;
  details: Record<string, unknown>[];
  splitGroups: Record<string, unknown>[];
  candidateSuppliers?: Record<string, unknown>[];
}) {
  return {
    id: input.id,
    requestKey: `request:${input.requestId}`,
    externalOrderId: input.requestId,
    requestId: input.requestId,
    orderNo: input.requestNo,
    requestNo: input.requestNo,
    status: "pending_split",
    businessStage: "split",
    priceStatus: "pending_split",
    orderType: "待拆单",
    payload: {
      itemKey: `request:${input.requestId}`,
      requestId: input.requestId,
      requestNo: input.requestNo,
      actions: ["confirm_split"],
      details: input.details,
      groupDetails: input.details,
      splitGroups: input.splitGroups,
      candidateSuppliers: input.candidateSuppliers ?? [],
      erpExecutionItem: {
        itemKey: `request:${input.requestId}`,
        stage: "split",
        status: "approved",
        requestId: input.requestId,
        requestNo: input.requestNo,
        itemCount: input.details.length,
        actions: ["confirm_split"],
        details: input.details,
        splitGroups: input.splitGroups,
      },
    },
    assignments: [],
  };
}

async function gotoRoleSession(pageUrl: (path: string) => Promise<unknown>, sessionId: string, role: string) {
  await pageUrl(`/session/${sessionId}?embedded=erp&token=e2e-token&roleResident=${role}`);
}

test.describe("ERP 当前状态轻量审批壳", () => {
  let mockApi: ProcurementMockApi;

  test.beforeEach(async () => {
    mockApi = new ProcurementMockApi();
    mockApi.setSession(
      sessionFixture("design-user-e2e", "design_user", {
        messages: [{ role: "assistant", content: "这里是设计人员常驻会话。" }],
      }),
    );
    mockApi.setSession(
      sessionFixture("design-manager-e2e", "design_manager", {
        status: "design_order_transfer_listed",
        design_order_transfer: approvalState({
          requestId: "262",
          requestNo: "PR-E2E-DESIGN",
          title: "PR-E2E-DESIGN",
          taskId: "9001",
          sourceMode: "design_upload",
          approvalStatus: "design_pending",
          canDesignApprove: true,
        }),
        messages: [
          {
            role: "assistant",
            content: "已读取到 7 条设计主管审批待办，请点击订单号查看详情。",
            interaction: {
              actionType: "procurement.approval.detail.open",
              options: [{ label: "PR-STALE-OLD", value: "old" }],
            },
          },
        ],
      }),
    );
    mockApi.setSession(
      sessionFixture("purchase-manager-e2e", "purchase_manager", {
        status: "purchase_manager_approval_listed",
        purchase_manager_approval: approvalState({
          requestId: "362",
          requestNo: "PR-E2E-PURCHASE",
          title: "PR-E2E-PURCHASE",
          taskId: "9101",
          sourceMode: "purchase_approval",
        }),
      }),
    );
    mockApi.setSession(
      sessionFixture("purchase-user-e2e", "purchase_user", {
        buyer_procurement_tasks: [
          {
            id: "buyer-task-e2e",
            status: "pending_split",
            orderNo: "PR-E2E-PURCHASE",
            details: [{ materialName: "下模板", specification: "706L*705W*70T", quantity: 1 }],
            candidateSuppliers: [{ supplierCode: "S001", supplierName: "供应商A" }],
            quoteTtlHours: 24,
            replyTimeoutMinutes: 60,
          },
        ],
      }),
    );
    mockApi.setSession(
      sessionFixture("purchase-user-split-e2e", "purchase_user", {
        sessionKind: "purchase_user_resident",
        buyer_procurement_tasks: [
          {
            id: "purchase-user-task-e2e",
            status: "pending_split",
            externalRequestId: "PR-E2E-STAFF",
            details: [
              { materialName: "模架板", specification: "500L*400W*60T", quantity: 1, partNo: "DIE-01" },
              { materialName: "模架板", specification: "500L*400W*60T", quantity: 1, partNo: "DIE-02" },
              { materialName: "冲头", specification: "80L*70W*50T", quantity: 1, partNo: "PU-01" },
              { materialName: "冲头", specification: "80L*70W*50T", quantity: 1, partNo: "PU-02" },
            ],
            splitGroups: [
              { groupKey: "mold-base", groupName: "模架", detailIndexes: [0, 1] },
              { groupKey: "parts", groupName: "零件", detailIndexes: [2, 3] },
            ],
            erpPayload: {
              splitDetail: {
                requestId: 361,
                requestNo: "PR-E2E-STAFF",
                pendingDetails: [
                  { requestDetailId: 11, requestId: 361, requestNo: "PR-E2E-STAFF", materialNo: "DIE-01", materialName: "模架板", specification: "500L*400W*60T", moldNo: "M250245-P4", bizType: "hardware", priceStatus: "unpriced", priceStatusLabel: "待询价", processType: "inquiry_required", processTypeLabel: "询价", receiveMode: "company_warehouse", quantity: 1, orderedQuantity: 0, remainingQuantity: 1, weight: 0, unitPrice: null, totalAmount: 0 },
                  { requestDetailId: 12, requestId: 361, requestNo: "PR-E2E-STAFF", materialNo: "DIE-02", materialName: "模架板", specification: "500L*400W*60T", moldNo: "M250245-P4", bizType: "hardware", priceStatus: "unpriced", priceStatusLabel: "待询价", processType: "inquiry_required", processTypeLabel: "询价", receiveMode: "company_warehouse", quantity: 1, orderedQuantity: 0, remainingQuantity: 1, weight: 0, unitPrice: null, totalAmount: 0 },
                  { requestDetailId: 13, requestId: 361, requestNo: "PR-E2E-STAFF", materialNo: "PU-01", materialName: "冲头", specification: "80L*70W*50T", moldNo: "M250245-P4", bizType: "hardware", priceStatus: "unpriced", priceStatusLabel: "待询价", processType: "inquiry_required", processTypeLabel: "询价", receiveMode: "company_warehouse", quantity: 1, orderedQuantity: 0, remainingQuantity: 1, weight: 0, unitPrice: null, totalAmount: 0 },
                  { requestDetailId: 14, requestId: 361, requestNo: "PR-E2E-STAFF", materialNo: "PU-02", materialName: "冲头", specification: "80L*70W*50T", moldNo: "M250245-P4", bizType: "hardware", priceStatus: "unpriced", priceStatusLabel: "待询价", processType: "inquiry_required", processTypeLabel: "询价", receiveMode: "company_warehouse", quantity: 1, orderedQuantity: 0, remainingQuantity: 1, weight: 0, unitPrice: null, totalAmount: 0 },
                ],
                groups: [
                  { groupKey: "mold-base", categoryName: "模架", splitStatus: "grouped", splitStatusLabel: "已分组", groupStatus: "pending", priceStatus: "unpriced", priceStatusLabel: "待询价", processType: "inquiry_required", processTypeLabel: "询价", actionType: "split", actionLabel: "拆单处理", receiveMode: "company_warehouse", receiveSiteId: 1, receiveSiteName: "青岛", receiveSiteType: "factory", receiveAddressSnapshot: "青岛工厂", detailCount: 2, totalQuantity: 2, totalAmount: 0, detailIds: [11, 12] },
                  { groupKey: "parts", categoryName: "零件", splitStatus: "grouped", splitStatusLabel: "已分组", groupStatus: "pending", priceStatus: "unpriced", priceStatusLabel: "待询价", processType: "inquiry_required", processTypeLabel: "询价", actionType: "split", actionLabel: "拆单处理", receiveMode: "company_warehouse", receiveSiteId: 1, receiveSiteName: "青岛", receiveSiteType: "factory", receiveAddressSnapshot: "青岛工厂", detailCount: 2, totalQuantity: 2, totalAmount: 0, detailIds: [13, 14] },
                ],
              },
            },
            candidateSuppliers: [{ supplierCode: "S002", supplierName: "供应商B" }],
            quoteTtlHours: 24,
            replyTimeoutMinutes: 60,
          },
        ],
      }),
    );
    mockApi.purchaseOrders = [
      pendingSplitPurchaseOrder({
        id: "request:361",
        requestId: 361,
        requestNo: "PR-E2E-STAFF",
        details: [
          { requestDetailId: 11, materialName: "模架料", specification: "500L*400W*60T", quantity: 1, partNo: "DIE-01" },
          { requestDetailId: 12, materialName: "模架料", specification: "500L*400W*60T", quantity: 1, partNo: "DIE-02" },
          { requestDetailId: 13, materialName: "冲头", specification: "80L*70W*50T", quantity: 1, partNo: "PU-01" },
          { requestDetailId: 14, materialName: "冲头", specification: "80L*70W*50T", quantity: 1, partNo: "PU-02" },
        ],
        splitGroups: [
          {
            groupKey: "mold-base",
            groupName: "模架",
            categoryName: "模架",
            detailIndexes: [0, 1],
            detailCount: 2,
            receiveSiteId: 1,
            receiveSiteName: "青岛",
            receiveSiteType: "factory",
            details: [
              { requestDetailId: 11, materialName: "模架料", specification: "500L*400W*60T", quantity: 1, partNo: "DIE-01" },
              { requestDetailId: 12, materialName: "模架料", specification: "500L*400W*60T", quantity: 1, partNo: "DIE-02" },
            ],
          },
          {
            groupKey: "parts",
            groupName: "零件",
            categoryName: "零件",
            detailIndexes: [2, 3],
            detailCount: 2,
            receiveSiteId: 1,
            receiveSiteName: "青岛",
            receiveSiteType: "factory",
            details: [
              { requestDetailId: 13, materialName: "冲头", specification: "80L*70W*50T", quantity: 1, partNo: "PU-01" },
              { requestDetailId: 14, materialName: "冲头", specification: "80L*70W*50T", quantity: 1, partNo: "PU-02" },
            ],
          },
        ],
        candidateSuppliers: [{ supplierCode: "S002", supplierName: "供应商B" }],
      }),
      pendingSplitPurchaseOrder({
        id: "request:362",
        requestId: 362,
        requestNo: "PR-E2E-PURCHASE",
        details: [{ requestDetailId: 21, materialName: "下模板", specification: "706L*705W*70T", quantity: 1 }],
        splitGroups: [
          {
            groupKey: "purchase-default",
            groupName: "采购分组",
            categoryName: "采购分组",
            detailIndexes: [0],
            detailCount: 1,
            receiveSiteId: 1,
            receiveSiteName: "青岛",
            receiveSiteType: "factory",
            details: [{ requestDetailId: 21, materialName: "下模板", specification: "706L*705W*70T", quantity: 1 }],
          },
        ],
        candidateSuppliers: [{ supplierCode: "S001", supplierName: "供应商A" }],
      }),
    ];
    const supplierFollowupSession = sessionFixture("buyer-supplier-order-e2e", "purchase_user", {
      sessionKind: "buyer_supplier_order",
      roleResidentKey: "purchase_user",
      hasUnread: true,
      updatedAt: "2026-06-19T12:05:00.000Z",
      orderSupplierId: "supplier-assignment-e2e",
      messages: [{ role: "assistant", content: "供应商A已接单，请跟进交付。" }],
    });
    supplierFollowupSession.title = "供应商A跟单";
    mockApi.setSession(supplierFollowupSession);
    mockApi.setSession(
      sessionFixture("production-planner-e2e", "production_planner", {
        sessionKind: "chat",
        roleContextKey: "production_planner",
        roleContextLabel: "排产人员",
        messages: [],
      }),
    );
    await mockApi.start();
  });

  test.afterEach(async () => {
    await mockApi.stop();
  });

  test("ERP 嵌入入口输入文字后进入会话并发送首条消息", async ({ page }) => {
    await page.goto("/chat?embedded=erp&token=e2e-token&roleResident=purchase_user&roleLabel=采购人员&roleTitle=采购人员AI对话");

    await page.getByLabel("新对话内容").fill("查一下采购订单");
    await page.getByRole("button", { name: "发送" }).click();

    await expect(page).toHaveURL(/\/session\/created-chat-e2e\?.*embedded=erp/);
    await expect(page.locator(".route-loading")).toHaveCount(0);
    await expect(page.getByRole("main").getByText("查一下采购订单", { exact: true })).toBeVisible();
    await expect(page.getByText("已收到：查一下采购订单")).toBeVisible();
    await expect.poll(() => mockApi.messageBodies).toEqual([
      expect.objectContaining({ content: "查一下采购订单" }),
    ]);
  });

  test("ERP 嵌入入口不依赖 URL 长 token 并保留角色上下文", async ({ page }) => {
    await page.goto("/chat?embedded=erp&roleResident=purchase_user&roleLabel=采购人员&roleTitle=采购人员AI对话");

    const input = page.getByLabel("新对话内容");
    const sendButton = page.getByRole("button", { name: "发送" });
    await expect(input).toBeVisible();
    await input.fill("查一下采购订单");
    await expect(page).toHaveURL((url) => {
      return (
        url.pathname === "/chat" &&
        url.searchParams.get("embedded") === "erp" &&
        url.searchParams.get("roleResident") === "purchase_user" &&
        !url.searchParams.has("token") &&
        !url.searchParams.has("erpToken")
      );
    });

    await page.evaluate(() => {
      window.postMessage(
        { type: "agent.erpHandoff", handoff: "e2e-handoff" },
        window.location.origin,
      );
    });
    await expect
      .poll(() => page.evaluate(() => window.sessionStorage.getItem("agent-erp-handoff")))
      .toBe("e2e-handoff");
    await sendButton.click();

    await expect(page).toHaveURL((url) => {
      return (
        url.pathname === "/session/created-chat-e2e" &&
        url.searchParams.get("embedded") === "erp" &&
        url.searchParams.get("roleResident") === "purchase_user" &&
        url.searchParams.get("handoff") === "e2e-handoff" &&
        !url.searchParams.has("token") &&
        !url.searchParams.has("erpToken")
      );
    });
    await expect.poll(() => mockApi.messageBodies).toEqual([
      expect.objectContaining({ content: "查一下采购订单" }),
    ]);
    expect(mockApi.sessionBodies[0]).toEqual(expect.objectContaining({
      roleContextKey: "purchase_user",
      roleContextLabel: "采购人员",
      roleContextTitle: "采购人员长期对话",
    }));
  });

  test("设计人员只显示设计上传能力，并通过 Agent 代理上传料单类型", async ({ page }) => {
    await gotoRoleSession(page.goto.bind(page), "design-user-e2e", "design_user");

    await expect(page.getByPlaceholder(/可上传五金.*钢料料单/)).toBeVisible();
    await expect(page.getByRole("radiogroup", { name: "设计上传类型" })).toBeVisible();
    await expect(page.getByRole("radio", { name: "五金" })).toHaveAttribute("aria-checked", "true");
    await expect(page.locator(".approval-current-panel")).toHaveCount(0);

    await page.getByRole("radio", { name: "钢料" }).click();
    await expect(page.getByLabel("上传钢料料单")).toBeVisible();

    const chooserPromise = page.waitForEvent("filechooser");
    await page.getByLabel("上传钢料料单").click();
    const chooser = await chooserPromise;
    await chooser.setFiles({
      name: "M250239-P4料单.XLSX",
      mimeType: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
      buffer: Buffer.from("e2e-design-sheet"),
    });

    await expect.poll(() => mockApi.uploadBodies.length).toBe(1);
    expect(mockApi.uploadBodies[0]).toContain('name="sheetType"');
    expect(mockApi.uploadBodies[0]).toContain("steel");
  });

  test("排产入口上传模具 ZIP 时进入排产常驻会话", async ({ page }) => {
    await page.goto("/chat?embedded=erp&token=e2e-token&roleResident=production_planner&roleLabel=排产人员&roleTitle=排产人员AI对话");

    await expect(page.getByLabel("新对话内容")).toHaveAttribute("placeholder", /模具 ZIP.*核算清单/);
    await expect(page.getByLabel("上传模具 ZIP")).toBeVisible();

    const chooserPromise = page.waitForEvent("filechooser");
    await page.getByLabel("上传模具 ZIP").click();
    const chooser = await chooserPromise;
    await chooser.setFiles({
      name: "M250238-P4.zip",
      mimeType: "application/zip",
      buffer: Buffer.from("e2e-mold-zip"),
    });

    await expect.poll(() => mockApi.moldZipUploadSessionIds).toEqual(["production-planner-e2e"]);
    await expect(page).toHaveURL(/\/session\/production-planner-e2e\?.*embedded=erp/);
    expect(mockApi.sessionBodies).toEqual([]);
  });

  test("排产人员查询可下达工单后显示候选卡片", async ({ page }) => {
    await gotoRoleSession(page.goto.bind(page), "production-planner-e2e", "production_planner");

    await page.getByLabel("输入消息").fill("查看有哪些工单可以下达");
    await page.getByRole("button", { name: "发送" }).click();

    await expect(page.getByText("找到 3 个可下工单零件")).toBeVisible();
    await expect(page.locator(".work-order-generation-card")).toBeVisible();
    await expect(page.locator(".message-row:has(.work-order-generation-card) .message-bubble")).toBeVisible();
    await expect(page.locator(".work-order-generation-card")).toContainText("下模板");
    await expect(page.locator(".work-order-generation-card")).toContainText("批量生成工单");

    await page.getByRole("button", { name: "批量生成工单" }).click();

    await expect(page.getByText("已生成 3 张工单")).toBeVisible();
    await expect(page.locator(".work-order-generation-card")).toHaveCount(0);
    await expect(page.locator(".generated-work-orders-card")).toHaveCount(0);
  });

  test("设计主管到采购主管再到采购员，全链路按钮来自当前待办并在审批后消失", async ({ page }) => {
    await gotoRoleSession(page.goto.bind(page), "design-manager-e2e", "design_manager");

    await expect(page.locator(".approval-current-panel")).toContainText("设计主管审批");
    await expect(page.locator(".approval-current-list button").filter({ hasText: "PR-E2E-DESIGN" })).toHaveCount(1);
    await expect(page.getByRole("button", { name: "PR-STALE-OLD" })).toHaveCount(0);

    await page.locator(".approval-current-list button").filter({ hasText: "PR-E2E-DESIGN" }).click();
    const designApprovalDrawer = page.getByRole("complementary", { name: /审批工具/ });
    await expect(designApprovalDrawer).toContainText("PR-E2E-DESIGN");
    await designApprovalDrawer.getByRole("button", { name: "通过" }).click();
    await expect(page.locator(".approval-current-list button").filter({ hasText: "PR-E2E-DESIGN" })).toHaveCount(0);
    await expect(page.locator(".approval-current-panel")).toContainText("暂无待处理审批");

    await gotoRoleSession(page.goto.bind(page), "purchase-manager-e2e", "purchase_manager");
    await expect(page.locator(".approval-current-panel")).toContainText("采购主管审批");
    await expect(page.locator(".approval-current-list button").filter({ hasText: "PR-E2E-PURCHASE" })).toHaveCount(1);

    await page.locator(".approval-current-list button").filter({ hasText: "PR-E2E-PURCHASE" }).click();
    const purchaseApprovalDrawer = page.getByRole("complementary", { name: /审批工具/ });
    await expect(purchaseApprovalDrawer).toContainText("PR-E2E-PURCHASE");
    await purchaseApprovalDrawer.getByRole("button", { name: "通过" }).click();
    await expect(page.locator(".approval-current-list button").filter({ hasText: "PR-E2E-PURCHASE" })).toHaveCount(0);

    await gotoRoleSession(page.goto.bind(page), "purchase-user-e2e", "purchase_user");
    await expect(page.locator(".approval-current-panel")).toHaveCount(0);
    await page.getByRole("button", { name: "订单中心" }).click();
    const buyerTaskToggle = page.getByRole("button", { name: /^PR-E2E-PURCHASE\b/ }).first();
    await buyerTaskToggle.click();
    const buyerTaskGroupToggle = page.getByRole("button", { name: /^PR-E2E-PURCHASE\b.*purchase-default/ }).first();
    await expect(buyerTaskGroupToggle).toBeVisible();
    await buyerTaskGroupToggle.click();
    const buyerTaskMaterialToggle = page.getByRole("button", { name: /^PR-E2E-PURCHASE\b.*purchase-default/ }).nth(1);
    await expect(buyerTaskMaterialToggle).toBeVisible();
    await buyerTaskMaterialToggle.click();
    const buyerTaskGroup = buyerTaskMaterialToggle.locator(
      "xpath=ancestor::section[contains(concat(' ', normalize-space(@class), ' '), ' purchase-workbench-order ')][1]",
    );
    await expect(buyerTaskGroup).toContainText("待拆单");
    await buyerTaskGroup.getByRole("button", { name: /拆单处理/ }).click();
    await expect(buyerTaskGroup.locator(".purchase-workbench-split-card")).toBeVisible();
    await expect(buyerTaskGroup.locator(".purchase-workbench-focus")).toHaveCount(0);
    await expect(buyerTaskGroup.getByRole("radiogroup", { name: /收货地区/ })).toBeVisible();
    await buyerTaskGroup.getByRole("button", { name: /确认拆单，自动询价\/派单/ }).click();
    await expect.poll(() => mockApi.buyerTaskPublishBodies.length).toBe(1);
    await expect(page.locator(".procurement-toast")).toContainText("拆单已提交");
    await expect(page.locator(".procurement-toast")).toContainText("当前进入步骤：自动询价/供应商报价");
    expect(mockApi.buyerTaskPublishBodies[0]).toEqual(
      expect.objectContaining({
        groups: expect.arrayContaining([
          expect.objectContaining({ receiveSiteName: "青岛" }),
        ]),
      }),
    );
    await expect(page.locator(".buyer-task-card")).toHaveCount(0);

    expect(mockApi.approvalActions).toEqual(
      expect.arrayContaining([
        expect.objectContaining({ action: "approve", requestId: "262" }),
        expect.objectContaining({ action: "approve", requestId: "362" }),
      ]),
    );
  });

  test("采购人员 canonical 角色能打开订单中心并处理待拆单任务", async ({ page }) => {
    await gotoRoleSession(page.goto.bind(page), "purchase-user-split-e2e", "purchase_user");

    await expect(page.getByRole("button", { name: "订单中心" })).toBeVisible();
    await expect(page.locator(".purchase-workbench-panel")).toBeVisible();
    await expect(page.locator(".purchase-workbench-panel")).toContainText("PR-E2E-STAFF");
    await expect(page.locator(".purchase-workbench-panel")).toContainText("待拆单");
    const buyerTaskToggle = page.getByRole("button", { name: /^PR-E2E-STAFF\b/ }).first();
    await buyerTaskToggle.click();
    const buyerTaskGroupToggle = page.getByRole("button", { name: /^PR-E2E-STAFF\b.*mold-base/ }).first();
    await expect(buyerTaskGroupToggle).toBeVisible();
    await buyerTaskGroupToggle.click();
    const buyerTaskMaterialToggle = page.getByRole("button", { name: /^PR-E2E-STAFF\b.*五金/ }).first();
    await expect(buyerTaskMaterialToggle).toBeVisible();
    await buyerTaskMaterialToggle.click();
    const buyerTaskGroup = buyerTaskMaterialToggle.locator(
      "xpath=ancestor::section[contains(concat(' ', normalize-space(@class), ' '), ' purchase-workbench-order ')][1]",
    );
    await expect(buyerTaskGroup).toContainText("2个固定分组");
    await expect(buyerTaskGroup).toContainText("4条明细");
    await buyerTaskGroup.getByRole("button", { name: /^明细$/ }).click();
    const detailContent = buyerTaskGroup.locator(".purchase-workbench-detail-content");
    await expect(detailContent).toBeVisible();
    const splitCard = buyerTaskGroup.locator(".purchase-workbench-split-card");
    await expect(splitCard).toBeVisible();
    await expect(buyerTaskGroup.locator(".purchase-workbench-focus")).toHaveCount(0);
    await expect(splitCard).toContainText("明细");
    await expect(splitCard).toContainText("4 条");
    await expect(splitCard).toContainText("固定分组");
    await expect(splitCard).toContainText("2 个");
    await expect(splitCard).toContainText("模架");
    await expect(splitCard).toContainText("零件");
    await expect(splitCard.locator(".purchase-workbench-split-group").filter({ hasText: "模架" })).toContainText("2 条明细");
    await expect(splitCard.locator(".purchase-workbench-split-group").filter({ hasText: "零件" })).toContainText("2 条明细");
    await expect(splitCard.getByRole("radiogroup", { name: /收货地区/ })).toHaveCount(2);
    await expect(buyerTaskGroup.getByRole("button", { name: /确认拆单，自动询价\/派单/ })).toBeVisible();
    await buyerTaskGroup.getByRole("button", { name: /确认拆单，自动询价\/派单/ }).click();
    await expect.poll(() => mockApi.buyerTaskPublishBodies.length).toBe(1);
    await expect(page.locator(".procurement-toast")).toContainText("拆单已提交");
    await expect(page.locator(".procurement-toast")).toContainText("当前进入步骤：自动询价/供应商报价");
    await expect(page.locator(".buyer-task-card")).toHaveCount(0);
  });

  test("采购人员 canonical 角色刷新后预加载供应商跟单会话小蓝点", async ({ page }) => {
    await gotoRoleSession(page.goto.bind(page), "purchase-user-split-e2e", "purchase_user");

    const followupItem = page.locator(".sidebar-session-item").filter({ hasText: "供应商A跟单" });
    await expect(followupItem).toBeVisible();
    await expect(followupItem.locator(".sidebar-session-indicator-dot")).toBeVisible();

    await followupItem.getByRole("link", { name: /供应商A跟单/ }).click();
    await expect(page).toHaveURL(/\/session\/buyer-supplier-order-e2e/);
    await expect(followupItem.locator(".sidebar-session-indicator-dot")).toHaveCount(0);
  });

  test("采购订单供应商列表按询价、截单和接单阶段收敛", async ({ page }) => {
    mockApi.setSession(
      sessionFixture("buyer-quotes-e2e", "purchase_user", {
        sessionKind: "chat",
      }),
    );
    mockApi.purchaseOrders = [
      {
        id: "order-quotes-e2e",
        orderNo: "PG-E2E-QUOTE",
        requestNo: "PR-E2E-QUOTE",
        status: "awaiting_backend_order",
        businessStage: "quote",
        priceStatus: "requires_quote",
        quoteExpiresAt: "2026-06-15T10:00:00+08:00",
        payload: {
          details: [{ materialName: "五金件", specification: "10*20", quantity: 1 }],
          candidateSuppliers: [
            { supplierId: "101", supplierCode: "S001", supplierName: "供应商A" },
            { supplierId: "102", supplierCode: "S002", supplierName: "供应商B" },
            { supplierId: "103", supplierCode: "S003", supplierName: "供应商C" },
          ],
        },
        assignments: [
          {
            id: "assignment-a",
            purchaseOrderId: "order-quotes-e2e",
            supplierId: "101",
            supplierCode: "S001",
            supplierName: "供应商A",
            priorityIndex: 1,
            status: "quoted",
            payload: {},
            reply: {
              finalConfirmedPrice: 1280,
              deliveryDate: "2026-06-20",
              linePrices: [{ materialName: "五金件", quotedPrice: 1280 }],
              quotedAt: "2026-06-14T09:00:00+08:00",
            },
            repliedAt: "2026-06-14T09:00:00+08:00",
            deadlineAt: "2026-06-15T10:00:00+08:00",
          },
          {
            id: "assignment-b",
            purchaseOrderId: "order-quotes-e2e",
            supplierId: "102",
            supplierCode: "S002",
            supplierName: "供应商B",
            priorityIndex: 2,
            status: "published",
            payload: {},
            deadlineAt: "2026-06-15T10:00:00+08:00",
          },
        ],
      },
      {
        id: "order-submitted-e2e",
        orderNo: "PG-E2E-SUBMITTED",
        requestNo: "PR-E2E-SUBMITTED",
        status: "submitted_to_erp",
        businessStage: "quote",
        priceStatus: "requires_quote",
        quoteExpiresAt: "2026-06-15T10:00:00+08:00",
        payload: {
          details: [{ materialName: "报价件", specification: "20*30", quantity: 1 }],
          candidateSuppliers: [
            { supplierId: "201", supplierCode: "S201", supplierName: "报价供应商A" },
            { supplierId: "202", supplierCode: "S202", supplierName: "未报价供应商B" },
            { supplierId: "203", supplierCode: "S203", supplierName: "报价供应商C" },
          ],
        },
        assignments: [
          {
            id: "assignment-submitted-a",
            purchaseOrderId: "order-submitted-e2e",
            supplierId: "201",
            supplierCode: "S201",
            supplierName: "报价供应商A",
            priorityIndex: 1,
            status: "quoted",
            payload: {},
            reply: { finalConfirmedPrice: 1200, deliveryDate: "2026-06-20" },
            repliedAt: "2026-06-14T09:00:00+08:00",
          },
          {
            id: "assignment-submitted-b",
            purchaseOrderId: "order-submitted-e2e",
            supplierId: "202",
            supplierCode: "S202",
            supplierName: "未报价供应商B",
            priorityIndex: 2,
            status: "published",
            payload: {},
          },
          {
            id: "assignment-submitted-c",
            purchaseOrderId: "order-submitted-e2e",
            supplierId: "203",
            supplierCode: "S203",
            supplierName: "报价供应商C",
            priorityIndex: 3,
            status: "submitted_to_erp",
            payload: {},
            reply: { finalConfirmedPrice: 1300, deliveryDate: "2026-06-21" },
            submittedAt: "2026-06-15T10:00:00+08:00",
          },
        ],
      },
      {
        id: "order-accepted-e2e",
        orderNo: "PG-E2E-ACCEPTED",
        requestNo: "PR-E2E-ACCEPTED",
        status: "accepted",
        businessStage: "purchase",
        priceStatus: "priced",
        payload: {
          details: [
            {
              materialName: "发货件",
              specification: "30*40",
              totalQuantity: 12,
              deliveryQty: 4,
              inboundQuantity: 0,
              deliveryStatus: "shipping",
            },
          ],
        },
        assignments: [
          {
            id: "assignment-accepted-a",
            purchaseOrderId: "order-accepted-e2e",
            supplierId: "301",
            supplierCode: "S301",
            supplierName: "接单供应商A",
            priorityIndex: 1,
            status: "accepted",
            payload: { dispatchId: 9301 },
            reply: { finalConfirmedPrice: 1500, deliveryDate: "2026-06-22" },
            repliedAt: "2026-06-15T11:00:00+08:00",
          },
          {
            id: "assignment-accepted-b",
            purchaseOrderId: "order-accepted-e2e",
            supplierId: "302",
            supplierCode: "S302",
            supplierName: "未中标供应商B",
            priorityIndex: 2,
            status: "closed",
            payload: {},
            reply: { finalConfirmedPrice: 1600 },
            closedAt: "2026-06-15T11:00:00+08:00",
          },
        ],
      },
      {
        id: "order-direct-a-e2e",
        orderNo: "PG-E2E-DIRECT",
        requestNo: "PR-E2E-DIRECT",
        status: "awaiting_supplier_acceptance",
        businessStage: "purchase",
        priceStatus: "priced",
        payload: {
          details: [{ materialName: "直采件", specification: "40*50", quantity: 1 }],
          candidateSuppliers: [
            { supplierId: "401", supplierCode: "S401", supplierName: "直采供应商A" },
            { supplierId: "402", supplierCode: "S402", supplierName: "直采供应商B" },
            { supplierId: "403", supplierCode: "S403", supplierName: "直采供应商C" },
          ],
        },
        assignments: [
          {
            id: "assignment-direct-a",
            purchaseOrderId: "order-direct-a-e2e",
            supplierId: "401",
            supplierCode: "S401",
            supplierName: "直采供应商A",
            priorityIndex: 1,
            status: "pending_acceptance",
            payload: { dispatchId: 9401, requiresPrice: false },
          },
        ],
      },
      {
        id: "po-20260625005-e2e",
        orderNo: "PO20260625005",
        requestNo: "PR20260625005",
        status: "pending_acceptance",
        businessStage: "purchase",
        priceStatus: "awarded",
        payload: {
          details: [{ materialName: "定位片", specification: "A01", quantity: 1 }],
          supplierQueue: [
            {
              partnerId: "920209",
              partnerCode: "ERP-920209",
              partnerName: "青岛宏兴泰精密机械有限公司",
              priorityIndex: 1,
              acceptanceStatus: "pending_acceptance",
              acceptDeadlineAt: "2026-06-27T00:00:00+08:00",
            },
          ],
        },
        assignments: [],
      },
      {
        id: "po-20260625006-e2e",
        orderNo: "PO20260625006",
        requestNo: "PR20260625006",
        status: "awaiting_supplier_acceptance",
        businessStage: "purchase",
        priceStatus: "awarded",
        payload: {
          details: [{ materialName: "快速定位块", specification: "B02", quantity: 1 }],
          erpPayload: {
            assignments: [
              {
                partnerId: "920210",
                partnerCode: "ERP-920210",
                partnerName: "青岛韩跃金属制品有限公司",
                priorityIndex: 1,
                status: "pending_acceptance",
                replyDeadlineAt: "2026-06-27T00:00:00+08:00",
              },
            ],
          },
        },
        assignments: [],
      },
    ];

    await gotoRoleSession(page.goto.bind(page), "buyer-quotes-e2e", "purchase_user");
    await page.getByRole("button", { name: "订单中心" }).click();
    await expect(page.locator(".purchase-workbench-panel")).toBeVisible();

    const expandOrder = async (label: string) => {
      const escapedLabel = label.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
      const name = new RegExp(`^${escapedLabel}\\b`);
      const matchingButtons = page.getByRole("button", { name });
      const firstToggle = matchingButtons.first();
      await firstToggle.click();
      let order = firstToggle.locator(
        "xpath=ancestor::section[contains(concat(' ', normalize-space(@class), ' '), ' purchase-workbench-order ')][1]",
      );
      if ((await order.count()) > 0) {
        try {
          await expect(order.locator(".purchase-workbench-order-supplier-status")).toBeVisible({ timeout: 1000 });
          return order;
        } catch {
          // Some orders have one more nested row with the same label.
        }
      }
      for (let index = 1; index < 4; index += 1) {
        const orderToggle = matchingButtons.nth(index);
        if ((await orderToggle.count()) === 0) {
          break;
        }
        await expect(orderToggle).toBeVisible();
        if ((await orderToggle.getAttribute("aria-expanded")) !== "true") {
          await orderToggle.click();
        }
        const candidateOrder = orderToggle.locator(
          "xpath=ancestor::section[contains(concat(' ', normalize-space(@class), ' '), ' purchase-workbench-order ')][1]",
        );
        if ((await candidateOrder.count()) === 0) {
          continue;
        }
        order = candidateOrder;
        try {
          await expect(order.locator(".purchase-workbench-order-supplier-status")).toBeVisible({ timeout: 1000 });
          return order;
        } catch {
          // Keep expanding nested order/group nodes until the supplier status card is rendered.
        }
      }
      for (let index = 1; index < 4; index += 1) {
        const nestedToggle = order.getByRole("button").nth(index);
        if ((await nestedToggle.count()) === 0) {
          break;
        }
        if ((await nestedToggle.getAttribute("aria-expanded")) !== "true") {
          await nestedToggle.click();
        }
        const candidateOrder = nestedToggle.locator(
          "xpath=ancestor::section[contains(concat(' ', normalize-space(@class), ' '), ' purchase-workbench-order ')][1]",
        );
        if ((await candidateOrder.count()) > 0) {
          order = candidateOrder;
        }
        try {
          await expect(order.locator(".purchase-workbench-order-supplier-status")).toBeVisible({ timeout: 1000 });
          return order;
        } catch {
          // Continue through nested rows whose label differs from the parent order.
        }
      }
      await expect(order.locator(".purchase-workbench-order-supplier-status")).toBeVisible();
      return order;
    };

    const expandPurchaseOrderPath = async (purchaseOrderLabel: string, requestLabel: string) => {
      const purchaseOrderName = new RegExp(`^${purchaseOrderLabel.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}\\b`);
      const requestName = new RegExp(`^${requestLabel.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}\\b`);
      const parentToggle = page.getByRole("button", { name: purchaseOrderName }).first();
      if ((await parentToggle.getAttribute("aria-expanded")) !== "true") {
        await parentToggle.click();
      }
      const requestToggle = page.getByRole("button", { name: requestName }).first();
      await expect(requestToggle).toBeVisible();
      if ((await requestToggle.getAttribute("aria-expanded")) !== "true") {
        await requestToggle.click();
      }
      const orderToggle = page.getByRole("button", { name: purchaseOrderName }).nth(1);
      await expect(orderToggle).toBeVisible();
      if ((await orderToggle.getAttribute("aria-expanded")) !== "true") {
        await orderToggle.click();
      }
      const order = orderToggle.locator(
        "xpath=ancestor::section[contains(concat(' ', normalize-space(@class), ' '), ' purchase-workbench-order ')][1]",
      );
      await expect(order.locator(".purchase-workbench-order-supplier-status")).toBeVisible();
      return order;
    };

    const quoteOrder = await expandPurchaseOrderPath("PG-E2E-QUOTE", "PR-E2E-QUOTE");
    await expect(quoteOrder.locator(".purchase-workbench-order-supplier-status")).toContainText("供应商A");
    await expect(quoteOrder.locator(".purchase-workbench-order-supplier-status")).toContainText("供应商B");
    await expect(quoteOrder.locator(".purchase-workbench-order-supplier-status")).toContainText("供应商C");
    await expect(quoteOrder.locator(".purchase-workbench-order-supplier-status")).toContainText("1/3 已完成");

    const submittedOrder = await expandPurchaseOrderPath("PG-E2E-SUBMITTED", "PR-E2E-SUBMITTED");
    await expect(submittedOrder.locator(".purchase-workbench-order-supplier-status")).toContainText("报价供应商A");
    await expect(submittedOrder.locator(".purchase-workbench-order-supplier-status")).toContainText("报价供应商C");
    await expect(submittedOrder.locator(".purchase-workbench-order-supplier-status")).not.toContainText("未报价供应商B");
    await expect(submittedOrder.locator(".purchase-workbench-order-supplier-status")).toContainText("2/2 已完成");

    const directOrder = await expandPurchaseOrderPath("PG-E2E-DIRECT", "PR-E2E-DIRECT");
    await expect(directOrder.locator(".purchase-workbench-order-supplier-status")).toContainText("供应商接单队列");
    await expect(directOrder.locator(".purchase-workbench-order-supplier-status")).toContainText("直采供应商A");
    await expect(directOrder.locator(".purchase-workbench-order-supplier-status")).toContainText("直采供应商B");
    await expect(directOrder.locator(".purchase-workbench-order-supplier-status")).toContainText("直采供应商C");
    await expect(directOrder.locator(".purchase-workbench-order-supplier-status")).toContainText("待回复");
    await expect(directOrder.locator(".purchase-workbench-order-supplier-status")).toContainText("排队待派");

    const queueOrderA = await expandPurchaseOrderPath("PO20260625005", "PR20260625005");
    const queueStatusA = queueOrderA.locator(".purchase-workbench-order-supplier-status");
    await expect(queueStatusA).toContainText("供应商接单队列");
    await expect(queueStatusA).toContainText("青岛宏兴泰精密机械有限公司");
    await expect(queueStatusA).toContainText("ERP-920209 / 优先级 1");
    await expect(queueStatusA).toContainText("待回复");
    await expect(queueStatusA).toContainText("0/1 已接单");
    await expect(queueStatusA).not.toContainText("当前采购订单还没有返回供应商接单队列");

    const queueOrderB = await expandPurchaseOrderPath("PO20260625006", "PR20260625006");
    const queueStatusB = queueOrderB.locator(".purchase-workbench-order-supplier-status");
    await expect(queueStatusB).toContainText("供应商接单队列");
    await expect(queueStatusB).toContainText("青岛韩跃金属制品有限公司");
    await expect(queueStatusB).toContainText("ERP-920210 / 优先级 1");
    await expect(queueStatusB).toContainText("待回复");
    await expect(queueStatusB).toContainText("0/1 已接单");
    await expect(queueStatusB).not.toContainText("当前采购订单还没有返回供应商接单队列");

    const acceptedOrder = await expandPurchaseOrderPath("PG-E2E-ACCEPTED", "PR-E2E-ACCEPTED");
    const acceptedStatus = acceptedOrder.locator(".purchase-workbench-order-supplier-status").first();
    await expect(acceptedStatus).toContainText("接单供应商A");
    await expect(acceptedStatus).not.toContainText("未中标供应商B");
    await expect(acceptedStatus).toContainText("接单供应商与发货明细");
    await expect(acceptedStatus.getByRole("button", { name: "跟单" })).toHaveCount(1);
    await expect(acceptedStatus.getByRole("button", { name: "异常上报" })).toHaveCount(1);
    await expect(acceptedOrder.locator(".purchase-workbench-order-delivery")).toContainText("发货件");
    await expect(acceptedOrder.locator(".purchase-workbench-order-delivery")).toContainText("已发");
  });
});
