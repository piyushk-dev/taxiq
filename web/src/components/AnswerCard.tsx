import { useState, type ReactNode } from "react";
import { day } from "../format";
import type { Answer, Step, Tone } from "../types";
import { Chart } from "./Chart";
import { Icon, type IconName } from "./Icon";
import { useToast } from "./Layout";

const VERDICT: Record<Tone, { icon: IconName; label: string }> = {
  good: { icon: "checkCircle", label: "Looks fine" },
  warn: { icon: "alert", label: "Check this" },
  bad: { icon: "octagon", label: "Act now" },
  neutral: { icon: "info", label: "Your answer" },
};

function Linked({ href, children }: { href: string; children: ReactNode }) {
  return href.startsWith("#") || href.startsWith("tel:") ? <a href={href}>{children}</a> : <a href={href} target="_blank" rel="noopener noreferrer">{children}</a>;
}

/** The step text with its link label turned into the link, so no name appears twice. */
function StepText({ s }: { s: Step }) {
  if (!s.link) return <>{s.text}</>;
  const at = s.link_label ? s.text.indexOf(s.link_label) : -1;
  if (at < 0) return <>{s.text} <Linked href={s.link}>{s.link_label || "Open"}</Linked></>;
  return <>{s.text.slice(0, at)}<Linked href={s.link}>{s.link_label}</Linked>{s.text.slice(at + s.link_label.length)}</>;
}

function Disclosure({ title, open: initial, children }: { title: string; open: boolean; children: ReactNode }) {
  const [open, setOpen] = useState(initial);
  return (
    <section className="disclosure">
      <button type="button" aria-expanded={open} onClick={() => setOpen(!open)}>
        <span>{title}</span>
        <Icon name="chevronDown" size={20} className={open ? "turned" : ""} />
      </button>
      <div hidden={!open}>{children}</div>
    </section>
  );
}

function shareText(a: Answer): string {
  const lines = [a.headline, ...a.figures.map((f) => `${f.label}: ${f.value}`)];
  if (a.steps.length) lines.push("", "Next:", ...a.steps.slice(0, 2).map((s) => `- ${s.text}`));
  return `${lines.join("\n")}\n\nWorked out on TaxIQ: ${window.location.href}`;
}

function Letter({ text }: { text: string }) {
  const toast = useToast();
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(text);
      toast({ text: "Letter copied. Fill in the parts in brackets." });
    } catch {
      toast({ text: "Could not copy. Select the letter and copy it." });
    }
  };
  return (
    <section className="detail letter">
      <h2>Letter to the insurer</h2>
      <pre>{text}</pre>
      <button type="button" className="btn btn-quiet no-print" onClick={copy}><Icon name="copy" size={18} /> Copy letter</button>
    </section>
  );
}

interface SummaryProps {
  answer: Answer;
  /** Shorter version for previews: no chart. */
  compact?: boolean;
  /** An answer worked out from sample numbers. */
  sample?: boolean;
  onEdit?: () => void;
  /** Text on the button that goes back to the form. */
  editLabel?: string;
}

/** The verdict, the headline and the key numbers: what sits beside the inputs. */
export function AnswerSummary({ answer: a, compact = false, sample = false, onEdit, editLabel = "Change your numbers" }: SummaryProps) {
  const v = VERDICT[a.tone] ?? VERDICT.neutral;
  return (
    <>
      {sample ? (
        <p className="verdict"><Icon name="info" size={18} /><span>Sample answer, worked out from the sample.</span></p>
      ) : (
        <p className="verdict"><Icon name={v.icon} size={18} /><span>{v.label}</span></p>
      )}
      <p className="headline">{a.headline}</p>
      {a.warning && !compact && (
        <p className="warning" role="note"><Icon name="alert" size={18} /><span>{a.warning}</span></p>
      )}
      {a.action && !sample && (
        <a className="btn btn-call" href={a.action.href}>
          <Icon name="phone" size={20} /> {a.action.label}
        </a>
      )}
      {a.figures.length > 0 && (
        <dl className="figures">
          {a.figures.map((f) => (
            <div key={f.label}>
              <dt>{f.label}</dt>
              <dd>{f.value}</dd>
              {f.note && <dd className="note">{f.note}</dd>}
            </div>
          ))}
        </dl>
      )}
      {a.plan.length > 0 && (
        <ol className="plan">
          {a.plan.map((p) => (
            <li key={p.label}>
              <span className="when">{p.label}</span>
              <span>{p.value}</span>
            </li>
          ))}
        </ol>
      )}
      {a.chart && !compact && <Chart spec={a.chart} />}
      {a.assumptions.length > 0 && !compact && (
        <p className="based-on">
          <strong>Based on: </strong>
          {a.assumptions.join(" ")}
          {onEdit && <> <button type="button" className="text-btn inline no-print" onClick={onEdit}>{editLabel}</button></>}
        </p>
      )}
    </>
  );
}

