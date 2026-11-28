import type { ChangeEvent, ReactNode } from "react";
import { group, parse } from "../format";
import { fillPct, fromPos, rangeFor, sliderBounds, toPos } from "../ranges";
import type { Column, FieldSpec } from "../situations";
import type { Person, Sign } from "../types";
import { Icon } from "./Icon";

type Row = Record<string, string>;

/** A short unit after a plain number: "4 days", "10 yrs". */
function unitFor(label: string): string {
  if (/day/i.test(label)) return "days";
  if (/year|age/i.test(label)) return "yrs";
  return "";
}

interface Props {
  name: string;
  spec: FieldSpec;
  value: unknown;
  onChange: (v: unknown) => void;
  error?: string;
  filled?: boolean;
  /** Still the sample number after the person changed another box. */
  sample?: boolean;
  signs?: Sign[];
  people?: Person[];
}

export function Field({ name, spec, value, onChange, error, filled, sample, signs, people }: Props) {
  const id = `f-${name}`;
  const helpId = spec.help ? `${id}-help` : undefined;
  const errId = error ? `${id}-err` : undefined;
  const describedBy = [errId, helpId].filter(Boolean).join(" ") || undefined;
  const wide = ["check", "checks", "signs", "list"].includes(spec.type);

  const notes = (
    <>
      {error && <p className="field-error" id={errId}>{error}</p>}
      {filled && <p className="field-from">From My money</p>}
      {sample && <p className="field-from sample">Sample number</p>}
      {spec.help && <p className="field-help" id={helpId}>{spec.help}</p>}
    </>
  );

  if (spec.type === "check") {
    return (
      <div className="field wide">
        <label className="choice">
          <input type="checkbox" checked={!!value} onChange={(e) => onChange(e.target.checked)} />
          <span>{spec.label}</span>
        </label>
        {notes}
      </div>
    );
  }

  if (spec.type === "longtext") {
    const open = async (e: ChangeEvent<HTMLInputElement>) => {
      const picked = e.target.files?.[0];
      if (picked) onChange(await picked.text());
      e.target.value = "";
    };
    const lines = String(value ?? "").split("\n").filter((l) => l.trim()).length;
    return (
      <div className="field wide">
        <div className="longtext-head">
          <label htmlFor={id}>
            {spec.label}
            {spec.optional && <span className="optional"> (optional)</span>}
          </label>
          {spec.file && (
            <label className="text-btn file-btn">
              <input type="file" accept=".csv,.txt,text/csv,text/plain" onChange={open} />
              <Icon name="file" size={18} /> Open a CSV file
            </label>
          )}
        </div>
        <textarea id={id} className={error ? "invalid" : undefined} rows={spec.rows ?? 6} spellCheck={false}
          placeholder={spec.placeholder} aria-invalid={error ? true : undefined} aria-describedby={describedBy}
          value={String(value ?? "")} onChange={(e) => onChange(e.target.value)} />
        {spec.file && lines > 1 && <p className="field-from">{lines} rows</p>}
        <p className="field-help">TaxIQ reads this in your browser. It is not saved or sent anywhere.</p>
        {notes}
      </div>
    );
  }

  if (spec.type === "checks" || spec.type === "signs") {
    const options: [string, string][] = spec.type === "checks" ? spec.options : (signs ?? []).map((s) => [s.key, s.text]);
    const chosen = new Set((value as string[]) ?? []);
    const toggle = (key: string, on: boolean) => {
      on ? chosen.add(key) : chosen.delete(key);
      onChange([...chosen]);
    };
    return (
      <fieldset className="field wide">
        <legend>{spec.label}</legend>
        {spec.help && <p className="field-help">{spec.help}</p>}
        <div className={spec.type === "signs" ? "choices" : "choices cols"}>
          {options.length === 0 && <p className="field-help">Loading the list.</p>}
          {options.map(([key, text]) => (
            <label className="choice" key={key}>
              <input type="checkbox" checked={chosen.has(key)} onChange={(e) => toggle(key, e.target.checked)} />
              <span>{text}</span>
            </label>
          ))}
        </div>
      </fieldset>
    );
  }

  if (spec.type === "list") {
    return <ListField name={name} spec={spec} rows={(value as Row[]) ?? []} onChange={onChange} error={error} filled={filled} />;
  }

  // Groww-style number: the label and an editable value on one line, a slider under them.
  const range = (spec.type === "money" || spec.type === "number" || spec.type === "percent") ? rangeFor(name) : undefined;
  if (range && (spec.type === "money" || spec.type === "number" || spec.type === "percent")) {
    const raw = value ?? "";
    const n = parse(raw as string);
    const current = n == null || Number.isNaN(n) ? range.min : n;
    const bounds = sliderBounds(range);
    return (
      <div className="field slide">
        <div className="slide-head">
          <label htmlFor={id}>
            {spec.label}
            {spec.optional && <span className="optional"> (optional)</span>}
          </label>
          <div className={`value ${spec.type}${error ? " invalid" : ""}`}>
            {spec.type === "money" && <span className="pre" aria-hidden="true">₹</span>}
            <input
              id={id}
              type="text"
              inputMode="decimal"
              autoComplete="off"
              placeholder="0"
              aria-invalid={error ? true : undefined}
              aria-describedby={describedBy}
              value={String(raw)}
              onChange={(e) => onChange(e.target.value)}
              onBlur={spec.type === "money" ? (e) => {
                const x = parse(e.target.value);
                if (x != null && !Number.isNaN(x)) onChange(group(x));
              } : undefined}
            />
            {spec.type === "percent" && <span className="post" aria-hidden="true">%</span>}
            {spec.type === "number" && unitFor(spec.label) && <span className="post" aria-hidden="true">{unitFor(spec.label)}</span>}
          </div>
        </div>
        <input
          type="range"
          className="slider"
          aria-label={`${spec.label}, slider`}
          min={bounds.min}
          max={bounds.max}
          step={bounds.step}
          value={toPos(range, current)}
          style={{ ["--fill" as string]: `${fillPct(range, current)}%` }}
          onChange={(e) => {
            const v = fromPos(range, Number(e.target.value));
            onChange(spec.type === "money" ? group(v) : String(Number(v.toFixed(2))));
          }}
        />
        {notes}
      </div>
    );
  }

  // Short choices show as buttons, like Groww's toggles.
  if (spec.type === "select" && spec.options.filter(([k]) => k !== "").length <= 8) {
    const options = spec.options.filter(([k]) => k !== "");
    const chosen = String(value ?? spec.value);
    return (
      <fieldset className="field">
        <legend>{spec.label}</legend>
        <div className={`toggles${options.length > 3 ? " many" : ""}`} role="radiogroup" aria-label={spec.label}>
          {options.map(([k, label]) => (
            <button key={k} type="button" role="radio" aria-checked={chosen === k} className={chosen === k ? "on" : ""} onClick={() => onChange(k)}>
              {label}
            </button>
          ))}
        </div>
        {notes}
      </fieldset>
    );
  }

  let control: ReactNode;
  if (spec.type === "select" || spec.type === "person") {
    const options: [string, string][] = spec.type === "person"
      ? [["", "Nobody, use only the ticks above"], ...(people ?? []).map((p): [string, string] => [p.id, p.name])]
      : spec.options;
    control = (
      <div className="input select">
        <select id={id} aria-describedby={describedBy} value={String(value ?? (spec.type === "select" ? spec.value : ""))} onChange={(e) => onChange(e.target.value)}>
          {options.map(([v, label]) => <option key={v} value={v}>{label}</option>)}
        </select>
        <Icon name="chevronDown" size={18} className="select-arrow" />
      </div>
    );
  } else {
    const numeric = spec.type === "money" || spec.type === "number" || spec.type === "percent";
    control = (
      <div className={`input ${spec.type}${error ? " invalid" : ""}`}>
        {spec.type === "money" && <span className="pre" aria-hidden="true">₹</span>}
        <input
          id={id}
          type={spec.type === "date" ? "date" : "text"}
          inputMode={numeric ? "decimal" : undefined}
          autoComplete="off"
          placeholder={"placeholder" in spec ? spec.placeholder : undefined}
          aria-invalid={error ? true : undefined}
          aria-describedby={describedBy}
          value={String(value ?? "")}
          onChange={(e) => onChange(e.target.value)}
          onBlur={spec.type === "money" ? (e) => {
            const n = parse(e.target.value);
            if (n != null && !Number.isNaN(n)) onChange(group(n));
          } : undefined}
        />
        {spec.type === "percent" && <span className="post" aria-hidden="true">%</span>}
      </div>
    );
  }

  return (
    <div className={wide ? "field wide" : "field"}>
      <label htmlFor={id}>
        {spec.label}
        {spec.optional && <span className="optional"> (optional)</span>}
      </label>
      {control}
      {notes}
    </div>
  );
}

