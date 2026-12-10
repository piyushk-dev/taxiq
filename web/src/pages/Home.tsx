import { useEffect, useState } from "react";
import { AnswerCard } from "../components/AnswerCard";
import { Icon } from "../components/Icon";
import { Mini, Town } from "../components/Town";
import { useEngine } from "../engine";
import { day } from "../format";
import { GROUPS } from "../situations";
import { useMoneyFile } from "../store";
import type { Answer } from "../types";

export interface ModelCards {
  messages: { messages: number; own_accuracy: number; open_accuracy: number; both_accuracy: number; both_recall: number; scams: number };
  spending: { seen_accuracy: number; unseen_accuracy: number; merchants: number; descriptions: number };
  forecast: { futures: number; first: number; last: number; inside_5: number; runs_5: number; inside_10: number; runs_10: number };
  next_month: { households: number; test_households: number; trees: number; model_error: number; average_error: number;
    short_model_error: number; short_average_error: number; festival_model_error: number; festival_average_error: number;
    range_inside: number; average_range_inside: number; festival_rise: number };
}

/** The home page's sample forecast and the models' test results, both written by the engine build. */
export function useExample(): { answer: Answer; models: ModelCards } | null {
  const [example, setExample] = useState<{ answer: Answer; models: ModelCards } | null>(null);
  useEffect(() => {
    fetch(import.meta.env.BASE_URL + "engine/example.json")
      .then((r) => (r.ok ? r.json() : null))
      .then((d) => d && setExample({ answer: d.answer, models: d.models }))
      .catch(() => {});
  }, []);
  return example;
}

function Attention() {
  const [file] = useMoneyFile();
  const { engine } = useEngine();
  if (!engine || !file.items.length) return null;
  const s = engine.run("money_summary", { file });
  if ("error" in s || !s.steps.length) return null;
  const top = s.steps.slice(0, 2);
  return (
    <div className="wrap">
    <section className="attention" aria-labelledby="attention-title">
      <Icon name="alert" size={22} />
      <div>
        <h2 id="attention-title">Needs your attention</h2>
        <ul>
          {top.map((st) => <li key={st.text}>{st.when && <strong>By {day(st.when)}. </strong>}{st.text}</li>)}
        </ul>
        <a href="#/money">{s.steps.length > 2 ? `See all ${s.steps.length} in My money` : "Open My money"}</a>
      </div>
    </section>
    </div>
  );
}

const pc1 = (v: number) => `${Math.round(v * 10) / 10}%`;

export function Home() {
  const example = useExample();
  return (
    <>
      <Attention />

      <section className="hero">
        <div className="hero-inner">
          <div className="hero-text">
            <h1>Forecast your spending, savings and investments</h1>
            <p className="lead">Paste a bank statement. TaxIQ's models predict next month's spending, say how much is safe to save even in a costly month, and show what that can grow to. They also warn before your balance runs short and check messages for scams.</p>
            <div className="hero-actions">
              <a className="btn btn-primary btn-big" href="#/s/forecast">Forecast my spending</a>
              <a className="btn btn-quiet btn-big" href="#/s/invest">Forecast a SIP</a>
            </div>
            <p className="hero-urgent">Need help now? <a href="#/s/scam">Check a call or message for a scam</a>, or <a href="#/s/hospital">check a hospital bill</a>.</p>
            <ul className="hero-facts">
              <li><Icon name="trend" size={18} /> Every forecast shows how sure it is</li>
              <li><Icon name="checkCircle" size={18} /> Every model shows how it was tested</li>
              <li><Icon name="book" size={18} /> Free, with no sign-up</li>
            </ul>
          </div>
          <div className="hero-town">
            <Town />
          </div>
        </div>
      </section>

      <section className="situations wrap" id="situations" aria-labelledby="situations-title">
        <h2 id="situations-title" className="section-title">What do you want to know?</h2>
        <div className="groups">
          {GROUPS.map((g) => (
            <section className="group" key={g.title} aria-labelledby={`g-${g.title}`}>
              <h3 id={`g-${g.title}`}>{g.title}</h3>
              <ul className="sit-cards">
                {g.situations.map((s) => (
                  <li key={s.id}>
                    <a href={`#/s/${s.id}`} className="sit-card">
                      <span className="sit-art"><Mini id={s.id} /></span>
                      <span className="sit-text">
                        <strong>{s.title}</strong>
                        <span>{s.lead}</span>
                      </span>
                    </a>
                  </li>
                ))}
              </ul>
            </section>
          ))}
        </div>
      </section>

      <section className="showcase" aria-labelledby="showcase-title">
        <div className="wrap showcase-inner">
          <div className="device" aria-hidden="true">
            <div className="device-screen">
              <span className="device-hole" />
              <div className="device-bar"><Icon name="arrowLeft" size={16} /> Where will my money go next month?</div>
              <div className="device-body">
                {example ? <AnswerCard answer={example.answer} compact /> : <div className="answer skeleton" />}
              </div>
              <span className="device-gesture" />
            </div>
          </div>
          <div className="showcase-text">
            <h2 id="showcase-title" className="section-title">Every forecast shows how sure it is</h2>
            <p className="lead">A sample family's bank statement, 12 months. This is what the spending model says.</p>
            <ol className="gets">
              <li><strong>Next month's likely spending, with a range.</strong> 8 in 10 months should fall inside it.</li>
              <li><strong>A warning before a payment bounces.</strong> 1,000 simulated months show how often the money is not there.</li>
              <li><strong>What is safe to save.</strong> After the costs that come once a year, such as school fees and Diwali.</li>
            </ol>
            <a className="btn btn-primary" href="#/s/forecast">Forecast your spending</a>
          </div>
        </div>
      </section>

      <section className="band" aria-labelledby="band-title">
        <div className="wrap band-inner">
          <h2 id="band-title">How TaxIQ predicts</h2>
          <p>Each forecast comes from a trained model. Each model was tested on data it did not learn from, and the results are below.</p>
          <ul className="model-cards">
            <li>
              <Icon name="chart" size={24} />
              <h3>Investing</h3>
              <p>Replays real Nifty 50 years from {example?.models.forecast.first ?? 2000} to {example?.models.forecast.last ?? 2024} in random order, for a range of futures instead of one guess.</p>
              <strong>{example ? `${example.models.forecast.inside_5} of ${example.models.forecast.runs_5}` : "–"}</strong><span>past 5-year runs fell inside its range when it had not seen those years</span>
            </li>
            <li>
              <Icon name="trend" size={24} />
              <h3>Spending and balance</h3>
              <p>Boosted trees learnt festival months, card bills and school fees from {(example?.models.next_month.households ?? 2000).toLocaleString("en-IN")} generated Indian households. A simulation of 1,000 months predicts your balance day by day.</p>
              <strong>{example ? `${pc1(example.models.next_month.model_error)}` : "–"}</strong><span>error on next month's spending, without rent, EMIs and SIPs, in tests, against {example ? pc1(example.models.next_month.average_error) : "–"} for a weighted average</span>
            </li>
            <li>
              <Icon name="shield" size={24} />
              <h3>Scam messages</h3>
              <p>An open-source language model and TaxIQ's own model read each message. Both learnt from {example?.models.messages.messages ?? 200} Indian messages.</p>
              <strong>{example ? `${Math.round(example.models.messages.both_accuracy)}%` : "–"}</strong><span>right on messages they had not seen</span>
            </li>
          </ul>
          <a className="btn btn-light" href="#/about">How the models work</a>
        </div>
      </section>
    </>
  );
}
