import { createContext, useCallback, useContext, useEffect, useRef, useState, type ReactNode } from "react";
import { GROUPS } from "../situations";
import { Icon, Logo } from "./Icon";
import { Search } from "./Search";

const REPO = "https://github.com/piyushk-dev/taxiq";

// The features most people come for, as Groww lists its products. Everything else is under More.
const MAIN: [string, string][] = [
  ["forecast", "Money forecast"],
  ["invest", "Investing"],
  ["scam", "Scam check"],
  ["hospital", "Hospital bills"],
  ["debts", "Loans and cards"],
];

export function Header({ page, current }: { page: string; current?: string }) {
  const [searching, setSearching] = useState(false);
  const [menu, setMenu] = useState(false);
  const box = useRef<HTMLElement>(null);

  useEffect(() => { setMenu(false); setSearching(false); }, [page, current]);
  useEffect(() => {
    if (!menu) return;
    const away = (e: MouseEvent) => { if (!box.current?.contains(e.target as Node)) setMenu(false); };
    const esc = (e: KeyboardEvent) => { if (e.key === "Escape") setMenu(false); };
    document.addEventListener("mousedown", away);
    window.addEventListener("keydown", esc);
    return () => { document.removeEventListener("mousedown", away); window.removeEventListener("keydown", esc); };
  }, [menu]);

  const inMore = current && !MAIN.some(([id]) => id === current);
  return (
    <header ref={box} className={`site-header${searching ? " searching" : ""}${menu ? " menu-open" : ""}`}>
      <div className="wrap header-inner">
        <Logo />
        <nav aria-label="Main" className="main-nav">
          {MAIN.map(([id, label], i) => (
            <a key={id} href={`#/s/${id}`} className={`nav-link n${i}`} aria-current={current === id ? "page" : undefined}>{label}</a>
          ))}
          <button type="button" className={`nav-link nav-more${inMore ? " here" : ""}`} aria-expanded={menu} aria-controls="all-situations" onClick={() => setMenu(!menu)}>
            More <Icon name="chevronDown" size={18} className={menu ? "turned" : ""} />
          </button>
        </nav>
        <div className="header-search">
          <Search onDone={() => setSearching(false)} />
        </div>
        <a className="btn btn-primary nav-money" href="#/money" aria-current={page === "money" ? "page" : undefined}>My money</a>
        <button type="button" className="icon-btn search-toggle" aria-label={searching ? "Close search" : "Search situations"} aria-expanded={searching}
          onClick={() => {
            setSearching(!searching);
            setMenu(false);
            if (!searching) window.setTimeout(() => document.querySelector<HTMLInputElement>(".header-search input")?.focus(), 0);
          }}>
          <Icon name={searching ? "x" : "search"} size={22} />
        </button>
        <button type="button" className="icon-btn menu-toggle" aria-label={menu ? "Close menu" : "Menu"} aria-expanded={menu} aria-controls="all-situations"
          onClick={() => { setMenu(!menu); setSearching(false); }}>
          <Icon name={menu ? "x" : "menu"} size={24} />
        </button>
      </div>
      {menu && (
        <div className="mega" id="all-situations">
          <div className="wrap">
            <div className="mega-grid">
              {GROUPS.map((g) => (
                <div key={g.title}>
                  <h2>{g.title}</h2>
                  <ul>
                    {g.situations.map((s) => (
                      <li key={s.id}>
                        <a href={`#/s/${s.id}`} aria-current={current === s.id ? "page" : undefined}>
                          <span className="mega-icon"><Icon name={s.icon} size={18} /></span>{s.title}
                        </a>
                      </li>
                    ))}
                  </ul>
                </div>
              ))}
            </div>
            <div className="mega-foot">
              <a href="#/money">My money</a>
              <a href="#/about">How TaxIQ works</a>
            </div>
          </div>
        </div>
      )}
    </header>
  );
}

