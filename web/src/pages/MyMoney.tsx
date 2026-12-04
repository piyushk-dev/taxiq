import { useRef, useState } from "react";
import { AnswerCard } from "../components/AnswerCard";
import { Field } from "../components/Fields";
import { Icon } from "../components/Icon";
import { Confirm, Spinner, useToast } from "../components/Layout";
import { useEngine } from "../engine";
import { day, group, parse, rupees } from "../format";
import type { FieldSpec } from "../situations";
import { blankFile, newId, useMoneyFile } from "../store";
import type { Item, Kind, MoneyFile } from "../types";

const PLACEHOLDER: Record<string, string> = {
  bank: "SBI savings", fd: "Post office FD", mutual_fund: "Index fund", shares: "Zerodha demat", epf: "EPF",
  ppf: "PPF", nps: "NPS", gold: "Gold jewellery", property: "Flat in Pune", vehicle: "Car", other_asset: "Chit fund",
  home_loan: "HDFC home loan", other_loan: "Personal loan", credit_card: "HDFC card", life_cover: "Term plan", health_cover: "Family health cover",
};

function ItemForm({ item, kinds, file, onSave, onCancel }: { item: Item; kinds: Kind[]; file: MoneyFile; onSave: (i: Item) => void; onCancel: () => void }) {
  const [v, setV] = useState<Record<string, unknown>>({
    owner: item.owner, kind: item.kind, name: item.name ?? "", value: group(item.value), nominee: item.nominee ?? "",
    emi: group(item.emi ?? null), rate: item.rate != null ? String(item.rate) : "", date: item.date ?? "", covers: item.covers ?? [item.owner],
  });
  const [error, setError] = useState("");
  const kind = kinds.find((k) => k.kind === v.kind) ?? kinds[0];
  const fields: [string, FieldSpec][] = [
    ["owner", { type: "select", label: "Whose", value: "p1", options: file.people.map((p) => [p.id, p.name]) }],
    ["kind", { type: "select", label: "Type", value: "bank", options: kinds.map((k) => [k.kind, k.label]) }],
    ["name", { type: "text", label: "Name", placeholder: PLACEHOLDER[kind.kind] }],
    ["value", { type: "money", label: { asset: "Value or balance", debt: "Still owed", cover: "Cover amount" }[kind.group] }],
  ];
  if (kind.group !== "debt" && !["health_cover", "gold", "vehicle", "property", "other_asset"].includes(kind.kind)) {
    fields.push(["nominee", { type: "text", label: "Nominee", optional: true, help: "Leave empty if there is none. TaxIQ will remind you." }]);
  }
  if (kind.group === "debt") {
    fields.push(["emi", { type: "money", label: kind.kind === "credit_card" ? "Minimum due this month" : "EMI a month", optional: true }]);
    fields.push(["rate", { type: "percent", label: kind.kind === "credit_card" ? "Interest a month" : "Interest a year", optional: true }]);
  }
  if (kind.kind === "fd") fields.push(["date", { type: "date", label: "Matures on", optional: true }]);
  if (kind.group === "cover") fields.push(["date", { type: "date", label: "Renews on", optional: true }]);
  if (kind.kind === "health_cover") fields.push(["covers", { type: "checks", label: "Who it covers", options: file.people.map((p) => [p.id, p.name]) }]);

  const save = () => {
    const amount = parse(v.value as string);
    if (amount == null || Number.isNaN(amount)) {
      setError("Enter the amount.");
      return;
    }
    onSave({
      ...item, owner: v.owner as string, kind: v.kind as string, name: (v.name as string).trim(), value: amount,
      nominee: (v.nominee as string).trim() || undefined, emi: parse(v.emi as string) || undefined,
      rate: parse(v.rate as string) ?? undefined, date: (v.date as string) || undefined,
      covers: v.kind === "health_cover" ? (v.covers as string[]) : undefined,
    });
  };

  return (
    <form className="item-form" noValidate onSubmit={(e) => { e.preventDefault(); save(); }}>
      <div className="fields">
        {fields.map(([name, spec]) => (
          <Field key={name} name={`item-${name}`} spec={spec} value={v[name]} onChange={(x) => {
            const next = { ...v, [name]: x };
            const covers = v.covers as string[];
            if (name === "owner" && covers.length === 1 && covers[0] === v.owner) next.covers = [x as string];
            setV(next);
            setError("");
          }}
            error={name === "value" ? error : undefined} />
        ))}
      </div>
      <div className="form-actions">
        <button type="submit" className="btn btn-primary">Save</button>
        <button type="button" className="btn btn-quiet" onClick={onCancel}>Cancel</button>
      </div>
    </form>
  );
}

