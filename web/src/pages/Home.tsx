import { useEffect, useState } from "react";
import { AnswerCard } from "../components/AnswerCard";
import { Icon } from "../components/Icon";
import { Mini, Town } from "../components/Town";
import { useEngine } from "../engine";
import { day } from "../format";
import { GROUPS } from "../situations";
import { useMoneyFile } from "../store";
import type { Answer } from "../types";

function useExample(): Answer | null {
  const [example, setExample] = useState<Answer | null>(null);
  useEffect(() => {
    fetch(import.meta.env.BASE_URL + "engine/example.json")
      .then((r) => (r.ok ? r.json() : null))
      .then((d) => d && setExample(d.answer))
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

function PrivacyArt() {
  return (
    <svg className="band-art" viewBox="0 0 240 240" aria-hidden="true">
      <defs>
        <radialGradient id="glow">
          <stop offset="0" stopColor="#21a3a3" stopOpacity="0.55" />
          <stop offset="0.6" stopColor="#0b6b70" stopOpacity="0.18" />
          <stop offset="1" stopColor="#0b6b70" stopOpacity="0" />
        </radialGradient>
      </defs>
      <circle cx="120" cy="120" r="118" fill="url(#glow)" />
      <rect x="78" y="34" width="84" height="172" rx="16" fill="#0d3a3e" stroke="#5fc3bd" strokeWidth="2.5" />
      <circle cx="120" cy="47" r="3" fill="#5fc3bd" />
      <rect x="104" y="194" width="32" height="3" rx="1.5" fill="#5fc3bd" />
      <rect x="99" y="112" width="42" height="34" rx="6" fill="#f4a51c" />
      <path d="M107 112v-9a13 13 0 0 1 26 0v9" fill="none" stroke="#f4a51c" strokeWidth="6" strokeLinecap="round" />
      <circle cx="120" cy="127" r="4.5" fill="#0d3a3e" />
      <rect x="118" y="129" width="4" height="9" rx="2" fill="#0d3a3e" />
    </svg>
  );
}

export function Home() {
  const example = useExample();
  return (
    <>
      <Attention />

      <section className="hero">
        <div className="hero-inner">
          <div className="hero-text">
            <h1>Check hospital bills, loans, policies and scam calls</h1>
            <p className="lead">Type the numbers from your papers. TaxIQ shows what you pay, how it is worked out, and what to do next.</p>
            <div className="hero-actions">
              <button type="button" className="btn btn-primary btn-big" onClick={() => document.getElementById("situations")?.scrollIntoView({ behavior: "smooth" })}>
                Pick your situation
              </button>
              <a className="btn btn-quiet btn-big" href="#/money">Open My money</a>
            </div>
            <ul className="hero-facts">
              <li><Icon name="checkCircle" size={18} /> Free, with no sign-up</li>
              <li><Icon name="lock" size={18} /> Runs on your device</li>
              <li><Icon name="book" size={18} /> Uses IRDAI and RBI rules</li>
            </ul>
          </div>
          <div className="hero-town">
            <Town />
          </div>
        </div>
      </section>

      <section className="situations wrap" id="situations" aria-labelledby="situations-title">
        <h2 id="situations-title" className="section-title">What is going on?</h2>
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
              <div className="device-bar"><Icon name="arrowLeft" size={16} /> Someone is in hospital</div>
              <div className="device-body">
                {example ? <AnswerCard answer={example} compact /> : <div className="answer skeleton" />}
              </div>
              <span className="device-gesture" />
            </div>
          </div>
          <div className="showcase-text">
            <h2 id="showcase-title" className="section-title">Every answer shows its working</h2>
            <p className="lead">Four days in hospital, a ₹2,18,000 bill, and a room above the policy's limit. This is what TaxIQ tells the family.</p>
            <ol className="gets">
              <li><strong>The answer first.</strong> One sentence with what you pay.</li>
              <li><strong>The working.</strong> Each part of the bill, what the insurer cuts, and the rule behind it.</li>
              <li><strong>The next step.</strong> What to ask the hospital, and where to complain if the insurer pays less.</li>
            </ol>
            <a className="btn btn-primary" href="#/s/hospital">Check your own bill</a>
          </div>
        </div>
      </section>

      <section className="band" aria-labelledby="band-title">
        <div className="wrap band-inner">
          <PrivacyArt />
          <h2 id="band-title">Your numbers never leave your device</h2>
          <p>The calculator runs inside your browser. There is no sign-up and nothing to buy, and TaxIQ earns nothing from what you choose.</p>
          <a className="btn btn-light" href="#/money">Start My money</a>
        </div>
      </section>
    </>
  );
}