const HELP: [string, string, string][] = [
  ["Lost money to fraud", "Call 1930", "tel:1930"],
  ["Report cyber fraud", "cybercrime.gov.in", "https://cybercrime.gov.in"],
  ["Insurance complaints", "Bima Bharosa", "https://bimabharosa.irdai.gov.in"],
  ["Bank and loan complaints", "RBI CMS", "https://cms.rbi.org.in"],
  ["Investment complaints", "SEBI SCORES", "https://scores.sebi.gov.in"],
];

export function Footer() {
  return (
    <footer className="site-footer no-print">
      <div className="wrap">
        <div className="footer-grid">
          <div className="footer-brand">
            <Logo />
            <p>TaxIQ forecasts spending, savings and investments, and checks hospital bills, loans and scam messages for Indian families. An open-source mini project at IIIT Lucknow.</p>
          </div>
          {GROUPS.map((g) => (
            <nav key={g.title} aria-label={g.title}>
              <h2>{g.title}</h2>
              <ul>{g.situations.map((s) => <li key={s.id}><a href={`#/s/${s.id}`}>{s.title}</a></li>)}</ul>
            </nav>
          ))}
          <nav aria-label="Get help">
            <h2>Get help</h2>
            <ul className="help">
              {HELP.map(([what, name, href]) => (
                <li key={name}><span>{what}</span><a href={href} {...(href.startsWith("http") ? { target: "_blank", rel: "noopener noreferrer" } : {})}>{name}</a></li>
              ))}
            </ul>
          </nav>
        </div>
        <div className="footer-base">
          <p>Rules last checked in November 2026.</p>
          <p className="footer-links">
            <a href="#/about">How TaxIQ works</a>
            <a href="#/money">My money</a>
            <a href={REPO} target="_blank" rel="noopener noreferrer">Code on GitHub</a>
          </p>
        </div>
      </div>
    </footer>
  );
}

// ---------- undo toast ----------

interface ToastMsg { text: string; undo?: () => void }
const ToastContext = createContext<(t: ToastMsg) => void>(() => {});
export const useToast = () => useContext(ToastContext);

export function ToastProvider({ children }: { children: ReactNode }) {
  const [msg, setMsg] = useState<ToastMsg | null>(null);
  const timer = useRef<number>(0);
  const show = useCallback((t: ToastMsg) => {
    window.clearTimeout(timer.current);
    setMsg(t);
    timer.current = window.setTimeout(() => setMsg(null), 6000);
  }, []);
  return (
    <ToastContext.Provider value={show}>
      {children}
      <div className="toast-zone" role="status" aria-live="polite">
        {msg && (
          <div className="toast">
            <span>{msg.text}</span>
            {msg.undo && <button type="button" onClick={() => { msg.undo?.(); setMsg(null); }}>Undo</button>}
          </div>
        )}
      </div>
    </ToastContext.Provider>
  );
}

// ---------- confirm dialog ----------

export function Confirm({ title, body, confirm, onConfirm, onCancel }: { title: string; body: string; confirm: string; onConfirm: () => void; onCancel: () => void }) {
  const button = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    button.current?.focus();
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && onCancel();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onCancel]);
  return (
    <div className="overlay" onClick={onCancel}>
      <div className="dialog" role="alertdialog" aria-modal="true" aria-labelledby="dialog-title" aria-describedby="dialog-body" onClick={(e) => e.stopPropagation()}>
        <h2 id="dialog-title">{title}</h2>
        <p id="dialog-body">{body}</p>
        <div className="dialog-actions">
          <button type="button" className="btn btn-quiet" onClick={onCancel}>Cancel</button>
          <button type="button" className="btn btn-danger" ref={button} onClick={onConfirm}>{confirm}</button>
        </div>
      </div>
    </div>
  );
}

export function Spinner({ label }: { label: string }) {
  return (
    <span className="spinner-row" role="status">
      <span className="spinner" aria-hidden="true" />
      {label}
    </span>
  );
}
