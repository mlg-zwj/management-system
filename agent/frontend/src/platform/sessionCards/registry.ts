import type {
  SessionCardContext,
  SessionCardRegistration,
  SessionCardRegistryEntry,
} from "./types";

export type SessionCardRegistryOptions = {
  replace?: boolean;
};

function normalizeSessionCardId(id: string) {
  return id.trim();
}

export class SessionCardRegistry {
  private readonly entries = new Map<string, SessionCardRegistryEntry>();

  register(
    registration: SessionCardRegistration,
    options: SessionCardRegistryOptions = {},
  ): () => boolean {
    const id = normalizeSessionCardId(registration.id);
    if (!id) {
      throw new Error("Session card id is required");
    }
    if (this.entries.has(id) && options.replace !== true) {
      throw new Error(`Session card already registered: ${id}`);
    }

    this.entries.set(id, {
      ...registration,
      id,
      order: registration.order ?? 100,
    });

    return () => this.unregister(id);
  }

  unregister(id: string): boolean {
    return this.entries.delete(normalizeSessionCardId(id));
  }

  list(): SessionCardRegistryEntry[] {
    return Array.from(this.entries.values()).sort(
      (left, right) => left.order - right.order || left.id.localeCompare(right.id),
    );
  }

  listSupported(context: SessionCardContext): SessionCardRegistryEntry[] {
    return this.list().filter((entry) => {
      try {
        return entry.supports?.(context) ?? true;
      } catch {
        return false;
      }
    });
  }

  clear(): void {
    this.entries.clear();
  }
}

export const sessionCardRegistry = new SessionCardRegistry();
