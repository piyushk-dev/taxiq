// The family money file lives in this browser's storage. Form drafts live for the session.

import { useCallback, useSyncExternalStore } from "react";
import type { MoneyFile } from "./types";

const FILE_KEY = "taxiq.money";
const DRAFT_KEY = "taxiq.drafts";

export function blankFile(): MoneyFile {
  return { schema: "taxiq/v1", people: [{ id: "p1", name: "You", relation: "self" }], items: [], monthly: {} };
}

function read(): MoneyFile {
  try {
    const f = JSON.parse(localStorage.getItem(FILE_KEY) ?? "null");
    return f && f.schema === "taxiq/v1" ? f : blankFile();
  } catch {
    return blankFile();
  }
}

let current = read();
const listeners = new Set<() => void>();

function subscribe(fn: () => void) {
  listeners.add(fn);
  const onStorage = (e: StorageEvent) => {
    if (e.key === FILE_KEY) {
      current = read();
      fn();
    }
  };
  window.addEventListener("storage", onStorage);
  return () => {
    listeners.delete(fn);
    window.removeEventListener("storage", onStorage);
  };
}

export function saveFile(next: MoneyFile) {
  current = next;
  localStorage.setItem(FILE_KEY, JSON.stringify(next));
  listeners.forEach((fn) => fn());
}

export function useMoneyFile(): [MoneyFile, (update: (f: MoneyFile) => MoneyFile) => void] {
  const file = useSyncExternalStore(subscribe, () => current);
  const update = useCallback((fn: (f: MoneyFile) => MoneyFile) => saveFile(fn(current)), []);
  return [file, update];
}

export const newId = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 6);

export type Values = Record<string, unknown>;

export function loadDraft(id: string): Values | null {
  try {
    return JSON.parse(sessionStorage.getItem(DRAFT_KEY) ?? "{}")[id] ?? null;
  } catch {
    return null;
  }
}

export function saveDraft(id: string, values: Values | null) {
  let all: Record<string, Values> = {};
  try {
    all = JSON.parse(sessionStorage.getItem(DRAFT_KEY) ?? "{}");
  } catch {
    all = {};
  }
  if (values) all[id] = values;
  else delete all[id];
  sessionStorage.setItem(DRAFT_KEY, JSON.stringify(all));
}
