/**
 * useOfflineSync
 *
 * Tracks online/offline status and the number of items pending in the offline
 * queue.  Automatically flushes when the browser reconnects.
 */

import { useState, useEffect, useCallback } from "react";
import {
  flush,
  pendingCount,
  SyncBatchResult,
} from "../services/offline-sync.service";

export type SyncState = "online" | "offline" | "syncing" | "conflict";

export function useOfflineSync() {
  const [isOnline,  setIsOnline]  = useState(navigator.onLine);
  const [pending,   setPending]   = useState(0);
  const [syncState, setSyncState] = useState<SyncState>(navigator.onLine ? "online" : "offline");

  const refreshPending = useCallback(async () => {
    const n = await pendingCount();
    setPending(n);
  }, []);

  const manualFlush = useCallback(async (): Promise<SyncBatchResult> => {
    setSyncState("syncing");
    const result = await flush();
    await refreshPending();
    setSyncState(result.conflicts > 0 ? "conflict" : "online");
    return result;
  }, [refreshPending]);

  useEffect(() => {
    const onOnline = async () => {
      setIsOnline(true);
      setSyncState("syncing");
      const result = await flush();
      await refreshPending();
      setSyncState(result.conflicts > 0 ? "conflict" : "online");
    };
    const onOffline = () => {
      setIsOnline(false);
      setSyncState("offline");
    };

    window.addEventListener("online",  onOnline);
    window.addEventListener("offline", onOffline);

    // Initial count
    refreshPending();

    return () => {
      window.removeEventListener("online",  onOnline);
      window.removeEventListener("offline", onOffline);
    };
  }, [refreshPending]);

  return { isOnline, pending, syncState, manualFlush, refreshPending };
}
