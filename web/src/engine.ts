// Runs the Python engine (src/taxiq_money) inside the browser with Pyodide.
// Nothing a person types is sent anywhere: the maths runs on their device.

import { useEffect, useState } from "react";
import type { Kind, Result, Sign } from "./types";

const PYODIDE = "https://cdn.jsdelivr.net/pyodide/v0.26.4/full/";

export interface Engine {
  run(tool: string, args: Record<string, unknown>): Result;
  signs(): Sign[];
  kinds(): Kind[];
}

declare global {
  interface Window {
    loadPyodide?: (options: { indexURL: string }) => Promise<Pyodide>;
  }
}

interface Pyodide {
  unpackArchive(buffer: ArrayBuffer, format: string, options: { extractDir: string }): void;
  pyimport(name: string): {
    run(tool: string, args: string): string;
    scam_signs(): string;
    kinds(): string;
  };
}

function loadScript(src: string): Promise<void> {
  return new Promise((resolve, reject) => {
    const s = document.createElement("script");
    s.src = src;
    s.onload = () => resolve();
    s.onerror = () => reject(new Error("The calculator could not load. Check your internet connection and try again."));
    document.head.append(s);
  });
}

let loading: Promise<Engine> | null = null;

export function loadEngine(): Promise<Engine> {
  loading ??= (async () => {
    await loadScript(PYODIDE + "pyodide.js");
    const py = await window.loadPyodide!({ indexURL: PYODIDE });
    const zip = await fetch(import.meta.env.BASE_URL + "engine/taxiq_money.zip");
    if (!zip.ok) throw new Error("The calculator files are missing. Run: npm run engine");
    py.unpackArchive(await zip.arrayBuffer(), "zip", { extractDir: "/home/pyodide" });
    const api = py.pyimport("taxiq_money.api");
    return {
      run: (tool, args) => JSON.parse(api.run(tool, JSON.stringify(args))) as Result,
      signs: () => JSON.parse(api.scam_signs()) as Sign[],
      kinds: () => JSON.parse(api.kinds()) as Kind[],
    };
  })();
  loading.catch(() => {
    loading = null; // let the next attempt try again
  });
  return loading;
}

/** The engine once it is ready, or null while it loads. */
export function useEngine(): { engine: Engine | null; error: string | null } {
  const [engine, setEngine] = useState<Engine | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    let live = true;
    loadEngine().then(
      (e) => live && setEngine(e),
      (e: Error) => live && setError(e.message),
    );
    return () => {
      live = false;
    };
  }, []);
  return { engine, error };
}
