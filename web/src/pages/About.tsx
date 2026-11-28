import { Icon } from "../components/Icon";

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
  return (
    <div className="wrap page about">
      <header className="page-head plain">
        <div>
          <h1>How TaxIQ works</h1>
          <p className="lead">TaxIQ answers money questions for Indian families. You pick what is going on, type a few numbers, and get the answer, the working behind it, and what to do next.</p>
        </div>
      </header>

      <div className="about-grid">
        <section className="card">
          <Icon name="lock" size={24} />
          <h2>Your numbers stay with you</h2>
          <p>The calculator downloads to your browser once and runs there. Nothing you type is sent to us or anyone else. My money is kept in this browser; you can save a copy as a file.</p>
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
