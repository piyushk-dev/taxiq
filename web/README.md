# TaxIQ web app

React, Vite and TypeScript. The Python engine in `src/taxiq_money` runs inside the browser with Pyodide. The open-source scam model (all-MiniLM-L6-v2) runs with transformers.js; `python scripts/train_models.py` copies it into `public/models`, and Vite copies its ONNX runtime into `public/ort`, so the site serves both itself. Without them it loads them from Hugging Face. The build is a static site.

## Run it

```bash
cd web
npm install
npm run engine      # packs src/taxiq_money into public/engine/ (needs Python)
npm run dev         # http://localhost:8791
```

The first visit downloads Pyodide (about 10 MB) from jsDelivr. The browser caches it after that.

## Build and deploy

```bash
npm run engine
npm run build       # type-checks, then writes dist/
```

`dist/` works on any static host (GitHub Pages, Netlify). Routes use the URL hash, so the host needs no rewrites. CI builds it on every push.

## Where things are

| Path | What it holds |
| --- | --- |
| `src/situations.ts` | Every situation: title, icon, tabs, fields, the engine tool, a worked example, what to fill from My money |
| `src/pages/` | Home, a situation, My money, About |
| `src/components/` | Form fields, the answer card, the chart, header, footer, dialog and toast |
| `src/engine.ts` | Loads Pyodide and the engine; `useEngine()` for components |
| `src/store.ts` | The money file (localStorage) and form drafts (sessionStorage) |
| `src/styles.css` | The design: tokens at the top, then each part of the page |

To add a situation, add an entry to `src/situations.ts` and a tool to `src/taxiq_money/api.py`. The form and the answer need no new code.

Icons come from Feather (MIT licence).