function ListField({ name, spec, rows, onChange, error, filled }: {
  name: string;
  spec: Extract<FieldSpec, { type: "list" }>;
  rows: Row[];
  onChange: (v: unknown) => void;
  error?: string;
  filled?: boolean;
}) {
  const list = rows.length ? rows : Array.from({ length: spec.rows }, () => ({} as Row));
  const set = (i: number, key: string, v: string) => onChange(list.map((r, j) => {
    if (j !== i) return r;
    // A card rate is a month, a loan rate a year: the old number would be wrong for the new type.
    if (key === "kind" && v !== (r.kind ?? "card")) return { ...r, kind: v, rate: "", min_payment: v === "card" ? "" : r.min_payment };
    return { ...r, [key]: v };
  }));
  const remove = (i: number) => onChange(list.filter((_, j) => j !== i));
  const isDebt = spec.columns.some((c) => c.name === "kind");

  const cell = (row: Row, i: number, c: Column) => {
    const id = `${name}-${i}-${c.name}`;
    const card = (row.kind ?? "card") === "card";
    if (c.type === "select") {
      return (
        <div className="cell" key={c.name}>
          <label htmlFor={id}>{c.label}</label>
          <div className="input select">
            <select id={id} value={row[c.name] ?? c.options[0][0]} onChange={(e) => set(i, c.name, e.target.value)}>
              {c.options.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
            </select>
            <Icon name="chevronDown" size={18} className="select-arrow" />
          </div>
        </div>
      );
    }
    if ("loanOnly" in c && c.loanOnly && card) {
      return (
        <div className="cell" key={c.name}>
          <span className="cell-label">{c.label}</span>
          <p className="cell-note">Not needed. Cards use 5% of the balance.</p>
        </div>
      );
    }
    const label = isDebt && c.name === "rate" ? (card ? "Rate a month" : "Rate a year") : c.label;
    return (
      <div className="cell" key={c.name}>
        <label htmlFor={id}>{label}</label>
        <div className={`input ${c.type}`}>
          {c.type === "money" && <span className="pre" aria-hidden="true">₹</span>}
          <input
            id={id}
            type="text"
            inputMode={c.type === "text" ? undefined : "decimal"}
            placeholder={c.type === "text" ? c.placeholder : undefined}
            value={row[c.name] ?? ""}
            onChange={(e) => set(i, c.name, e.target.value)}
            onBlur={c.type === "money" ? (e) => {
              const n = parse(e.target.value);
              if (n != null && !Number.isNaN(n)) set(i, c.name, group(n));
            } : undefined}
          />
          {c.type === "percent" && <span className="post" aria-hidden="true">%</span>}
        </div>
      </div>
    );
  };

  return (
    <fieldset className="field wide">
      <legend>{spec.label}</legend>
      {spec.help && <p className="field-help">{spec.help}</p>}
      {filled && <p className="field-from">From My money</p>}
      <div className="rows">
        {list.map((row, i) => (
          <div className={`row cols-${spec.columns.length}`} key={i}>
            <div className="row-head">
              <span>{row.name || `${spec.item ?? (isDebt ? "Debt" : "Item")} ${i + 1}`}</span>
              {list.length > 1 && (
                <button type="button" className="icon-btn" onClick={() => remove(i)} aria-label={`Remove ${row.name || `row ${i + 1}`}`}>
                  <Icon name="x" size={18} />
                </button>
              )}
            </div>
            {spec.columns.map((c) => cell(row, i, c))}
          </div>
        ))}
      </div>
      {error && <p className="field-error">{error}</p>}
      <button type="button" className="text-btn" onClick={() => onChange([...list, isDebt ? { kind: "loan" } : {}])}>
        <Icon name="plus" size={18} /> {spec.add}
      </button>
    </fieldset>
  );
}