interface DetailProps {
  answer: Answer;
  sample?: boolean;
  /** What the person entered, for the printed copy. */
  inputs?: [string, string][];
}

/** Everything after the key numbers: the working, the steps, the letter and the sources. */
export function AnswerDetails({ answer: a, sample = false, inputs }: DetailProps) {
  return (
    <>
      {a.steps.length > 0 && (
        <section className="detail steps">
          <h2>Do this</h2>
          <ul className="todo">
            {a.steps.map((s) => (
              <li key={s.text}>
                <label>
                  <input type="checkbox" aria-label={`Done: ${s.text}`} />
                  <span>
                    {s.when && <strong className="by">By {day(s.when)}. </strong>}
                    <StepText s={s} />
                  </span>
                </label>
              </li>
            ))}
          </ul>
        </section>
      )}
      {a.letter && !sample && <Letter text={a.letter} />}
      {a.working.length > 0 && (
        <section className="detail">
          <Disclosure title={a.working_title} open={a.show_working || !a.steps.length}>
            <ul className="ledger">
              {a.working.map((w) => (
                <li key={w.label} className={w.label === "You pay" ? "total" : undefined}>
                  <span>{w.label}</span>
                  <span className={`v${w.value === "Scam sign" ? " bad" : ""}`}>{w.value}</span>
                  {w.note && <span className="n">{w.note}</span>}
                </li>
              ))}
            </ul>
          </Disclosure>
        </section>
      )}
      {a.changes.length > 0 && (
        <section className="detail">
          <h2>What would change this</h2>
          <ul className="bullets">{a.changes.map((c) => <li key={c}>{c}</li>)}</ul>
        </section>
      )}
      {a.facts.length > 0 && (
        <section className="detail">
          <h2>Good to know</h2>
          <ul className="bullets">{a.facts.map((f) => <li key={f}>{f}</li>)}</ul>
        </section>
      )}
      {a.sources.length > 0 && (
        <p className="sources">
          <Icon name="book" size={16} />
          <span>{a.sources.map((s, i) => <span key={s.label}>{i > 0 && "; "}{s.url ? <Linked href={s.url}>{s.label}</Linked> : s.label}</span>)}</span>
        </p>
      )}
      {inputs && inputs.length > 0 && (
        <section className="print-only your-numbers">
          <h3>Your numbers</h3>
          <table><tbody>{inputs.map(([k, val]) => <tr key={k}><td>{k}</td><td>{val}</td></tr>)}</tbody></table>
        </section>
      )}
      {!sample && (
        <footer className="answer-actions no-print">
          <a className="btn btn-quiet" href={`https://wa.me/?text=${encodeURIComponent(shareText(a))}`} target="_blank" rel="noopener noreferrer">
            <Icon name="share" size={18} /> Send on WhatsApp
          </a>
          <button type="button" className="btn btn-quiet" onClick={() => window.print()}>
            <Icon name="printer" size={18} /> Save as PDF
          </button>
        </footer>
      )}
    </>
  );
}

/** The whole answer in one card: the home page's phone and My money. */
export function AnswerCard({ answer: a, compact = false }: { answer: Answer; compact?: boolean }) {
  return (
    <article className={`answer tone-${a.tone}${compact ? " compact" : ""}`} aria-label={a.title}>
      <AnswerSummary answer={a} compact={compact} />
      {compact ? (
        a.working.length > 0 && (
          <ul className="ledger">
            {a.working.slice(0, 5).map((w) => (
              <li key={w.label}><span>{w.label}</span><span className="v">{w.value}</span></li>
            ))}
          </ul>
        )
      ) : (
        <div className="answer-more"><AnswerDetails answer={a} /></div>
      )}
    </article>
  );
}
