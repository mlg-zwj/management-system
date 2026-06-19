import type {
  InteractionRequest,
  MessageMetrics,
  MessageWidget,
  UIAction,
} from "@/components/AiRichMessage";

export type ChatMessage = {
  id: string;
  seq?: number;
  role: "assistant" | "user";
  content: string;
  meta?: string;
  streaming?: boolean;
  reasoningContent?: string;
  metrics?: MessageMetrics;
  uiActions?: UIAction[];
  widgets?: MessageWidget[];
  interaction?: InteractionRequest;
};

export type WorkflowToast = {
  id: string;
  title: string;
  step: string;
  content: string;
};
