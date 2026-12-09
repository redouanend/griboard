// B0e: what the student typed or dropped before « Allons au tableau », kept while the account is
// created (Google leaves the page; the magic link may open in another tab): the text, the mode,
// the link in this browser's storage, the file in IndexedDB. The lesson starts at the return
// (`/?reprendre=1`), then everything is forgotten. Kept one hour at most.
import type { Mode } from "@/lib/home/mode";

export const PENDING_KEY = "griboard.demande";
export const PENDING_MAX_MS = 60 * 60_000;
export const RESUME_PARAM = "reprendre";
const DB_NAME = "griboard-demande";
const DB_STORE = "fichiers";
const FILE_ID = "fichier";

export interface PendingRequest {
  text: string;
  mode: Mode | null; // the bubble clicked, else guessed again
  link: string;
  pages: string;
  file: boolean; // a file is kept in IndexedDB
  at: number;
}

type Store = Pick<Storage, "getItem" | "setItem" | "removeItem">;

export function keepRequest(store: Store, req: Omit<PendingRequest, "at">, at = Date.now()): void {
  try {
    store.setItem(PENDING_KEY, JSON.stringify({ ...req, at }));
  } catch {
    // storage refused: the student types again
  }
}

/** The request kept (and forgotten): null when none, too old or unreadable. */
export function takeRequest(store: Store, at = Date.now()): PendingRequest | null {
  let raw: string | null = null;
  try {
    raw = store.getItem(PENDING_KEY);
    store.removeItem(PENDING_KEY);
  } catch {
    return null;
  }
  if (!raw) return null;
  try {
    const b = JSON.parse(raw) as Partial<PendingRequest>;
    if (typeof b.at !== "number" || at - b.at > PENDING_MAX_MS || at < b.at - 60_000) return null;
    return {
      text: typeof b.text === "string" ? b.text.slice(0, 20_000) : "",
      mode: b.mode === "exercise" || b.mode === "notion" || b.mode === "exam" ? b.mode : null,
      link: typeof b.link === "string" ? b.link.slice(0, 2000) : "",
      pages: typeof b.pages === "string" ? b.pages.slice(0, 60) : "",
      file: b.file === true,
      at: b.at,
    };
  } catch {
    return null;
  }
}

function openDb(): Promise<IDBDatabase> {
  return new Promise((resolve, reject) => {
    const req = indexedDB.open(DB_NAME, 1);
    req.onupgradeneeded = () => req.result.createObjectStore(DB_STORE);
    req.onsuccess = () => resolve(req.result);
    req.onerror = () => reject(req.error);
  });
}

async function withStore<T>(mode: IDBTransactionMode, run: (s: IDBObjectStore) => IDBRequest<T>): Promise<T | null> {
  if (typeof indexedDB === "undefined") return null;
  try {
    const db = await openDb();
    return await new Promise<T | null>((resolve) => {
      const tx = db.transaction(DB_STORE, mode);
      const req = run(tx.objectStore(DB_STORE));
      tx.oncomplete = () => {
        db.close();
        resolve(req.result ?? null);
      };
      tx.onerror = tx.onabort = () => {
        db.close();
        resolve(null);
      };
    });
  } catch {
    return null;
  }
}

/** The dropped file, kept in this browser (IndexedDB) during the sign-in. */
export async function keepFile(file: File): Promise<boolean> {
  return (await withStore("readwrite", (s) => s.put(file, FILE_ID))) !== null;
}

/** The file kept (and forgotten). */
export async function takeFile(): Promise<File | null> {
  const found = await withStore<unknown>("readonly", (s) => s.get(FILE_ID));
  await withStore("readwrite", (s) => s.delete(FILE_ID));
  return found instanceof Blob ? (found instanceof File ? found : new File([found], "document", { type: found.type })) : null;
}
