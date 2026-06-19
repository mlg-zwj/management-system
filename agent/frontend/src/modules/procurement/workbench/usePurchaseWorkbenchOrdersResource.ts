"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import {
  listProcurementPurchaseOrders,
  type ProcurementPurchaseOrder,
} from "@/lib/api";

type UsePurchaseWorkbenchOrdersResourceOptions = {
  sessionId: string;
  enabled: boolean;
  defaultOpen: boolean;
};

export function usePurchaseWorkbenchOrdersResource({
  sessionId,
  enabled,
  defaultOpen,
}: UsePurchaseWorkbenchOrdersResourceOptions) {
  const [open, setOpen] = useState(defaultOpen);
  const [orders, setOrders] = useState<ProcurementPurchaseOrder[]>([]);
  const [loading, setLoading] = useState(false);
  const [syncedSessionId, setSyncedSessionId] = useState("");
  const [error, setError] = useState("");
  const orderRequestSeqRef = useRef(0);

  const loadOrders = useCallback(
    (options: { markSynced?: boolean } = {}) => {
      if (!enabled) {
        return;
      }
      const requestSeq = orderRequestSeqRef.current + 1;
      orderRequestSeqRef.current = requestSeq;
      setLoading(true);
      setError("");
      void listProcurementPurchaseOrders()
        .then((items) => {
          if (orderRequestSeqRef.current === requestSeq) {
            setOrders(items);
          }
        })
        .catch((loadError: unknown) => {
          if (orderRequestSeqRef.current === requestSeq) {
            setError(
              loadError instanceof Error ? `采购订单读取失败：${loadError.message}` : "采购订单读取失败。",
            );
          }
        })
        .finally(() => {
          if (orderRequestSeqRef.current === requestSeq) {
            setLoading(false);
            if (options.markSynced) {
              setSyncedSessionId(sessionId);
            }
          }
        });
    },
    [enabled, sessionId],
  );

  useEffect(() => {
    let cancelled = false;
    if (!enabled) {
      setOpen(false);
      setOrders([]);
      setError("");
      setLoading(false);
      setSyncedSessionId("");
      return () => {
        cancelled = true;
      };
    }
    if (!open) {
      return () => {
        cancelled = true;
      };
    }
    const requestSeq = orderRequestSeqRef.current + 1;
    orderRequestSeqRef.current = requestSeq;
    setLoading(true);
    setError("");
    void listProcurementPurchaseOrders()
      .then((items) => {
        if (!cancelled && orderRequestSeqRef.current === requestSeq) {
          setOrders(items);
        }
      })
      .catch((loadError: unknown) => {
        if (!cancelled && orderRequestSeqRef.current === requestSeq) {
          setError(
            loadError instanceof Error ? `采购订单读取失败：${loadError.message}` : "采购订单读取失败。",
          );
        }
      })
      .finally(() => {
        if (!cancelled && orderRequestSeqRef.current === requestSeq) {
          setLoading(false);
          setSyncedSessionId(sessionId);
        }
      });
    return () => {
      cancelled = true;
    };
  }, [enabled, open, sessionId]);

  useEffect(() => {
    if (defaultOpen && enabled) {
      setOpen(true);
    }
  }, [defaultOpen, enabled, sessionId]);

  const toggleOpen = useCallback(() => {
    setOpen((current) => !current);
  }, []);

  const refresh = useCallback(() => {
    loadOrders({ markSynced: true });
  }, [loadOrders]);

  const ensureOrders = useCallback(async () => {
    if (orders.length > 0) {
      return orders;
    }
    const requestSeq = orderRequestSeqRef.current + 1;
    orderRequestSeqRef.current = requestSeq;
    setLoading(true);
    setError("");
    try {
      const items = await listProcurementPurchaseOrders();
      if (orderRequestSeqRef.current === requestSeq) {
        setOrders(items);
        setSyncedSessionId(sessionId);
      }
      return items;
    } catch (loadError) {
      if (orderRequestSeqRef.current === requestSeq) {
        setError(
          loadError instanceof Error ? `采购订单读取失败：${loadError.message}` : "采购订单读取失败。",
        );
      }
      return [];
    } finally {
      if (orderRequestSeqRef.current === requestSeq) {
        setLoading(false);
      }
    }
  }, [orders, sessionId]);

  return {
    open,
    loading,
    synced: syncedSessionId === sessionId,
    error,
    orders,
    toggleOpen,
    refresh,
    ensureOrders,
  };
}
