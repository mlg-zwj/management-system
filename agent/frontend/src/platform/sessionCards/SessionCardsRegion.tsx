"use client";

import { sessionCardRegistry } from "./registry";
import type { SessionCardContext } from "./types";

type SessionCardsRegionProps = SessionCardContext;

export function SessionCardsRegion(props: SessionCardsRegionProps) {
  const entries = sessionCardRegistry.listSupported(props);
  if (entries.length === 0) {
    return null;
  }

  return (
    <>
      {entries.map((entry) => {
        const Card = entry.renderer;
        return <Card key={entry.id} {...props} />;
      })}
    </>
  );
}
