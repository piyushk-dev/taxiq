import { copyFileSync, existsSync, mkdirSync } from "node:fs";
import { resolve } from "node:path";
import { defineConfig, type Plugin } from "vite";
import react from "@vitejs/plugin-react";

// The ONNX runtime that runs the open-source scam model. transformers.js would fetch it from
// a CDN on first use (21 MB); serving it from the site itself is faster and works offline.
function onnxRuntime(): Plugin {
  return {
    name: "onnx-runtime",
    buildStart() {
      const from = resolve(import.meta.dirname, "node_modules/@huggingface/transformers/dist");
      const to = resolve(import.meta.dirname, "public/ort");
      mkdirSync(to, { recursive: true });
      for (const f of ["ort-wasm-simd-threaded.jsep.mjs", "ort-wasm-simd-threaded.jsep.wasm"]) {
        if (existsSync(resolve(from, f)) && !existsSync(resolve(to, f))) copyFileSync(resolve(from, f), resolve(to, f));
      }
    },
  };
}

// Relative base so the build works on any static host, including GitHub Pages.
export default defineConfig({
  base: "./",
  plugins: [react(), onnxRuntime()],
});
