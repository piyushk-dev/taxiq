// A small hash router: #/ , #/s/hospital/1 , #/money , #/about.
// Hash routes work on any static host without server rewrites.

import { useEffect, useSyncExternalStore } from "react";

function subscribe(fn: () => void) {
  window.addEventListener("hashchange", fn);
  return () => window.removeEventListener("hashchange", fn);
}

/** The path parts after "#/": "#/s/hospital/1" gives ["s", "hospital", "1"]. */
export function useRoute(): string[] {
  const hash = useSyncExternalStore(subscribe, () => window.location.hash);
  return hash.replace(/^#\/?/, "").split("/").filter(Boolean);
}

export function go(path: string) {
  window.location.hash = path;
}

/** Scroll to the top when the page changes. */
export function useScrollTop(key: string) {
  useEffect(() => {
    window.scrollTo(0, 0);
  }, [key]);
}
