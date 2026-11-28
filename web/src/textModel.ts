// The open-source sentence model for the scam check: all-MiniLM-L6-v2, run in the browser
// with transformers.js. It turns a message into 384 numbers; a logistic regression trained
// on Indian scam and genuine messages (scripts/train_models.py) turns those into a score.
// The model (about 23 MB) and its runtime download once and the browser keeps them.

import { useEffect, useState } from "react";

interface Head {
  model: string;
  dtype: "q8";
  bias: number;
  weights: number[];
}

type Scorer = (text: string) => Promise<number>;

let loading: Promise<Scorer> | null = null;

function loadScorer(): Promise<Scorer> {
  loading ??= (async () => {
    const [{ pipeline, env }, head] = await Promise.all([
      import("@huggingface/transformers"),
      fetch(import.meta.env.BASE_URL + "models/scam-minilm.json").then((r) => {
        if (!r.ok) throw new Error("The scam model file is missing.");
        return r.json() as Promise<Head>;
      }),
    ]);
    // Model files and the ONNX runtime come from this site when it has them (web/public/models,
    // web/public/ort), and from Hugging Face and its CDN when it does not.
    const base = new URL(import.meta.env.BASE_URL, location.href).href;
    env.allowLocalModels = true;
    env.localModelPath = base + "models/";
    const ort = await fetch(base + "ort/ort-wasm-simd-threaded.jsep.wasm", { method: "HEAD" }).then((r) => r.ok, () => false);
    if (ort && env.backends.onnx.wasm) env.backends.onnx.wasm.wasmPaths = base + "ort/";
    const extract = await pipeline("feature-extraction", head.model, { dtype: head.dtype });
    return async (text: string) => {
      const out = await extract(text, { pooling: "mean", normalize: true });
      const v = out.data as Float32Array;
      let z = head.bias;
      for (let i = 0; i < v.length; i++) z += v[i] * head.weights[i];
      return 1 / (1 + Math.exp(-z));
    };
  })();
  loading.catch(() => {
    loading = null; // let the next visit try again
  });
  return loading;
}

export type ModelStatus = "off" | "loading" | "ready" | "failed";

/** The open-source model's scam score for `text`, once the model has loaded. */
export function useScamModel(text: string, on: boolean): { score: number | null; status: ModelStatus } {
  const [status, setStatus] = useState<ModelStatus>("off");
  const [scored, setScored] = useState<{ text: string; score: number } | null>(null);
  const clean = text.trim();

  useEffect(() => {
    if (!on) return;
    let live = true;
    setStatus((s) => (s === "ready" ? s : "loading"));
    loadScorer().then(
      () => live && setStatus("ready"),
      () => live && setStatus("failed"),
    );
    return () => {
      live = false;
    };
  }, [on]);

  useEffect(() => {
    if (!on || status !== "ready" || clean.length < 12) return;
    let live = true;
    const wait = window.setTimeout(() => {
      loadScorer()
        .then((score) => score(clean))
        .then((s) => live && setScored({ text: clean, score: s }), () => live && setStatus("failed"));
    }, 250); // wait for a pause in typing
    return () => {
      live = false;
      clearTimeout(wait);
    };
  }, [on, status, clean]);

  return { score: scored && scored.text === clean ? scored.score : null, status };
}
