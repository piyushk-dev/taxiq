import { useDeferredValue, useEffect, useMemo, useRef, useState, type RefObject } from "react";
import { AnswerDetails, AnswerSummary } from "../components/AnswerCard";
import { Field } from "../components/Fields";
import { Icon } from "../components/Icon";
import { Spinner, useToast } from "../components/Layout";
import { useEngine } from "../engine";
import { rangeFor } from "../ranges";
import { useScamModel } from "../textModel";
import { group, parse } from "../format";
import { go, routeValues } from "../router";
import type { FieldSpec, Prefill, Situation as S, Tab } from "../situations";
import { loadDraft, saveDraft, useMoneyFile, type Values } from "../store";
import type { Answer, MoneyFile, Tone } from "../types";

type Row = Record<string, string>;

function prefillValues(s: S, file: MoneyFile): { values: Values; filled: Set<string> } {
  const sum = (kinds: string[]) => file.items.filter((i) => kinds.includes(i.kind)).reduce((t, i) => t + (i.value ?? 0), 0);
  const health = file.items.find((i) => i.kind === "health_cover");
  const known: Record<Exclude<Prefill, "debts">, number> = {
    take_home: file.monthly.take_home ?? 0,
    essentials: file.monthly.essentials ?? 0,
    liquid: sum(["bank", "fd"]),
    card_balance: sum(["credit_card"]),
    health_sum: health?.value ?? 0,
  };
  const values: Values = {};
  const filled = new Set<string>();
  for (const tab of s.tabs) {
    for (const [name, spec] of Object.entries(tab.fields)) {
      if (!spec.from || name in values) continue;
      if (spec.from === "debts") {
        const debts = file.items.filter((i) => ["credit_card", "other_loan", "home_loan"].includes(i.kind));
        if (debts.length) {
          values[name] = debts.map((d) => ({
            name: d.name ?? "",
            kind: d.kind === "credit_card" ? "card" : "loan",
            balance: group(d.value),
            rate: d.rate != null ? String(d.rate) : "",
            min_payment: d.emi ? group(d.emi) : "",
          }));
          filled.add(name);
        }
      } else if (known[spec.from] > 0) {
        values[name] = group(known[spec.from]);
        filled.add(name);
      }
    }
  }
  return { values, filled };
}

/** Values another answer passed in the link, such as the amount that is safe to save. */
function linkedValues(s: S): Values {
  const params = routeValues();
  const values: Values = {};
  for (const tab of s.tabs) {
    for (const [name, spec] of Object.entries(tab.fields)) {
      const v = params.get(name);
      if (v == null || name in values) continue;
      values[name] = spec.type === "money" && !Number.isNaN(Number(v)) ? group(Number(v)) : v;
    }
  }
  return values;
}

function validate(tab: Tab, values: Values): Record<string, string> {
  const errors: Record<string, string> = {};
  for (const [name, spec] of Object.entries(tab.fields)) {
    const v = values[name] ?? ("value" in spec ? spec.value : undefined);
    if (spec.type === "checks" && !((v as string[]) ?? []).length) {
      errors[name] = `Tick at least one under ${spec.label.toLowerCase()}.`;
    } else if (spec.type === "signs" && !((v as string[]) ?? []).length && !values.already_paid) {
      errors[name] = "Tick what happened.";
    } else if (spec.type === "longtext" && !spec.optional && !String(v ?? "").trim()) {
      errors[name] = `Paste ${spec.label.toLowerCase()}.`;
    } else if (spec.type === "select" && !spec.optional && (v === "" || v == null)) {
      errors[name] = `Choose ${spec.label.toLowerCase()}.`;
    } else if (spec.type === "money" || spec.type === "number" || spec.type === "percent") {
      const n = parse(v as string);
      if (n == null && !spec.optional) errors[name] = `Enter ${spec.label.toLowerCase()}.`;
      else if (n != null && Number.isNaN(n)) errors[name] = "Enter a number, for example 25000.";
    } else if (spec.type === "list") {
      const rows = ((v as Row[]) ?? []).filter((r) => Object.entries(r).some(([k, x]) => k !== "kind" && String(x ?? "").trim()));
      if (!rows.length) {
        errors[name] = `Add at least one ${spec.columns.some((c) => c.name === "kind") ? "loan or card" : "row"}.`;
        continue;
      }
      for (const r of rows) {
        const loan = (r.kind ?? "card") === "loan";
        for (const c of spec.columns) {
          if (c.type === "text" || c.type === "select") continue;
          if ("loanOnly" in c && c.loanOnly && !loan) continue;
          if (parse(r[c.name]) == null || Number.isNaN(parse(r[c.name]))) {
            errors[name] = `Fill in ${c.name === "rate" ? (loan ? "the yearly rate" : "the monthly rate") : c.label.toLowerCase()} for ${r.name || "each row"}.`;
            break;
          }
        }
        if (errors[name]) break;
      }
    }
  }
  return errors;
}

