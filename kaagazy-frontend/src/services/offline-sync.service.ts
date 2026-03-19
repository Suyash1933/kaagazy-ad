/**
 * Offline Sync Service
 *
 * Stores pending visit mutations in IndexedDB while the device is offline,
 * then flushes them to POST /visits/sync when connectivity is restored.
 *
 * Queue item lifecycle:
 *   pending → syncing → done | conflict | failed
 */

import { API_BASE_URL } from "../constants";

// ─── Types ───────────────────────────────────────────────────────────────────

export type SyncAction = "create" | "patch" | "finalize";
export type SyncItemStatus = "pending" | "syncing" | "done" | "conflict" | "failed";

export interface SyncQueueItem {
  id: string;               // client-generated UUID (idempotency key)
  action: SyncAction;
  visitId: string | null;   // null for "create"
  payload: Record<string, unknown>;
  deviceId: string;
  clientTimestamp: string;  // ISO string
  status: SyncItemStatus;
  error?: string;
  retries: number;
}

export interface SyncBatchResult {
  synced: number;
  conflicts: number;
  failed: number;
}

// ─── IndexedDB helpers ────────────────────────────────────────────────────────

const DB_NAME    = "swasthiq_offline";
const STORE_NAME = "sync_queue";
const DB_VERSION = 1;

let _db: IDBDatabase | null = null;

function openDB(): Promise<IDBDatabase> {
  if (_db) return Promise.resolve(_db);
  return new Promise((resolve, reject) => {
    const req = indexedDB.open(DB_NAME, DB_VERSION);
    req.onupgradeneeded = () => {
      const store = req.result.createObjectStore(STORE_NAME, { keyPath: "id" });
      store.createIndex("status", "status", { unique: false });
    };
    req.onsuccess  = () => { _db = req.result; resolve(req.result); };
    req.onerror    = () => reject(req.error);
  });
}

function tx(
  db: IDBDatabase,
  mode: IDBTransactionMode,
  fn: (store: IDBObjectStore) => IDBRequest,
): Promise<unknown> {
  return new Promise((resolve, reject) => {
    const t     = db.transaction(STORE_NAME, mode);
    const store = t.objectStore(STORE_NAME);
    const req   = fn(store);
    req.onsuccess = () => resolve(req.result);
    req.onerror   = () => reject(req.error);
  });
}

// ─── Device ID ───────────────────────────────────────────────────────────────

function getDeviceId(): string {
  let id = localStorage.getItem("swasthiq_device_id");
  if (!id) {
    id = crypto.randomUUID();
    localStorage.setItem("swasthiq_device_id", id);
  }
  return id;
}

// ─── Public API ──────────────────────────────────────────────────────────────

/** Add one operation to the offline queue. */
export async function enqueue(
  action: SyncAction,
  visitId: string | null,
  payload: Record<string, unknown>,
): Promise<SyncQueueItem> {
  const db   = await openDB();
  const item: SyncQueueItem = {
    id:              crypto.randomUUID(),
    action,
    visitId,
    payload,
    deviceId:        getDeviceId(),
    clientTimestamp: new Date().toISOString(),
    status:          "pending",
    retries:         0,
  };
  await tx(db, "readwrite", store => store.put(item));
  return item;
}

/** Return all items with status "pending". */
export async function getPending(): Promise<SyncQueueItem[]> {
  const db = await openDB();
  return new Promise((resolve, reject) => {
    const t     = db.transaction(STORE_NAME, "readonly");
    const store = t.objectStore(STORE_NAME);
    const idx   = store.index("status");
    const req   = idx.getAll("pending");
    req.onsuccess = () => resolve(req.result as SyncQueueItem[]);
    req.onerror   = () => reject(req.error);
  });
}

/** Return count of pending items (used by UI indicator). */
export async function pendingCount(): Promise<number> {
  const items = await getPending();
  return items.length;
}

async function updateItem(id: string, patch: Partial<SyncQueueItem>): Promise<void> {
  const db = await openDB();
  await new Promise<void>((resolve, reject) => {
    const t     = db.transaction(STORE_NAME, "readwrite");
    const store = t.objectStore(STORE_NAME);
    const getReq = store.get(id);
    getReq.onsuccess = () => {
      const item = getReq.result as SyncQueueItem;
      if (!item) { resolve(); return; }
      const putReq = store.put({ ...item, ...patch });
      putReq.onsuccess = () => resolve();
      putReq.onerror   = () => reject(putReq.error);
    };
    getReq.onerror = () => reject(getReq.error);
  });
}

/** Flush all pending items to the server via POST /visits/sync. */
export async function flush(): Promise<SyncBatchResult> {
  const pending = await getPending();
  if (pending.length === 0) return { synced: 0, conflicts: 0, failed: 0 };

  const deviceId = getDeviceId();

  // Mark all as "syncing"
  await Promise.all(pending.map(item => updateItem(item.id, { status: "syncing" })));

  const operations = pending.map(item => ({
    client_id:        item.id,
    action:           item.action,
    visit_id:         item.visitId,
    payload:          item.payload,
    device_id:        deviceId,
    client_timestamp: item.clientTimestamp,
  }));

  let responseData: { synced: number; conflicts: number; failed: number; results: Array<{ client_id: string; success: boolean; conflict: boolean; error?: string; visit_id?: string; sync_version?: number }> };

  try {
    const token = localStorage.getItem("cognito_token") ?? "";
    const res = await fetch(`${API_BASE_URL}/visits/sync`, {
      method:  "POST",
      headers: {
        "Content-Type": "application/json",
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      body: JSON.stringify({ operations, device_id: deviceId }),
    });

    if (!res.ok) {
      // Network error or server down — revert to pending so retry happens later
      await Promise.all(pending.map(item =>
        updateItem(item.id, { status: "pending", retries: item.retries + 1 }),
      ));
      return { synced: 0, conflicts: 0, failed: pending.length };
    }

    const json = await res.json();
    responseData = json.data;
  } catch {
    // Offline again during flush
    await Promise.all(pending.map(item =>
      updateItem(item.id, { status: "pending", retries: item.retries + 1 }),
    ));
    return { synced: 0, conflicts: 0, failed: pending.length };
  }

  // Apply per-operation results
  for (const result of responseData.results) {
    if (result.success) {
      await updateItem(result.client_id, { status: "done" });
    } else if (result.conflict) {
      await updateItem(result.client_id, { status: "conflict", error: result.error });
    } else {
      await updateItem(result.client_id, { status: "failed", error: result.error });
    }
  }

  return {
    synced:    responseData.synced,
    conflicts: responseData.conflicts,
    failed:    responseData.failed,
  };
}

/** Call once at app startup to auto-flush whenever the browser comes online. */
export function setupAutoFlush(onFlush?: (result: SyncBatchResult) => void): () => void {
  const handler = async () => {
    if (!navigator.onLine) return;
    const result = await flush();
    if (onFlush && (result.synced + result.conflicts + result.failed) > 0) {
      onFlush(result);
    }
  };

  window.addEventListener("online", handler);
  // Also attempt on load if already online and queue has items
  if (navigator.onLine) handler();

  return () => window.removeEventListener("online", handler);
}