export function MyMoney() {
  const [file, update] = useMoneyFile();
  const { engine, error } = useEngine();
  const toast = useToast();
  const [editing, setEditing] = useState<string | null>(null);
  const [adding, setAdding] = useState(false);
  const [confirm, setConfirm] = useState<null | { title: string; body: string; confirm: string; run: () => void }>(null);
  const [newPerson, setNewPerson] = useState("");
  const importer = useRef<HTMLInputElement>(null);

  if (!engine) {
    return <div className="wrap page"><h1>My money</h1>{error ? <p className="form-error">{error}</p> : <Spinner label="Getting the calculator ready" />}</div>;
  }
  const kinds = engine.kinds();
  const kindOf = (k: string) => kinds.find((x) => x.kind === k);
  const summary = file.items.length ? engine.run("money_summary", { file }) : null;

  const saveItem = (i: Item) => {
    update((f) => ({ ...f, items: f.items.some((x) => x.id === i.id) ? f.items.map((x) => (x.id === i.id ? i : x)) : [...f.items, i] }));
    setEditing(null);
    setAdding(false);
  };
  const removeItem = (i: Item) => {
    const before = file;
    update((f) => ({ ...f, items: f.items.filter((x) => x.id !== i.id) }));
    toast({ text: `Removed ${i.name || kindOf(i.kind)?.label}.`, undo: () => update(() => before) });
  };
  const addPerson = () => {
    const name = newPerson.trim();
    if (!name) return;
    update((f) => ({ ...f, people: [...f.people, { id: newId(), name, relation: "family" }] }));
    setNewPerson("");
  };
  const download = () => {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([JSON.stringify(file, null, 2)], { type: "application/json" }));
    a.download = "taxiq-money.json";
    a.click();
    URL.revokeObjectURL(a.href);
  };
  const open = async (f: File | undefined) => {
    if (!f) return;
    try {
      const data = JSON.parse(await f.text()) as MoneyFile;
      if (data.schema !== "taxiq/v1") throw new Error();
      update(() => data);
      toast({ text: "Opened your saved copy." });
    } catch {
      toast({ text: "That file is not a TaxIQ money file." });
    }
  };

  const meta = (i: Item) => [
    kindOf(i.kind)?.label,
    i.nominee && `Nominee: ${i.nominee}`,
    i.emi && `${i.kind === "credit_card" ? "Minimum due" : "EMI"} ${rupees(i.emi)}`,
    i.rate != null && `${i.rate}% interest a ${i.kind === "credit_card" ? "month" : "year"}`,
    i.date && `${i.kind === "fd" ? "Matures" : "Renews"} ${day(i.date)}`,
    i.kind === "health_cover" && i.covers?.length && `Covers ${i.covers.map((c) => file.people.find((p) => p.id === c)?.name).filter(Boolean).join(", ")}`,
  ].filter(Boolean).join(". ");

  return (
    <div className="wrap page money">
      <header className="page-head plain">
        <div>
          <h1>My money</h1>
          <p className="lead">List what your family has, owes and is covered for. TaxIQ fills forms from it and tells you what needs fixing. It stays on this device.</p>
        </div>
      </header>

      <div className="money-layout">
        <div className="money-main">
          <section className="card">
            <h2>Family</h2>
            <ul className="people">
              {file.people.map((p) => (
                <li key={p.id}>
                  <span className="avatar" aria-hidden="true">{p.name.slice(0, 1).toUpperCase()}</span>
                  <span className="person-name">{p.name}</span>
                  {p.id !== "p1" && (
                    <button type="button" className="icon-btn" aria-label={`Remove ${p.name}`} onClick={() => {
                      const n = file.items.filter((i) => i.owner === p.id).length;
                      const run = () => {
                        const before = file;
                        update((f) => ({ ...f, people: f.people.filter((x) => x.id !== p.id), items: f.items.filter((i) => i.owner !== p.id) }));
                        toast({ text: `Removed ${p.name}.`, undo: () => update(() => before) });
                      };
                      if (!n) run();
                      else setConfirm({ title: `Remove ${p.name}?`, body: `This also removes the ${n === 1 ? "1 item" : `${n} items`} listed under ${p.name}. You can undo it straight after.`, confirm: "Remove", run });
                    }}><Icon name="trash" size={18} /></button>
                  )}
                </li>
              ))}
            </ul>
            <form className="add-person" onSubmit={(e) => { e.preventDefault(); addPerson(); }}>
              <label htmlFor="new-person" className="sr-only">Name of the person</label>
              <div className="input"><input id="new-person" placeholder="Name, for example Mother" value={newPerson} onChange={(e) => setNewPerson(e.target.value)} /></div>
              <button type="submit" className="btn btn-quiet"><Icon name="plus" size={18} /> Add person</button>
            </form>
          </section>

          <section className="card">
            <h2>What you have, owe and are covered for</h2>
            {!file.items.length && !adding && <p className="muted">Nothing added yet. Start with a bank account.</p>}
            {adding && (
              <ItemForm item={{ id: newId(), owner: "p1", kind: "bank", name: "", value: null }} kinds={kinds} file={file} onSave={saveItem} onCancel={() => setAdding(false)} />
            )}
            {file.people.map((p) => {
              const mine = file.items.filter((i) => i.owner === p.id);
              if (!mine.length) return null;
              return (
                <div key={p.id} className="owner-group">
                  <h3>{p.name}</h3>
                  <ul className="items">
                    {mine.map((i) => (
                      <li key={i.id} className="item">
                        {editing === i.id ? (
                          <ItemForm item={i} kinds={kinds} file={file} onSave={saveItem} onCancel={() => setEditing(null)} />
                        ) : (
                          <>
                            <div className="item-text">
                              <strong>{i.name || kindOf(i.kind)?.label}</strong>
                              <span className="muted">{meta(i)}</span>
                            </div>
                            <span className={`amount${kindOf(i.kind)?.group === "debt" ? " debt" : ""}`}>
                              {rupees((kindOf(i.kind)?.group === "debt" ? -1 : 1) * (i.value ?? 0))}
                            </span>
                            <div className="item-tools">
                              <button type="button" className="icon-btn" aria-label={`Edit ${i.name || kindOf(i.kind)?.label}`} onClick={() => setEditing(i.id)}><Icon name="edit" size={18} /></button>
                              <button type="button" className="icon-btn" aria-label={`Remove ${i.name || kindOf(i.kind)?.label}`} onClick={() => removeItem(i)}><Icon name="trash" size={18} /></button>
                            </div>
                          </>
                        )}
                      </li>
                    ))}
                  </ul>
                </div>
              );
            })}
            {!adding && (
              <button type="button" className="btn btn-quiet" onClick={() => { setAdding(true); setEditing(null); }}>
                <Icon name="plus" size={18} /> Add an account, loan or policy
              </button>
            )}
          </section>

          <section className="card">
            <h2>Every month</h2>
            <div className="fields">
              {(["take_home", "essentials"] as const).map((key) => (
                <Field key={key} name={`monthly-${key}`}
                  spec={{ type: "money", label: key === "take_home" ? "Take-home pay a month" : "Essential costs a month", help: key === "take_home" ? "Everyone in the household who earns." : "Rent, EMIs, food, bills, school fees." }}
                  value={group(file.monthly[key] ?? null)}
                  onChange={(x) => update((f) => ({ ...f, monthly: { ...f.monthly, [key]: parse(x as string) } }))} />
              ))}
            </div>
          </section>

          <section className="card">
            <h2>Keep a copy</h2>
            <p className="muted">This list lives only in this browser. Save a copy to move it to another phone.</p>
            <div className="form-actions">
              <button type="button" className="btn btn-quiet" onClick={download}>Save a copy</button>
              <button type="button" className="btn btn-quiet" onClick={() => importer.current?.click()}>Open a copy</button>
              <input ref={importer} type="file" accept="application/json,.json" hidden onChange={(e) => open(e.target.files?.[0])} />
            </div>
            {(file.items.length > 0 || file.people.length > 1) && <div className="danger-zone">
              <button type="button" className="text-btn danger" onClick={() => setConfirm({
                title: "Delete everything in My money?", body: "This removes every person, account and policy from this browser. It cannot be undone unless you saved a copy.", confirm: "Delete everything",
                run: () => update(() => blankFile()),
              })}>Delete everything</button>
            </div>}
          </section>
        </div>

        <aside className="money-side">
          {summary && !("error" in summary) ? <AnswerCard answer={summary} /> : (
            <div className="card empty-answer">
              <Icon name="users" size={28} />
              <h2>Your family's money in one place</h2>
              <ul>
                <li>What you have and owe, after debts</li>
                <li>Missing nominees and health cover</li>
                <li>Renewals and FDs coming up</li>
              </ul>
            </div>
          )}
        </aside>
      </div>

      {confirm && (
        <Confirm title={confirm.title} body={confirm.body} confirm={confirm.confirm}
          onConfirm={() => { confirm.run(); setConfirm(null); }} onCancel={() => setConfirm(null)} />
      )}
    </div>
  );
}
