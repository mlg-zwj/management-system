"use client";

import { useEffect, useRef, useState } from "react";

import { listBuyerTaskReceiveSites } from "@/lib/api";
import {
  BUYER_RECEIVE_SITE_FALLBACKS,
  normalizeBuyerReceiveSiteOptions,
} from "@/modules/procurement/workbench/receiveSiteHelpers";
import type { BuyerTaskReceiveSiteOption } from "@/modules/procurement/workbench/types";

type UseBuyerReceiveSitesResourceOptions = {
  enabled: boolean;
  sessionId: string;
  onLoadError: (content: string, meta: string) => void;
};

export function useBuyerReceiveSitesResource({
  enabled,
  sessionId,
  onLoadError,
}: UseBuyerReceiveSitesResourceOptions) {
  const [receiveSites, setReceiveSites] = useState<BuyerTaskReceiveSiteOption[]>(
    () => BUYER_RECEIVE_SITE_FALLBACKS,
  );
  const onLoadErrorRef = useRef(onLoadError);

  useEffect(() => {
    onLoadErrorRef.current = onLoadError;
  }, [onLoadError]);

  useEffect(() => {
    let cancelled = false;
    if (!enabled) {
      setReceiveSites(BUYER_RECEIVE_SITE_FALLBACKS);
      return () => {
        cancelled = true;
      };
    }
    void listBuyerTaskReceiveSites()
      .then((options) => {
        if (!cancelled) {
          setReceiveSites(normalizeBuyerReceiveSiteOptions(options));
        }
      })
      .catch((loadError: unknown) => {
        if (!cancelled) {
          setReceiveSites(BUYER_RECEIVE_SITE_FALLBACKS);
          onLoadErrorRef.current(
            loadError instanceof Error
              ? `ERP 收货点读取失败，暂用本地兜底：${loadError.message}`
              : "ERP 收货点读取失败，暂用本地兜底。",
            "拆单收货点",
          );
        }
      });
    return () => {
      cancelled = true;
    };
  }, [enabled, sessionId]);

  return receiveSites;
}
