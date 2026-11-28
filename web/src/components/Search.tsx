import { useEffect, useId, useMemo, useRef, useState } from "react";
import { go } from "../router";
import { ALL, type Situation } from "../situations";
import { Icon } from "./Icon";

function score(s: Situation, words: string[]): number {
  const title = s.title.toLowerCase();
  const rest = `${s.lead} ${s.keywords} ${s.tabs.map((t) => t.label ?? "").join(" ")}`.toLowerCase();
  let total = 0;
  for (const w of words) {
    if (title.includes(w)) total += 3;
    else if (rest.includes(w)) total += 1;
    else return 0;
  }
  return total;
}

/** Find a situation by the words people use: "room rent", "LIC", "digital arrest". */
export function Search({ onDone }: { onDone?: () => void }) {
  const [q, setQ] = useState("");
  const [open, setOpen] = useState(false);
  const [at, setAt] = useState(0);
  const input = useRef<HTMLInputElement>(null);
  const id = useId();

  const hits = useMemo(() => {
    const words = q.toLowerCase().split(/\s+/).filter(Boolean);
    if (!words.length) return [];
    return ALL.map((s) => [s, score(s, words)] as const).filter(([, n]) => n > 0).sort((a, b) => b[1] - a[1]).slice(0, 6).map(([s]) => s);
  }, [q]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const t = e.target as HTMLElement;
      if (e.key === "/" && !["INPUT", "TEXTAREA", "SELECT"].includes(t.tagName)) {
        e.preventDefault();
        input.current?.focus();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  const pick = (s: Situation) => {
    go(`/s/${s.id}`);
    setQ("");
    setOpen(false);
    input.current?.blur();
    onDone?.();
  };

  const showList = open && q.trim().length > 0;
  return (
    <div className="search" role="search">
      <Icon name="search" size={20} className="search-icon" />
      <input
        ref={input}
        type="search"
        placeholder="Search: room rent, LIC, OTP"
        aria-label="Search situations"
        role="combobox"
        aria-expanded={showList}
        aria-controls={`${id}-list`}
        aria-activedescendant={showList && hits[at] ? `${id}-${hits[at].id}` : undefined}
        value={q}
        onChange={(e) => { setQ(e.target.value); setAt(0); setOpen(true); }}
        onFocus={() => setOpen(true)}
        onBlur={() => window.setTimeout(() => setOpen(false), 150)}
        onKeyDown={(e) => {
          if (e.key === "ArrowDown") { e.preventDefault(); setAt((n) => Math.min(n + 1, hits.length - 1)); }
          else if (e.key === "ArrowUp") { e.preventDefault(); setAt((n) => Math.max(n - 1, 0)); }
          else if (e.key === "Enter" && hits[at]) { e.preventDefault(); pick(hits[at]); }
          else if (e.key === "Escape") { setQ(""); input.current?.blur(); onDone?.(); }
        }}
      />
      <kbd className="search-key" aria-hidden="true">/</kbd>
      {showList && (
        <ul className="search-list" id={`${id}-list`} role="listbox" aria-label="Situations">
          {hits.length === 0 && <li className="search-none">Nothing found. TaxIQ does not file tax returns. Try words like policy, EMI, hospital or OTP.</li>}
          {hits.map((s, i) => (
            <li key={s.id} id={`${id}-${s.id}`} role="option" aria-selected={i === at} onMouseDown={(e) => { e.preventDefault(); pick(s); }} onMouseEnter={() => setAt(i)}>
              <Icon name={s.icon} size={20} />
              <span>{s.title}</span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
