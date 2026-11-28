import { Component, useEffect, type ReactNode } from "react";
import { Footer, Header, ToastProvider } from "./components/Layout";
import { loadEngine } from "./engine";
import { About } from "./pages/About";
import { Home } from "./pages/Home";
import { MyMoney } from "./pages/MyMoney";
import { Situation } from "./pages/Situation";
import { useRoute, useScrollTop } from "./router";
import { SITUATIONS } from "./situations";

const TITLE = "TaxIQ: forecast your spending, savings and investments";

/** If a page breaks, say so plainly and offer a way out, instead of a blank screen. */
class Fallback extends Component<{ children: ReactNode; page: string }, { broken: boolean }> {
  state = { broken: false };
  static getDerivedStateFromError() { return { broken: true }; }
  componentDidUpdate(prev: { page: string }) { if (prev.page !== this.props.page && this.state.broken) this.setState({ broken: false }); }
  render() {
    if (!this.state.broken) return this.props.children;
    return (
      <div className="wrap page">
        <h1>This page did not load</h1>
        <p className="lead">Something in TaxIQ went wrong. Your numbers are safe on this device.</p>
        <p className="form-actions"><a className="btn btn-primary" href="#/">Back to all situations</a></p>
      </div>
    );
  }
}

export function App() {
  const [page = "", id, tab] = useRoute();
  const situation = page === "s" && id ? SITUATIONS[id] : undefined;
  useScrollTop(`${page}/${id ?? ""}`);
  useEffect(() => {
    loadEngine().catch(() => {}); // start loading the calculator while the person reads
  }, []);
  useEffect(() => {
    document.title = situation ? `${situation.title}: TaxIQ` : page === "money" ? "My money: TaxIQ" : page === "about" ? "How TaxIQ works" : TITLE;
  }, [page, situation]);

  let body;
  if (situation) body = <Situation key={situation.id} situation={situation} tabIndex={Number(tab) || 0} />;
  else if (page === "money") body = <MyMoney />;
  else if (page === "about") body = <About />;
  else body = <Home />;

  return (
    <ToastProvider>
      <a className="skip" href="#main" onClick={(e) => { e.preventDefault(); document.getElementById("main")?.focus(); }}>Skip to content</a>
      <Header page={situation ? "s" : page} current={situation?.id} />
      <main id="main" tabIndex={-1}><Fallback page={`${page}/${id ?? ""}/${tab ?? ""}`}>{body}</Fallback></main>
      <Footer />
    </ToastProvider>
  );
}
