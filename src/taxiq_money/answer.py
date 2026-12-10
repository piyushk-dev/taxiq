"""An answer a person can check.

Every function in this package returns an Answer: one plain sentence, the numbers
the sentence does not already say, the working line by line, what would change the
result, what to do next, and what the answer assumes. The app and the MCP server
only ever show what is in here.
"""

from __future__ import annotations

import datetime as dt
import math
from dataclasses import asdict, dataclass, field

MINUS = "−"


def _endless(x) -> bool:
    return x is None or (isinstance(x, float) and (math.isinf(x) or math.isnan(x)))


def rupees(x: float) -> str:
    """Exact rupees in the Indian grouping: ₹12,34,567. For amounts people compare with a document."""
    if _endless(x):
        return "no end"
    n = int(round(x))
    s = str(abs(n))
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        groups = []
        while len(head) > 2:
            groups.insert(0, head[-2:])
            head = head[:-2]
        if head:
            groups.insert(0, head)
        s = ",".join(groups) + "," + tail
    return (MINUS if n < 0 else "") + "₹" + s


NBSP = "\u00a0"  # keeps "lakh" and "crore" on the same line as the number


def short_rupees(x: float) -> str:
    """₹12.4 lakh or ₹1.25 crore. For projections and totals. Lakh to one decimal, crore to two."""
    if _endless(x):
        return "no end"
    sign = MINUS if x < 0 else ""
    a = abs(x)
    if a >= 1_00_00_000:
        return f"{sign}₹{_trim(a / 1_00_00_000)}{NBSP}crore"
    if a >= 1_00_000:
        return f"{sign}₹{_trim(a / 1_00_000, 1)}{NBSP}lakh"
    return rupees(x)


def about_rupees(x: float) -> str:
    """A rough amount for 'about' sentences: ₹95 lakh, ₹1.35 crore."""
    if _endless(x):
        return "no end"
    a = abs(x)
    if a >= 1_00_00_000:
        return f"₹{_trim(round(a / 1_00_00_000, 2))}{NBSP}crore"
    if a >= 1_00_000:
        return f"₹{round(a / 1_00_000):.0f}{NBSP}lakh"
    return rupees(round(x, -2))


def _trim(v: float, digits: int = 2) -> str:
    return f"{v:.{digits}f}".rstrip("0").rstrip(".")


def pct(x: float, digits: int = 1) -> str:
    text = f"{x:.{digits}f}"
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text + "%"


def months_text(m: float) -> str:
    """'2 years 3 months', '7 months', or 'never'."""
    if _endless(m):
        return "never"
    m = int(math.ceil(m))
    years, months = divmod(m, 12)
    parts = []
    if years:
        parts.append(f"{years} year" + ("s" if years != 1 else ""))
    if months:
        parts.append(f"{months} month" + ("s" if months != 1 else ""))
    return " ".join(parts) or "0 months"


def add_months(start: dt.date, months: int) -> dt.date:
    y, m = divmod(start.month - 1 + months, 12)
    year, month = start.year + y, m + 1
    leap = year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)
    last = [31, 29 if leap else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][month - 1]
    return dt.date(year, month, min(start.day, last))


def month_year(d: dt.date) -> str:
    return d.strftime("%B %Y")


@dataclass
class Line:
    label: str
    value: str
    note: str = ""


@dataclass
class Step:
    text: str
    when: str = ""  # ISO date, when the step has a deadline
    link: str = ""
    link_label: str = ""


@dataclass
class Answer:
    title: str
    headline: str
    tone: str = "neutral"  # good, warn, bad or neutral
    subhead: str = ""  # one plain line under the headline, such as what the answer was worked out from
    figures: list[Line] = field(default_factory=list)
    plan: list[Line] = field(default_factory=list)  # a timeline: label = when, value = what, note = how much
    plan_title: str = ""
    chart: dict | None = None
    history: dict | None = None  # columns for past months and the forecast, shown under the headline
    working: list[Line] = field(default_factory=list)
    working_title: str = "How this is worked out"
    show_working: bool = False  # open the working when it is the main content
    changes: list[str] = field(default_factory=list)
    steps: list[Step] = field(default_factory=list)  # things to do
    facts: list[str] = field(default_factory=list)  # good to know
    assumptions: list[str] = field(default_factory=list)
    sources: list[dict] = field(default_factory=list)
    action: dict | None = None  # one urgent button, such as a helpline
    warning: str = ""  # a problem with what the person entered, shown under the headline
    letter: str = ""  # text the person can copy, such as a complaint
    data: dict = field(default_factory=dict)  # raw numbers for tests and the MCP server

    def figure(self, label: str, value: str, note: str = "") -> None:
        self.figures.append(Line(label, value, note))

    def work(self, label: str, value: str, note: str = "") -> None:
        self.working.append(Line(label, value, note))

    def step(self, text: str, when: str = "", link: str = "", link_label: str = "") -> None:
        self.steps.append(Step(text, when, link, link_label))

    def when(self, when: str, what: str, amount: str = "") -> None:
        self.plan.append(Line(when, what, amount))

    def source(self, label: str, url: str = "") -> None:
        self.sources.append({"label": label, "url": url})

    def line_chart(self, title: str, x_label: str, series: list[dict], mark: dict | None = None, band: dict | None = None) -> None:
        """series: [{"name", "points": [[x, y], ...]}]. mark: {"x", "label"} draws a dashed line.
        band: {"name", "low": points, "high": points} shades a range, such as a forecast's likely range."""
        self.chart = {"kind": "line", "title": title, "x_label": x_label, "series": series, "mark": mark, "band": band}

    def bar_chart(self, title: str, bars: list[dict]) -> None:
        """bars: [{"label", "value", "note"}], drawn largest first as they are given."""
        self.chart = {"kind": "bars", "title": title, "bars": bars}

    def columns(self, title: str, columns: list[dict]) -> None:
        """columns: [{"label", "value"}], the last may add "low", "high" and "next": True for a forecast with its range."""
        self.history = {"kind": "columns", "title": title, "columns": columns}

    def to_dict(self) -> dict:
        d = asdict(self)
        d["data"] = _clean(self.data)
        d["chart"] = _clean(self.chart)
        return d


def _clean(v):
    """Make data JSON-safe: infinities become None."""
    if isinstance(v, float) and (math.isinf(v) or math.isnan(v)):
        return None
    if isinstance(v, dict):
        return {k: _clean(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [_clean(x) for x in v]
    return v


def need(value, name: str, minimum: float = 0, allow_equal: bool = True) -> float:
    """Read a number from user input, with a plain error if it is missing or wrong."""
    if value is None or value == "":
        raise ValueError(f"Enter {name}.")
    try:
        x = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"Enter {name} as a number.") from None
    if math.isnan(x) or (x < minimum if allow_equal else x <= minimum):
        raise ValueError(f"{name[0].upper() + name[1:]} must be {'at least' if allow_equal else 'more than'} {minimum:g}.")
    return x


def optional(value, name: str) -> float:
    """A number the person may leave empty: empty means 0."""
    return 0.0 if value in (None, "") else need(value, name)
