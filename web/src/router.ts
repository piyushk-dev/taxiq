// A small hash router: #/ , #/s/hospital/1 , #/money , #/about. An answer can pass values: #/s/invest?monthly_amount=12500.
// Hash routes work on any static host without server rewrites.

import { useEffect, useSyncExternalStore } from "react";

function subscribe(fn: () => void) {
  window.addEventListener("hashchange", fn);
  return () => window.removeEventListener("hashchange", fn);
}

/** The path parts after "#/": "#/s/hospital/1" gives ["s", "hospital", "1"]. */
export function useRoute(): string[] {
  const hash = useSyncExternalStore(subscribe, () => window.location.hash);
  return hash.replace(/^#\/?/, "").split("?")[0].split("/").filter(Boolean);
}

/** Values passed after "?" in the hash, for example "#/s/invest?monthly_amount=12500" from another answer. */
export function routeValues(): URLSearchParams {
  const hash = window.location.hash;
  const at = hash.indexOf("?");
  return new URLSearchParams(at < 0 ? "" : hash.slice(at + 1));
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