function collect(tab: Tab, values: Values, file: MoneyFile): Record<string, unknown> {
  const args: Record<string, unknown> = {};
  for (const [name, spec] of Object.entries(tab.fields)) {
    const v = values[name] ?? ("value" in spec ? spec.value : undefined);
    switch (spec.type) {
      case "money": case "number": case "percent": {
        const n = parse(v as string);
        if (n != null) args[name] = n;
        break;
      }
      case "check": args[name] = !!v; break;
      case "checks": case "signs": args[name] = (v as string[]) ?? []; break;
      case "select": args[name] = Number.isNaN(Number(v)) ? v : Number(v); break;
      case "person": if (v) args.items = file.items.filter((i) => i.owner === v); break;
      case "list":
        args[name] = ((v as Row[]) ?? [])
          .filter((r) => Object.entries(r).some(([k, x]) => k !== "kind" && String(x ?? "").trim()))
          .map((r) => Object.fromEntries(spec.columns.map((c) => [c.name,
            c.type === "text" ? (r[c.name] ?? "") : c.type === "select" ? (r[c.name] ?? c.options[0][0]) : parse(r[c.name])])));
        break;
      default: if (v) args[name] = v;
    }
  }
  return args;
}

/** What the person entered, as label and text, for the printed copy. */
function entered(tab: Tab, values: Values): [string, string][] {
  const out: [string, string][] = [];
  for (const [name, spec] of Object.entries(tab.fields)) {
    const v = values[name] ?? ("value" in spec ? spec.value : undefined);
    if (v == null || v === "" || v === false) continue;
    if (spec.type === "money") out.push([spec.label, `₹${v}`]);
    else if (spec.type === "percent") out.push([spec.label, `${v}%`]);
    else if (spec.type === "number" || spec.type === "text" || spec.type === "date") out.push([spec.label, String(v)]);
    else if (spec.type === "longtext") {
      const text = String(v).trim();
      out.push([spec.label, text.length <= 400 ? text : `${text.split("\n").filter((l) => l.trim()).length} rows pasted`]);
    }
    else if (spec.type === "select") out.push([spec.label, spec.options.find(([k]) => k === String(v))?.[1] ?? String(v)]);
    else if (spec.type === "check") out.push([spec.label, "Yes"]);
    else if (spec.type === "list") {
      for (const r of v as Row[]) {
        const cells = spec.columns.filter((c) => r[c.name]).map((c) => (c.type === "money" ? `₹${r[c.name]}` : c.type === "percent" ? `${r[c.name]}%` : c.type === "select" ? c.options.find(([k]) => k === r[c.name])?.[1] ?? r[c.name] : r[c.name]));
        if (cells.length) out.push([spec.label, cells.join(", ")]);
      }
    }
  }
  return out;
}

/** Keep the answer in view beside the sliders, but only when all of it fits on the screen. */
function useFits(ref: RefObject<HTMLElement | null>, shown: boolean): boolean {
  const [fits, setFits] = useState(false);
  useEffect(() => {
    const check = () => setFits(!!ref.current && ref.current.offsetHeight + 130 < window.innerHeight);
    const ro = new ResizeObserver(check);
    const el = ref.current;
    if (el) ro.observe(el);
    window.addEventListener("resize", check);
    check();
    return () => { ro.disconnect(); window.removeEventListener("resize", check); };
  }, [ref, shown]);
  return fits;
}

/** Sample numbers for every tab of a situation. The first tab wins where names repeat. */
function sampleValues(s: S): Values {
  const out: Values = {};
  for (const t of [...s.tabs].reverse()) Object.assign(out, t.example ?? {});
  return out;
}

