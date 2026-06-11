"use client";

/**
 * 事件检查页，用于读取原始会话事件快照。
 */

import Link from "next/link";
import { useParams } from "next/navigation";
import { ArrowLeft, Database } from "lucide-react";
import { SessionNav } from "@/components/SessionNav";

export default function EventsPage() {
  const params = useParams<{ id: string }>();
  const sessionId = params.id;

  return (
    <div className="page-stack">
      <section className="page-hero">
        <h1>执行日志</h1>
        <p>{sessionId}</p>
      </section>

      <div className="workspace">
        <section className="panel">
          <div className="panel-heading">
            <div>
              <div className="eyebrow">Backend Logs</div>
              <h1>前端不展示事件明细</h1>
            </div>
            <span className="pill" data-status="ready">
              hidden
            </span>
          </div>
          <SessionNav sessionId={sessionId} />
          <div className="button-row">
            <Link className="button secondary" href={`/session/${sessionId}`}>
              <ArrowLeft size={17} />
              返回会话
            </Link>
          </div>
        </section>

        <section className="panel empty-panel">
          <Database size={18} />
          <span>执行事件、payload 和日志只保存在后端日志与调试链路内，前端不再渲染原始事件列表。</span>
        </section>
      </div>
    </div>
  );
}
