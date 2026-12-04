import { Icon } from "../components/Icon";
import { useExample } from "./Home";

const REPO = "https://github.com/piyushk-dev/taxiq";

const TEAM = ["Aryam Agarwal", "Hitarth Singh Rajput", "Priyanshu Agarwal", "Akshat Singh", "Piyush Kumar"];

const RULES: [string, string][] = [
  ["Health insurance: room-rent deductions, 30-day free-look period, 5-year moratorium", "IRDAI"],
  ["Loans: your choice of a higher EMI or a longer loan when the rate changes", "RBI, August 2023"],
  ["Home loans: the most a bank may lend against a home's price", "RBI"],
  ["Loan recovery: calls only between 8 am and 7 pm", "RBI"],
  ["Bank accounts: up to four nominees", "Banking Laws (Amendment) Act, 2025"],
  ["Scams: the national helpline 1930 and cybercrime.gov.in", "Ministry of Home Affairs"],
];

export function About() {
  const m = useExample()?.models;
  const pc = (v: number | undefined) => (v == null ? "–" : `${Math.round(v * 10) / 10}%`);
  const f = m?.forecast;
  const n = m?.next_month;
  const MODELS: [string, string, string, string][] = [
    ["Investing forecast", "What a SIP, a goal or a retirement fund can grow to, and the chance of getting there",
      `A bootstrap simulation: each answer builds ${(m?.forecast.futures ?? 2000).toLocaleString("en-IN")} futures from real Nifty 50 years (${m?.forecast.first ?? 2000} to ${m?.forecast.last ?? 2024}), drawn in random order. The FD part earns a fixed rate.`,
      f ? `Back-tested on years it did not see: for each run of real years, the range was built from the other years only. The real result fell inside the 8 in 10 range in ${f.inside_5} of ${f.runs_5} five-year runs and ${f.inside_10} of ${f.runs_10} ten-year runs. All-FD answers match the exact FD formula.` : "–"],
    ["Payment categories", "Which category each line of a bank statement belongs to",
      `A naive Bayes model: it learns which words and three-letter groups go with each category. Trained on ${m?.spending.descriptions.toLocaleString("en-IN") ?? "5,000"} descriptions from ${m?.spending.merchants ?? 300} Indian shops and payees in real bank formats.`,
      `${pc(m?.spending.seen_accuracy)} right on new descriptions from known shops, ${pc(m?.spending.unseen_accuracy)} on shops held back from training.`],
    ["Spending forecast", "Next month's spending, by category, with a range meant to hold 8 in 10 months",
      `Gradient-boosted trees (${n?.trees ?? 200} per quantile) adjust the weighted average of your months for patterns an average misses: the weeks before Diwali, a card bill after a busy month, school fees in April. They learnt from ${(n?.households ?? 2000).toLocaleString("en-IN")} generated households built on Indian spending patterns. We set their festival effect so that the rise from September to October (${n?.festival_rise ?? 12}%) is close to the 9.6% rise in UPI payments by value in October 2025 (NPCI). The range is calibrated on separate households (conformal calibration). Repeating payments carry over; an isolation forest leaves one-offs out.`,
      n ? `On ${n.test_households} households held back from training: error on next month's spending, without rent, EMIs and SIPs, ${pc(n.model_error)}, against ${pc(n.average_error)} for a weighted average of past months (${pc(n.festival_model_error)} against ${pc(n.festival_average_error)} in festival months). ${pc(n.range_inside)} of months fell inside the range, against ${pc(n.average_range_inside)} for the old range. Not yet tested on real statements.` : "–"],
    ["Cash-flow forecast", "Your balance day by day, the chance it runs short, and which EMI is at risk",
      "1,000 simulated months. Salary and repeating payments land on their usual day; day-to-day spending comes from real weeks of your statement, drawn at random.",
      "Worked cases in the test suite, including a balance that cannot run short."],
    ["Scam messages", "The chance a message is a scam, and the words that gave it away",
      `Two models, averaged: TaxIQ's own logistic regression, which weighs words and word pairs, and the open-source all-MiniLM-L6-v2 sentence model, which turns a message into numbers by meaning, with a logistic regression on top. Both learnt from ${m?.messages.messages ?? 206} Indian messages. Hard signs, such as a request for an OTP, always count as a scam.`,
      `5-fold tests on messages held back from training: own model ${pc(m?.messages.own_accuracy)}, open-source ${pc(m?.messages.open_accuracy)}, both ${pc(m?.messages.both_accuracy)}. Together they caught ${pc(m?.messages.both_recall)} of scams.`],
  ];
  return (
    <div className="wrap page about">
      <header className="page-head plain">
        <div>
          <h1>How TaxIQ works</h1>
          <p className="lead">TaxIQ forecasts money for Indian families. Its models predict spending, cash flow, investments and scam messages, and every answer shows how sure it is, the working behind it, and what to do next.</p>
        </div>
      </header>

      <div className="about-grid">
        <section className="card">
          <Icon name="trend" size={24} />
          <h2>Each forecast is a range</h2>
          <p>A forecast gives a likely amount and a range, because no one knows the future. The table below shows how each model was tested, and where the tests are still thin.</p>
        </section>
        <section className="card">
          <Icon name="checkCircle" size={24} />
          <h2>Every number shows its working</h2>
          <p>Each answer lists the steps behind it and what it assumes. We test the maths against bank EMI tables and cases worked out by hand. The tests run on every change.</p>
        </section>
        <section className="card">
          <Icon name="shield" size={24} />
          <h2>We sell nothing</h2>
          <p>TaxIQ does not sell or recommend any fund, policy or loan, and earns nothing from what you choose. It compares only the options you enter.</p>
        </section>
      </div>

      <section className="card rules models" id="models">
        <h2>The models</h2>
        <table>
          <thead><tr><th scope="col">Model</th><th scope="col">What it predicts</th><th scope="col">How it works</th><th scope="col">How it was tested</th></tr></thead>
          <tbody>{MODELS.map(([name, what, how, test]) => <tr key={name}><th scope="row">{name}</th><td>{what}</td><td>{how}</td><td>{test}</td></tr>)}</tbody>
        </table>
        <p className="muted">The models run in your browser. The open-source model downloads once (about 23 MB). The training code and data are in the repository: scripts/train_models.py and data/messages.tsv.</p>
      </section>

      <section className="card rules">
        <h2>Rules the answers follow</h2>
        <table>
          <thead><tr><th scope="col">Rule</th><th scope="col">Set by</th></tr></thead>
          <tbody>{RULES.map(([rule, by]) => <tr key={rule}><td>{rule}</td><td>{by}</td></tr>)}</tbody>
        </table>
        <p className="muted">Rules last checked in November 2026. Answers name the rule they use, with a link where the regulator publishes it.</p>
      </section>

      <section className="card">
        <h2>What TaxIQ will not do</h2>
        <ul className="bullets">
          <li>It does not sign in to your bank, broker or insurer, and it never moves money.</li>
          <li>It does not give a human opinion. For a full plan, a SEBI-registered adviser can help.</li>
          <li>Policies and loans differ. Your policy wording or loan agreement decides.</li>
        </ul>
      </section>

      <section className="card team">
        <h2>Who made it</h2>
        <p>TaxIQ is the mini project of Group 30 at IIIT Lucknow, supervised by Dr. Sushil Kumar Tiwari. The code and every test are open source.</p>
        <ul className="team-list">
          {TEAM.map((name) => <li key={name}><span className="avatar" aria-hidden="true">{name.slice(0, 1)}</span>{name}</li>)}
        </ul>
        <p><a href={REPO} target="_blank" rel="noopener noreferrer">See the code on GitHub</a>. Found a wrong number? <a href={`${REPO}/issues`} target="_blank" rel="noopener noreferrer">Tell us on GitHub</a>.</p>
      </section>
    </div>
  );
}