const same = (a: unknown, b: unknown) => JSON.stringify(a ?? null) === JSON.stringify(b ?? null);

/** Names of the boxes still empty, for the prompt beside the form. */
function missing(tab: Tab, errors: Record<string, string>): string[] {
  return Object.keys(errors).map((n) => tab.fields[n].label.toLowerCase());
}

const NUMERIC = new Set(["money", "number", "percent"]);

const TONE_ICON: Record<Tone, "checkCircle" | "alert" | "octagon" | "info"> = { good: "checkCircle", warn: "alert", bad: "octagon", neutral: "info" };
const TONE_LABEL: Record<Tone, string> = { good: "Looks fine", warn: "Check this", bad: "Act now", neutral: "Your answer" };

/** On a phone the answer sits below the sliders. This bar shows it while the person drags. */
function ResultBar({ answer, sample, target }: { answer: Answer; sample: boolean; target: RefObject<HTMLElement | null> }) {
  const [hidden, setHidden] = useState(true);
  useEffect(() => {
    const el = target.current;
    if (!el) return;
    const io = new IntersectionObserver(([e]) => setHidden(e.isIntersecting || e.boundingClientRect.top < 0));
    io.observe(el);
    return () => io.disconnect();
  }, [target]);
  // Room under the form, so the bar never covers the last boxes.
  useEffect(() => {
    document.body.classList.toggle("has-result-bar", !hidden);
    return () => document.body.classList.remove("has-result-bar");
  }, [hidden]);
  if (hidden) return null;
  const tone = sample ? "neutral" : answer.tone;
  return (
    <div className={`result-bar tone-${tone} no-print`}>
      <Icon name={TONE_ICON[tone]} size={20} />
      <p><strong>{sample ? "Sample answer" : TONE_LABEL[tone]}.</strong> {typeof answer.data?.short === "string" ? answer.data.short : answer.headline}</p>
      <button type="button" className="btn btn-primary" onClick={() => target.current?.scrollIntoView({ behavior: "smooth", block: "start" })}>See answer</button>
    </div>
  );
}

