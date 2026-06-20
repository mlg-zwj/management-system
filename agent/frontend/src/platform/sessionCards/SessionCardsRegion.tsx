"use client";

import { Component, type ReactNode } from "react";

import { sessionCardRegistry } from "./registry";
import type { SessionCardContext } from "./types";

type SessionCardsRegionProps = SessionCardContext;

type SessionCardErrorBoundaryProps = {
  cardId: string;
  children: ReactNode;
};

type SessionCardErrorBoundaryState = {
  hasError: boolean;
  cardId: string;
};

class SessionCardErrorBoundary extends Component<
  SessionCardErrorBoundaryProps,
  SessionCardErrorBoundaryState
> {
  state: SessionCardErrorBoundaryState = { hasError: false, cardId: this.props.cardId };

  static getDerivedStateFromError(): Partial<SessionCardErrorBoundaryState> {
    return { hasError: true };
  }

  static getDerivedStateFromProps(
    props: SessionCardErrorBoundaryProps,
    state: SessionCardErrorBoundaryState,
  ): Partial<SessionCardErrorBoundaryState> | null {
    return props.cardId === state.cardId ? null : { hasError: false, cardId: props.cardId };
  }

  render() {
    return this.state.hasError ? null : this.props.children;
  }
}

export function SessionCardsRegion(props: SessionCardsRegionProps) {
  const entries = sessionCardRegistry.listSupported(props);
  if (entries.length === 0) {
    return null;
  }

  return (
    <>
      {entries.map((entry) => {
        const Card = entry.renderer;
        return (
          <SessionCardErrorBoundary cardId={entry.id} key={entry.id}>
            <Card {...props} />
          </SessionCardErrorBoundary>
        );
      })}
    </>
  );
}
