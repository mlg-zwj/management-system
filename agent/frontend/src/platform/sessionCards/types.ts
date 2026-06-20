import type { ComponentType } from "react";

export type SessionCardContext = {
  sessionId: string;
  roleKey?: string | null;
};

export type SessionCardRendererProps = SessionCardContext;

export type SessionCardRenderer = ComponentType<SessionCardRendererProps>;

export type SessionCardRegistration = {
  id: string;
  renderer: SessionCardRenderer;
  label?: string;
  order?: number;
  supports?: (context: SessionCardContext) => boolean;
};

export type SessionCardRegistryEntry = Required<Pick<SessionCardRegistration, "id" | "renderer">> &
  Omit<SessionCardRegistration, "id" | "renderer"> & {
    order: number;
  };