export function Situation({ situation: s, tabIndex }: { situation: S; tabIndex: number }) {
  const [file] = useMoneyFile();
  const { engine, error: engineError } = useEngine();
  const toast = useToast();
  const tab = s.tabs[Math.min(tabIndex, s.tabs.length - 1)];
  const sample = useMemo(() => sampleValues(s), [s]);
  const prefill = useMemo(() => prefillValues(s, file), [s, file]);
  const linked = useMemo(() => linkedValues(s), [s]);
  const start = useMemo(() => ({ ...sample, ...prefill.values, ...linked }), [sample, prefill, linked]);
  const [values, setValues] = useState<Values>(() => (Object.keys(linked).length ? null : loadDraft(s.id)) ?? start);
  const [filled, setFilled] = useState<Set<string>>(() => (loadDraft(s.id) && !Object.keys(linked).length ? new Set() : new Set(prefill.filled)));
  const [touched, setTouched] = useState<Set<string>>(new Set());
  const [more, setMore] = useState(false);
  const answerRef = useRef<HTMLDivElement>(null);
  const stickyRef = useRef<HTMLDivElement>(null);
  const formRef = useRef<HTMLFormElement>(null);

  // Pasted statements and messages are never saved: on a shared phone, the next person could read them.
  useEffect(() => {
    const keep = Object.fromEntries(Object.entries(values).filter(([n]) => !s.tabs.some((t) => t.fields[n]?.type === "longtext")));
    saveDraft(s.id, same(values, start) || !Object.keys(keep).length ? null : keep);
  }, [s.id, values, start]); // eslint-disable-line react-hooks/exhaustive-deps

  // The minimum-due tab starts from the first card in the payoff plan.
  useEffect(() => {
    if (tab.tool !== "card_minimum" || touched.has("outstanding") || filled.has("outstanding")) return;
    const card = ((values.debts as Row[] | undefined) ?? []).find((r) => (r.kind ?? "card") === "card" && parse(r.balance));
    if (!card || (same(values.outstanding, card.balance) && same(values.monthly_rate_pct, card.rate))) return;
    setValues((v) => ({ ...v, outstanding: card.balance, monthly_rate_pct: card.rate || v.monthly_rate_pct }));
  }, [tab.tool]); // eslint-disable-line react-hooks/exhaustive-deps

  const set = (name: string, v: unknown) => {
    setValues((old) => {
      const next = { ...old, [name]: v };
      // The first change ends the sample. Sample numbers on the other tabs, optional extras such as bill parts,
      // and every sample box on a tab that says what happened must not mix into your own answer.
      if (touched.size === 0) {
        for (const n of Object.keys(sample)) {
          if (n === name || filled.has(n) || !same(old[n], sample[n])) continue;
          const here = tab.fields[n];
          if (!here || here.optional || tab.facts) delete next[n];
        }
      }
      return next;
    });
    setFilled((old) => { const n = new Set(old); n.delete(name); return n; });
    setTouched((old) => new Set(old).add(name));
  };

  const deferred = useDeferredValue(values);
  const errors = useMemo(() => validate(tab, deferred), [tab, deferred]);
  const ready = Object.keys(errors).length === 0;
  const message = tab.tool === "message_check" ? String(deferred.text ?? "") : "";
  const openModel = useScamModel(message, tab.tool === "message_check");
  const result = useMemo(() => {
    if (!engine || !ready) return null;
    const args = collect(tab, deferred, file);
    if (openModel.score != null) args.model_score = openModel.score;
    return engine.run(tab.tool, args);
  }, [engine, ready, tab, deferred, file, openModel.score]);
  const answer = result && !("error" in result) ? result : null;
  const fits = useFits(stickyRef, !!answer);
  const isSample = !!tab.example && filled.size === 0 && Object.keys(tab.fields).every((n) => same(values[n], sample[n]));
  // After your first change, boxes that still hold a sample number are marked, so none passes as yours.
  const sampleLeft = isSample ? [] : Object.entries(tab.fields)
    .filter(([n, f]) => NUMERIC.has(f.type) && !touched.has(n) && !filled.has(n) && n in sample && values[n] !== "" && same(values[n], sample[n]))
    .map(([n]) => n);

  const fields = Object.entries(tab.fields) as [string, FieldSpec][];
  const main = fields.filter(([, f]) => !f.more);
  const extra = fields.filter(([, f]) => f.more);
  const extraFilled = extra.some(([n]) => values[n] != null && values[n] !== "" && values[n] !== false);
  const showMore = more || extraFilled;
  const shown = (name: string) => {
    const v = values[name];
    const unreadable = typeof v === "string" && Number.isNaN(parse(v));
    return touched.has(name) || unreadable ? errors[name] : undefined;
  };

  const startAgain = () => {
    const before = { values, filled, touched };
    setValues({ ...prefill.values });
    setFilled(new Set(prefill.filled));
    setTouched(new Set(["*"])); // empty boxes are yours to fill, not a sample
    toast({ text: "Cleared. Type your own numbers.", undo: () => { setValues(before.values); setFilled(before.filled); setTouched(before.touched); } });
  };
  const sampleText = fields.some(([, f]) => f.type === "longtext")
    ? "This is a sample. Paste your own to replace it."
    : fields.some(([n, f]) => (f.type === "money" || f.type === "number" || f.type === "percent") && rangeFor(n))
      ? "Sample numbers. Move the sliders or type your own."
      : "A sample. Change it to match what happened to you.";

  const toForm = () => formRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });
  const signs = useMemo(() => engine?.signs() ?? [], [engine]);
  const render = ([name, spec]: [string, FieldSpec]) => (
    <Field key={name} name={name} spec={spec} value={values[name] ?? ("value" in spec ? spec.value : undefined)} onChange={(v) => set(name, v)}
      error={shown(name)} filled={filled.has(name)} sample={sampleLeft.includes(name)} signs={signs} people={file.people} />
  );
  const bills = tab.tool === "hospital_bill" || tab.tool === "claim_cut";
  const ticks = fields.some(([, f]) => f.type === "signs" || f.type === "checks");
  const changed = !same(values, start);

  return (
    <div className="wrap situation">
      <a className="back no-print" href="#/"><Icon name="arrowLeft" size={18} /> All situations</a>
      <header className="page-head">
        <span className="head-icon" aria-hidden="true"><Icon name={s.icon} size={28} /></span>
        <div>
          <h1>{s.title}</h1>
          <p className="lead">{s.lead}</p>
        </div>
      </header>

      {s.tabs.length > 1 && (
        <div className="tabs no-print" role="tablist" aria-label={`What to work out for: ${s.title}`}>
          {s.tabs.map((t, i) => (
            <button key={t.tool} type="button" role="tab" aria-selected={t === tab} aria-label={t.label} onClick={() => go(`/s/${s.id}${i ? `/${i}` : ""}`)}>
              <span className="long" aria-hidden="true">{t.label}</span>
              <span className="short" aria-hidden="true">{t.short ?? t.label}</span>
            </button>
          ))}
        </div>
      )}

      <div className={isSample && fields.some(([, f]) => f.type === "longtext") ? "calc answer-first" : "calc"}>
        <form ref={formRef} className="calc-inputs no-print" noValidate onSubmit={(e) => e.preventDefault()}>
          {tab.notice && (
            <p className="notice" role="note">
              <span>{tab.notice.text}</span>
              <a className="btn" href={tab.notice.href}><Icon name="phone" size={18} /> {tab.notice.link}</a>
            </p>
          )}
          {(isSample || changed) && (
            <div className="calc-top">
              {isSample && <p className="sample-note"><Icon name="info" size={18} /> {sampleText}</p>}
              {changed && <button type="button" className="btn btn-quiet btn-small" onClick={startAgain}>Clear all</button>}
            </div>
          )}
          <div className="fields">{main.map(render)}</div>
          {tab.tool === "message_check" && (
            <p className={`model-status ${openModel.status}`}>
              {openModel.status === "loading" && <><span className="dot" aria-hidden="true" /> Loading the open-source model (about 23 MB, once)</>}
              {openModel.status === "ready" && <><Icon name="checkCircle" size={16} /> Open-source model ready. Both models score your message.</>}
              {openModel.status === "failed" && <>The open-source model could not load. TaxIQ's own model scores the message alone.</>}
            </p>
          )}
          {extra.length > 0 && (
            <>
              {!showMore && (
                <button type="button" className="more-btn" onClick={() => setMore(true)}>
                  <Icon name="plus" size={18} /> {bills ? "Add the bill parts for an exact answer" : "Add more detail"}
                </button>
              )}
              {showMore && <div className="fields more">{extra.map(render)}</div>}
            </>
          )}
        </form>

        <div className={`calc-answer tone-${answer && !isSample ? answer.tone : "neutral"}`} ref={answerRef} aria-live="polite">
          {!engine && !engineError && <Spinner label="Getting the calculator ready" />}
          {engineError && <p className="form-error">{engineError}</p>}
          {engine && !ready && (
            <div className="calc-prompt">
              <Icon name={ticks ? "checkCircle" : "edit"} size={26} />
              <p>{ticks ? "Tick what applies. The answer shows here as you go." : `To see your answer, fill in ${missing(tab, errors).join(", ")}.`}</p>
            </div>
          )}
          {result && "error" in result && <p className="form-error" role="alert">{result.error}</p>}
          {answer && (
            <div ref={stickyRef} className={fits ? "calc-sticky fits" : "calc-sticky"}>
              {sampleLeft.length > 0 && (
                <p className="sample-left"><Icon name="info" size={18} /> Still sample numbers: {sampleLeft.map((n) => tab.fields[n].label.toLowerCase()).join(", ")}. Change them to yours.</p>
              )}
              <AnswerSummary answer={answer} sample={isSample} onEdit={toForm} split
                editLabel={fields.some(([, f]) => f.type === "longtext") ? "Change what you pasted" : undefined} />
            </div>
          )}
        </div>
      </div>

      {answer && (
        <div className="details">
          <div className="print-only print-head">
            <strong>{s.title}</strong>
            <span>TaxIQ, {new Date().toLocaleDateString("en-IN", { day: "numeric", month: "long", year: "numeric" })}</span>
          </div>
          <AnswerDetails answer={answer} sample={isSample} inputs={isSample ? undefined : entered(tab, values)} split />
        </div>
      )}
      {answer && <ResultBar answer={answer} sample={isSample} target={answerRef} />}
    </div>
  );
}
