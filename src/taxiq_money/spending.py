"""Where does the money go, and what will next month cost? Read from a bank statement.

1. Read the statement: a CSV export from net banking, or rows pasted as text.
2. Sort each payment into a category with a naive Bayes model trained on Indian bank
   descriptions (scripts/train_models.py). It reads the words and the letter groups
   inside them, so "SHARMA MEDICAL STORE" lands in Health even if it never saw that shop.
3. Forecast next month per category: payments that repeat every month carry over at
   their usual amount. For the rest, gradient-boosted trees (taxiq_money.next_month)
   adjust the weighted average of recent months for festivals, card bills, school fees
   and busy months, and give a range calibrated to hold 8 in 10 months.
4. Point out repeating payments, unusual payments and categories that are rising.
Everything runs on the device. The statement is never sent anywhere.
"""

from __future__ import annotations

import datetime as dt
import math
import random
import re
import statistics
from collections import defaultdict
from dataclasses import dataclass

from taxiq_money import next_month as nm
from taxiq_money.answer import Answer, about_rupees, rupees, short_rupees
from taxiq_money.forecast import quantile

LABELS = {
    "food": "Food and eating out", "groceries": "Groceries", "shopping": "Shopping", "travel": "Travel and cabs",
    "fuel": "Fuel", "bills": "Bills and recharges", "rent": "Rent", "emi": "EMIs and loans", "card": "Credit card bills",
    "invest": "Savings and investments", "insurance": "Insurance", "health": "Health", "education": "Education",
    "subscriptions": "Subscriptions", "cash": "Cash withdrawn", "people": "Sent to people", "other": "Other",
}
# Money that leaves the account but is not spent: shown, but kept out of "spend".
NOT_SPENT = {"invest"}
# Day-to-day spending. Two food orders of about the same size are not a monthly payment.
NEVER_REPEATS = {"food", "groceries", "shopping", "travel", "fuel", "health", "other"}

NOISE = {"upi", "dr", "cr", "ref", "no", "txn", "payment", "paid", "pay", "to", "from", "by", "via", "the", "in", "ind",
         "india", "pvt", "ltd", "limited", "private", "com", "www", "co", "ok", "inr", "rs", "mob", "a", "c", "ac"}


def words(desc: str) -> list[str]:
    t = re.sub(r"[^a-z]+", " ", desc.lower())
    return [w for w in t.split() if len(w) >= 2 and w not in NOISE]


def desc_features(desc: str) -> list[str]:
    """Words and the three-letter groups inside them. Training and the app use the same function."""
    out = []
    for w in words(desc):
        out.append("w:" + w)
        padded = f"^{w}$"
        out += ["g:" + padded[i:i + 3] for i in range(len(padded) - 2)]
    return out


_LOG: dict[str, list[float]] | None = None


def _model():
    from taxiq_money import _spend_model  # written by scripts/train_models.py

    return _spend_model


def _log_table() -> tuple[dict[str, list[float]], list[float]]:
    """log P(feature | category) from the trained counts, with add-half smoothing."""
    global _LOG
    M = _model()
    n = len(M.CATEGORIES)
    vocab = len(M.COUNTS)
    unseen = [math.log(0.5 / (M.TOTALS[c] + 0.5 * vocab)) for c in range(n)]
    if _LOG is None:
        _LOG = {}
        for feat, counts in M.COUNTS.items():
            row = list(unseen)
            for c, k in counts.items():
                row[int(c)] = math.log((k + 0.5) / (M.TOTALS[int(c)] + 0.5 * vocab))
            _LOG[feat] = row
    return _LOG, unseen


def categorise(desc: str) -> tuple[str, float]:
    """(category, how sure the model is, 0 to 1)."""
    M = _model()
    table, unseen = _log_table()
    feats = [f for f in desc_features(desc) if f in table]
    if not feats:
        return "other", 0.0
    n = len(M.CATEGORIES)
    score = [0.0] * n  # equal priors: every category is equally likely before reading
    for f in feats:
        row = table[f]
        for c in range(n):
            score[c] += row[c]
    top = max(score)
    probs = [math.exp(s - top) for s in score]
    total = sum(probs)
    best = max(range(n), key=probs.__getitem__)
    return M.CATEGORIES[best], probs[best] / total


# ---------- reading a statement ----------

@dataclass
class Txn:
    date: dt.date
    desc: str
    amount: float
    credit: bool
    category: str = ""
    sure: float = 0.0
    balance: float | None = None  # the balance after this row, when the statement shows it


MONTHS = {m: i + 1 for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"])}
DATE = re.compile(r"\b(\d{4})-(\d{1,2})-(\d{1,2})\b|\b(\d{1,2})[/\-. ]([A-Za-z]{3,9}|\d{1,2})[/\-., ]+(\d{2,4})\b")
NUMBER = re.compile(r"(?<![\w.])[-+]?(?:\d{1,3}(?:,\d{2,3})+|\d+)(?:\.\d{1,2})?(?![\w])")


def _date(text: str) -> tuple[dt.date | None, tuple[int, int]]:
    m = DATE.search(text)
    if not m:
        return None, (0, 0)
    try:
        if m.group(1):
            y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
        else:
            d, mo_s, y = int(m.group(4)), m.group(5), int(m.group(6))
            mo = int(mo_s) if mo_s.isdigit() else MONTHS.get(mo_s[:3].lower(), 0)
            y += 2000 if y < 100 else 0
        return dt.date(y, mo, d), m.span()
    except ValueError:
        return None, (0, 0)


def _num(s: str) -> float | None:
    s = s.strip().replace(",", "").replace("₹", "")
    if s.lower().endswith(("cr", "dr")):
        s = s[:-2].strip()
    try:
        return float(s) if s else None
    except ValueError:
        return None


CREDIT_WORDS = re.compile(r"\b(?:salary|sal|payroll|refund|reversal|interest|int\.?pd|cashback|received|credited|dividend)\b|\b(?:neft|imps|upi)[ /-]?cr\b|/cr/", re.I)
HEAD = {
    "date": ("date", "txn date", "transaction date", "value date", "tran date"),
    "desc": ("narration", "description", "particulars", "details", "remarks", "transaction details", "transaction remarks"),
    "debit": ("debit", "withdrawal", "withdrawal amt", "withdrawal amount", "debit amount", "dr", "withdrawals", "debit amt"),
    "credit": ("credit", "deposit", "deposit amt", "deposit amount", "credit amount", "cr", "deposits", "credit amt"),
    "amount": ("amount", "txn amount", "transaction amount", "amount (inr)", "amount(inr)"),
    "type": ("type", "dr/cr", "cr/dr", "txn type", "debit/credit"),
    "balance": ("balance", "closing balance", "balance (inr)", "balance(inr)", "available balance", "running balance"),
}


def _split(line: str) -> list[str]:
    for sep in ("\t", ",", ";", "|"):
        if line.count(sep) >= 2:
            return [c.strip().strip('"') for c in re.split(sep + r'(?=(?:[^"]*"[^"]*")*[^"]*$)', line)]
    return []


def parse_statement(text: str) -> list[Txn]:
    """Read rows from a CSV export or pasted text. Rows that are not transactions are skipped."""
    lines = [ln for ln in (text or "").splitlines() if ln.strip()]
    cols: dict[str, int] | None = None
    out: list[Txn] = []
    last_balance: float | None = None
    for line in lines:
        cells = _split(line)
        low = [c.lower() for c in cells]
        if cells and any(c in HEAD["date"] for c in low) and any(c in HEAD["desc"] for c in low):
            cols = {key: i for key, names in HEAD.items() for i, c in enumerate(low) if c in names}
            continue
        if cols and cells and len(cells) > max(cols.values()):
            d, _ = _date(cells[cols["date"]]) if "date" in cols else (None, (0, 0))
            if not d:
                continue
            desc = cells[cols.get("desc", 1)]
            bal = _num(cells[cols["balance"]]) if "balance" in cols else None
            debit = _num(cells[cols["debit"]]) if "debit" in cols else None
            credit = _num(cells[cols["credit"]]) if "credit" in cols else None
            if debit:
                out.append(Txn(d, desc, abs(debit), False, balance=bal))
            elif credit:
                out.append(Txn(d, desc, abs(credit), True, balance=bal))
            elif "amount" in cols:
                amt = _num(cells[cols["amount"]])
                if not amt:
                    continue
                kind = cells[cols["type"]].lower() if "type" in cols else ""
                is_credit = kind.startswith("c") if kind else (amt > 0 and bool(CREDIT_WORDS.search(desc)))
                out.append(Txn(d, desc, abs(amt), is_credit, balance=bal))
            continue
        # Pasted text: date, description, amount, then maybe Dr/Cr and the balance.
        d, (s, e) = _date(line)
        if not d:
            continue
        rest = line[e:]
        nums = list(NUMBER.finditer(rest))
        nums = [m for m in nums if "," in m.group() or "." in m.group() or len(m.group().lstrip("+-")) <= 7]
        if not nums:
            continue
        first = nums[0] if len(nums) == 1 else nums[-2]
        amount = abs(float(first.group().replace(",", "")))
        balance = float(nums[-1].group().replace(",", "")) if len(nums) >= 2 else None
        desc = rest[:first.start()].strip(" -|,")
        after = rest[first.end():first.end() + 6].lower()
        if re.match(r"\s*\(?cr\b", after) or first.group().startswith("+"):
            is_credit = True
        elif re.match(r"\s*\(?dr\b", after) or first.group().startswith("-"):
            is_credit = False
        elif balance is not None and last_balance is not None and abs(abs(balance - last_balance) - amount) < 1:
            is_credit = balance > last_balance
        else:
            is_credit = bool(CREDIT_WORDS.search(desc))
        last_balance = balance
        if amount and desc:
            out.append(Txn(d, desc, amount, is_credit, balance=balance))
    return out


# ---------- the forecast ----------

# Bank and UPI app codes inside descriptions. They say nothing about the payee.
BANK_CODES = {"sbin", "hdfc", "icic", "utib", "kkbk", "yesb", "barb", "punb", "cnrb", "ubin", "idib", "ioba", "ybl", "ibl", "axl",
              "apl", "oksbi", "okaxis", "okicici", "okhdfcbank", "hdfcbank", "icicibank", "paytm", "nach", "ach", "pos", "imps",
              "neft", "rtgs", "bil", "bpay", "onl", "ecom", "atw", "nfs", "si", "mandate", "autopay", "icici", "axisbank",
              "sbi", "kotak", "yes", "citi"}


# Words in descriptions that say how the money moved, not who got it.
FILLER = {"of", "and", "for", "transfer", "trf", "tfr", "debit", "credit", "debited", "pg", "payu", "razorpay", "billdesk",
          "ccavenue", "cashfree", "txn", "mmt", "inb", "ib", "ecs", "emi", "bill", "wdl", "withdrawal", "cc", "card", "atm",
          "auto", "sent", "refund", "premium", "pd"}
CARD_BANKS = {"hdfc", "sbi", "sbicard", "icici", "axis", "kotak", "amex", "citi", "rbl", "idfc", "indusind", "yes", "onecard",
              "bob", "au", "hsbc"}
ACRONYMS = {"hdfc": "HDFC", "sbi": "SBI", "sbicard": "SBI", "icici": "ICICI", "lic": "LIC", "atm": "ATM", "rbl": "RBL",
            "idfc": "IDFC", "bob": "BOB", "au": "AU", "hsbc": "HSBC", "bsnl": "BSNL", "irctc": "IRCTC", "bescom": "BESCOM",
            "msedcl": "MSEDCL", "bse": "BSE", "nse": "NSE", "mf": "MF", "sip": "SIP", "amex": "Amex", "indusind": "IndusInd",
            "onecard": "OneCard", "yes": "Yes Bank", "iocl": "IOCL", "bpcl": "BPCL", "hpcl": "HPCL"}
LOWER = {"card", "bill", "cash", "and", "of"}


def _telling(desc: str, n: int) -> str:
    """The first n words that name the payee: no bank codes, month names, masked card digits or repeats."""
    out: list[str] = []
    for x in words(re.sub(r"\b[A-Z]{4}0[A-Z0-9]{6}\b", " ", desc)):  # drop IFSC codes such as HDFC0001234
        if x not in BANK_CODES and x not in MONTHS and x not in FILLER and set(x) != {"x"} and x not in out:
            out.append(x)
    return " ".join(out[:n])


def _name(t: Txn, n: int = 2) -> str:
    """Who got the money, in lower case. Card bills keep the bank's name, which is the payee."""
    low = re.findall(r"[a-z]+", t.desc.lower())
    if t.category == "card":
        return f"{next((w for w in low if w in CARD_BANKS), '')} card bill".strip()
    if t.category == "cash" and any(w in ("atm", "wdl", "atw", "nfs") for w in low):
        return "atm cash"
    return _telling(t.desc, n)


def _nice(name: str) -> str:
    """A payee name to show: 'hdfc card bill' becomes 'HDFC card bill'."""
    out = [ACRONYMS.get(w) or (w if w in LOWER else w.capitalize()) for w in name.split()]
    if out:
        out[0] = out[0][0].upper() + out[0][1:]
    return " ".join(out)


def _key(t: Txn) -> str:
    """The payee, for spotting repeats."""
    return f"{t.category}:{_name(t)}"


def _month(d: dt.date) -> tuple[int, int]:
    return d.year, d.month


def _month_name(m: tuple[int, int]) -> str:
    return dt.date(m[0], m[1], 1).strftime("%B")


def _day(d: dt.date) -> str:
    return f"{d.day} {d.strftime('%b')}"


@dataclass
class Read:
    """A statement read and sorted: what both forecasts start from."""
    txns: list[Txn]
    debits: list[Txn]
    start: dt.date
    end: dt.date
    full: list[tuple[int, int]]            # months with 25 days or more in the statement
    cover: dict[tuple[int, int], tuple[int, int]]  # month: (days in the statement, days in the month)
    repeats: dict[str, tuple[float, int]]  # payee key: (usual amount, usual day of the month)
    repeat_ids: set[int]
    income: list[tuple[str, float, int]]   # repeating money in: (payer, usual amount, usual day)


def _repeating(ts: list[Txn], months: int) -> tuple[float, int] | None:
    """(usual amount, usual day) if these rows repeat about monthly at about the same amount."""
    seen = {_month(t.date) for t in ts}
    if len(seen) < max(2, months - 1) or len(ts) > len(seen) + 1:
        return None
    mid = statistics.median(t.amount for t in ts)
    if any(abs(t.amount - mid) > 0.15 * mid for t in ts):
        return None
    return mid, int(statistics.median(t.date.day for t in ts))


def read(statement: str) -> Read:
    txns = sorted(parse_statement(statement), key=lambda t: t.date)
    debits = [t for t in txns if not t.credit]
    if len(debits) < 8:
        raise ValueError("TaxIQ could not read enough payments. Paste at least one month of your statement, "
                         "with a date, a description and an amount on each row.")
    for t in debits:
        t.category, t.sure = categorise(t.desc)
    start, end = txns[0].date, txns[-1].date
    if (end - start).days < 25:
        raise ValueError("Paste at least one full month of your statement, so TaxIQ can see a whole month of spending.")

    def covered(m: tuple[int, int]) -> int:
        first = dt.date(m[0], m[1], 1)
        nxt = dt.date(m[0] + (m[1] == 12), m[1] % 12 + 1, 1)
        return (min(end, nxt - dt.timedelta(days=1)) - max(start, first)).days + 1
    months = sorted({_month(t.date) for t in txns})
    full = [m for m in months if covered(m) >= 25] or months
    cover = {m: (covered(m), (dt.date(m[0] + (m[1] == 12), m[1] % 12 + 1, 1) - dt.timedelta(days=1)).day) for m in months}

    by_key: dict[str, list[Txn]] = defaultdict(list)
    for t in debits:
        by_key[_key(t)].append(t)
    repeats = {k: r for k, ts in by_key.items() if k.split(":")[0] not in NEVER_REPEATS and (r := _repeating(ts, len(full)))}
    repeat_ids = {id(t) for k in repeats for t in by_key[k]}
    by_payer: dict[str, list[Txn]] = defaultdict(list)
    for t in txns:
        if t.credit:
            by_payer[_telling(t.desc, 3)].append(t)
    income = [(k, *r) for k, ts in by_payer.items() if (r := _repeating(ts, len(full)))]
    return Read(txns, debits, start, end, full, cover, repeats, repeat_ids, income)


def _payee(key: str) -> str:
    name = key.split(":", 1)[1]
    return _nice(name) if name else LABELS[key.split(":")[0]]


# ---------- unusual payments: an isolation forest ----------

def _isolation_scores(points: list[list[float]], trees: int = 150, sample: int = 64, seed: int = 11) -> list[float]:
    """Isolation forest (Liu, Ting and Zhou, 2008). Random cuts isolate odd points in fewer steps.

    Returns a score per point from 0 to 1. Above about 0.6 the point is unusual.
    """
    rng = random.Random(seed)
    n = len(points)
    size = min(sample, n)

    def c(m: int) -> float:  # average path length of an unsuccessful search in a binary tree
        return 2 * (math.log(m - 1) + 0.5772156649) - 2 * (m - 1) / m if m > 2 else (1.0 if m == 2 else 0.0)

    def build(idx: list[int], depth: int, limit: int):
        if depth >= limit or len(idx) <= 1:
            return len(idx)
        dims = [d for d in range(len(points[0])) if min(points[i][d] for i in idx) < max(points[i][d] for i in idx)]
        if not dims:
            return len(idx)
        d = rng.choice(dims)
        lo, hi = min(points[i][d] for i in idx), max(points[i][d] for i in idx)
        cut = rng.uniform(lo, hi)
        return (d, cut, build([i for i in idx if points[i][d] < cut], depth + 1, limit),
                build([i for i in idx if points[i][d] >= cut], depth + 1, limit))

    def path(node, x: list[float]) -> float:
        depth = 0
        while isinstance(node, tuple):
            d, cut, left, right = node
            node = left if x[d] < cut else right
            depth += 1
        return depth + c(node)

    limit = math.ceil(math.log2(size)) if size > 1 else 1
    forest = [build(rng.sample(range(n), size), 0, limit) for _ in range(trees)]
    norm = c(size) or 1.0
    return [2 ** (-statistics.mean(path(t, x) for t in forest) / norm) for x in points]


def unusual(r: Read) -> list[tuple[Txn, float]]:
    """Payments that stand out by their size for their category and how often that category is used."""
    pool = [t for t in r.debits if id(t) not in r.repeat_ids]
    if len(pool) < 10:
        return []
    logs: dict[str, list[float]] = defaultdict(list)
    for t in pool:
        logs[t.category].append(math.log1p(t.amount))
    share = {c: len(v) / len(pool) for c, v in logs.items()}
    pts = [[math.log1p(t.amount), math.log1p(t.amount) - statistics.median(logs[t.category]), share[t.category]] for t in pool]
    scores = _isolation_scores(pts)
    skip = NOT_SPENT | {"card"}
    odd = [(t, sc) for t, sc in zip(pool, scores) if sc >= 0.6 and t.amount >= 2000 and t.category not in skip]
    return sorted(odd, key=lambda ts: -ts[1])[:3]


# ---------- next month's spending ----------

# Spending that happens every few days, so a part month can be scaled up to a whole month.
DAILY = {"food", "groceries", "shopping", "travel", "fuel", "health", "cash", "people", "other"}


def _pc(v: float) -> str:
    return f"{v:.1f}".rstrip("0").rstrip(".") + "%"


def _join(items: list[str]) -> str:
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def _used(r: Read) -> list[tuple[int, int]]:
    """Full months, and part months of a week or more."""
    return [m for m in sorted(r.cover) if r.cover[m][0] >= 7]


def _months_text(r: Read, used: list[tuple[int, int]]) -> str:
    out = []
    for m in used:
        got, length = r.cover[m]
        if got >= 25:
            out.append(_month_name(m))
        elif m == _month(r.end):
            out.append(f"the first {got} days of {_month_name(m)}")
        else:
            out.append(f"the last {got} days of {_month_name(m)}")
    return _join(out)


def _why(cat: str, change: float, x: list[float] | None) -> str:
    """A plain reason for a change the model made, for the patterns it was trained to see."""
    if not x:
        return ""
    last, card = x[nm.NAMES.index("last")], x[nm.NAMES.index("card_surge")]
    if cat == "card" and change > 0 and card > 1.05:
        return "a card bill follows last month's spending, which was higher than usual"
    if cat == "card" and change < 0 and card < 0.95:
        return "a card bill follows last month's spending, which was lower than usual"
    if cat == "education" and change < 0:
        return "school fees are not due every month"
    if change < 0 and last > 1.3:
        return "it was high last month, and a busy month is often followed by a quieter one"
    return ""


def spending_forecast(statement: str, monthly_income: float = 0) -> Answer:
    """Next month's likely spending, from a bank statement."""
    r = read(statement)
    full, used = r.full, _used(r)
    odd = unusual(r)
    one_off = {id(t) for t, _ in odd}
    debits = [t for t in r.debits if id(t) not in one_off]  # one-off payments are not expected again
    cats = sorted({t.category for t in debits})
    # Each category's spending in each month, without the payments that repeat every month.
    grid: dict[str, list[float]] = {}
    fixed_of: dict[str, float] = {}
    for c in cats:
        values: list[float | None] = []
        for m in used:
            got, length = r.cover[m]
            amount = sum(t.amount for t in debits if t.category == c and _month(t.date) == m and id(t) not in r.repeat_ids)
            if c in DAILY:
                values.append(amount * length / got)  # a part month scaled up to a whole month
            else:
                values.append(amount if got >= 25 or amount else None)  # a monthly bill may not have come yet
        known = [v for v in values if v is not None]
        fill = statistics.mean(known) if known else 0.0
        grid[c] = [fill if v is None else v for v in values]
        fixed_of[c] = sum(v for k, (v, _) in r.repeats.items() if k.startswith(c + ":"))

    # The model: how next month compares with the weighted average, per category and for the total.
    target = nm.next_month(used[-1])
    learnt = [c for c in cats if c in nm.CATS]
    totals = [sum(grid[c][i] for c in learnt) for i in range(len(used))]
    total_base = nm.weighted(totals)
    surge = nm.surges({c: grid[c] for c in learnt})
    forecast: dict[str, float] = {}
    plain: dict[str, float] = {}
    usual: dict[str, float] = {}
    festival_extra = 0.0
    read_by_model: dict[str, list[float]] = {}
    for c in cats:
        base = nm.weighted(grid[c])
        guess = base
        if c in nm.CATS and base > 0:
            x = nm.features(c, grid[c], used, target, surge)
            read_by_model[c] = list(x)
            guess = base * nm.predict(x)[1]
            if x[nm.NAMES.index("festival")] > 0:  # what the festival adds: the same forecast with no festival
                x[nm.NAMES.index("festival")] = 0.0
                festival_extra += max(0.0, guess - base * nm.predict(x)[1])
        forecast[c] = fixed_of[c] + guess
        plain[c] = fixed_of[c] + base
        usual[c] = fixed_of[c] + statistics.mean(grid[c])
    spend_cats = [c for c in cats if c not in NOT_SPENT]
    total = sum(forecast[c] for c in spend_cats)
    plain_total = sum(plain[c] for c in spend_cats)
    low = high = total
    if total_base > 0:  # the range of the total, stretched by the calibration factor
        lo, mid, hi = nm.predict(nm.features("total", totals, used, target, surge))
        rest = total - sum(forecast[c] - fixed_of[c] for c in learnt)
        widen = nm._model().WIDEN
        low = min(total, rest + total_base * max(0.0, mid - widen * (mid - lo)))
        high = max(total, rest + total_base * (mid + widen * (hi - mid)))
    regular = sum(amount for _n, amount, _d in r.income)
    credits = [t for t in r.txns if t.credit]
    if monthly_income:
        income, income_note = monthly_income, "as you entered it"
    elif regular:
        income, income_note = regular, "money that comes in every month, such as salary"
    elif credits:
        income = sum(t.amount for t in credits if _month(t.date) in full) / len(full)
        income_note = "all money in, as nothing comes in every month"
    else:
        income, income_note = 0.0, ""
    saved = sum(forecast[c] for c in cats if c in NOT_SPENT)
    left = income - total - saved if income else None
    used_text = _months_text(r, used)

    a = Answer("Spending forecast", f"Next month you will likely spend about {about_rupees(total)}. Worked out from {used_text}.")
    if left is not None and left < 0:
        a.tone = "bad"
    elif left is not None and left < 0.1 * income:
        a.tone = "warn"
    N = nm._model().EVAL
    a.figure("Likely range", f"{short_rupees(math.floor(low / 100) * 100)} to {short_rupees(math.ceil(high / 100) * 100)}",
             "8 in 10 months should fall in this range" + (": only 1 month to learn from" if len(used) == 1 else ""))
    if income:
        a.figure("Money in a month", rupees(income), income_note)
        a.figure("Likely left over", rupees(left), f"after {short_rupees(saved)} into savings and investments" if saved else "")
    order = sorted(cats, key=lambda c: -forecast[c])
    a.bar_chart("Next month by category", [
        {"label": LABELS[c], "value": round(forecast[c]), "note": "repeats every month" if fixed_of[c] and abs(forecast[c] - fixed_of[c]) < 1 else ""}
        for c in order if forecast[c] >= 1])

    a.working_title = "How the forecast is worked out"
    a.work("Payments read", str(len(r.debits)), f"{_day(r.start)} to {_day(r.end)}; used: {used_text}")
    unsure = sum(1 for t in r.debits if t.sure < 0.5)
    a.work("Sorted by the payment model", f"{len(r.debits) - unsure} of {len(r.debits)}", f"{unsure} with low confidence" if unsure else "all with good confidence")
    for c in order:
        a.work(LABELS[c], rupees(forecast[c]), f"weighted average {rupees(plain[c])}, usually {rupees(usual[c])} a month")
    part = any(r.cover[m][0] < 25 for m in used)
    a.work("Weighted average of your months", rupees(plain_total), "newest month counting most"
           + ("; a part month is scaled up to a whole month" if part else ""))
    a.work("Method", "gradient-boosted trees", f"{N['trees']} trees per quantile, trained on {N['households']:,} generated Indian households. "
           "Repeating payments carry over at their usual amount")

    if r.repeats:
        named = sorted(r.repeats.items(), key=lambda kv: -kv[1][0])
        shown = ", ".join(f"{_payee(k)} {rupees(v)}" for k, (v, _) in named[:6])
        a.facts.append(f"These repeat every month: {shown}. Together {rupees(sum(v for v, _ in r.repeats.values()))}.")
        subs = [_payee(k) for k, _ in named if k.startswith("subscriptions:")]
        if subs:
            a.step(f"Check that you still use {_join(subs)}.")
    if odd:
        listed = "; ".join(f"{rupees(t.amount)} on {_day(t.date)} to {_nice(_name(t, 3)) or t.desc[:30]}" for t, _ in odd)
        a.step(f"Check these unusual payments: {listed}. They are left out of the forecast as one-offs.")
    if len(full) >= 2:
        last, before = full[-1], full[:-1]
        for c in spend_cats:
            now = sum(t.amount for t in debits if t.category == c and _month(t.date) == last)
            was = statistics.mean(sum(t.amount for t in debits if t.category == c and _month(t.date) == m) for m in before)
            if now > 1.4 * was and now - was > 2000:
                a.facts.append(f"{LABELS[c]} went up from about {rupees(was)} to {rupees(now)} in {_month_name(last)}.")
    if left is not None and left < 0:
        a.warning = f"At this rate you spend {short_rupees(-left)} more than comes in each month."
    moved = sorted(((forecast[c] - plain[c], c) for c in learnt if abs(forecast[c] - plain[c]) >= max(1000.0, 0.1 * plain[c])),
                   key=lambda dc: -abs(dc[0]))
    for d, c in reversed(moved[:3]):
        why = _why(c, d, read_by_model.get(c))
        a.facts.insert(0, f"The model expects {rupees(abs(d))} {'more' if d > 0 else 'less'} on {LABELS[c].lower()} than a weighted average of your months"
                          + (f": {why}." if why else "."))
    if festival_extra >= 500:
        d = dt.date(target[0], *nm.DIWALI[target[0]])
        a.facts.insert(0, f"Diwali is on {d.day} {d.strftime('%B')}. The model expects about {rupees(festival_extra)} more for the festival, "
                          "mostly shopping, gifts and eating out.")
    a.facts.append(f"In tests on {N['test_households']} households it had not seen, the model's forecast of spending, without rent, EMIs and SIPs, was off by "
                   f"{_pc(N['model_error'])} on average, against {_pc(N['average_error'])} for a weighted average of past months. "
                   f"{_pc(N['range_inside'])} of months fell inside its range.")
    M = _model()
    a.facts.append(f"The model that sorts payments was right on {_pc(M.EVAL['seen_accuracy'])} of new descriptions from shops it knows, "
                   f"and {_pc(M.EVAL['unseen_accuracy'])} from shops it had never seen. A payment it was unsure of may be in the wrong category.")
    a.facts.append("Unusual payments are found by an isolation forest. It flags payments that stand apart from the rest of their category by size.")
    a.assumptions.append("The forecast model learnt from generated households built on Indian spending patterns, not from real statements. "
                         "One-off costs such as a wedding or a hospital bill are not predicted.")
    a.assumptions.append("Money moved to your own savings or investments is shown, but not counted as spending.")
    a.data = {"total": total, "low": low, "high": high, "plain": plain_total, "income": income, "repeats": len(r.repeats),
              "by_category": {c: forecast[c] for c in cats}, "read": len(r.txns), "months_used": len(used), "festival": festival_extra}
    return a


# ---------- will the balance last? ----------

SIMULATIONS = 1000
BOUNCE = "A bounced EMI or SIP brings a charge from the bank and often another from the lender, and a bounced EMI can lower your credit score."


def _on_day(day: int, d: dt.date) -> bool:
    """True if a payment due on `day` of each month falls on date d (a short month uses its last day)."""
    last = (dt.date(d.year + (d.month == 12), d.month % 12 + 1, 1) - dt.timedelta(days=1)).day
    return d.day == min(day, last)


def _down(x: float) -> str:
    """Rupees rounded down to the hundred, so a lowest balance is never shown higher than it is."""
    return rupees(math.floor(x / 100) * 100)


def cash_flow(statement: str, balance_now: float | None = None, days_ahead: float = 30, keep_minimum: float = 0) -> Answer:
    """The bank balance for the next weeks, day by day, simulated 1,000 times from your own statement."""
    r = read(statement)
    days = int(days_ahead or 30)
    if not 7 <= days <= 92:
        raise ValueError("Forecast between 7 and 92 days.")
    keep_minimum = float(keep_minimum or 0)
    shown_balance = next((t.balance for t in reversed(r.txns) if t.balance is not None), None)
    given = balance_now not in (None, "")
    bal0 = float(balance_now) if given else shown_balance
    if bal0 is None:
        raise ValueError("Enter your balance today. This statement does not show the balance.")

    # Day-to-day spending: every payment that does not repeat, per calendar day of the statement.
    span = (r.end - r.start).days + 1
    daily = [0.0] * span
    skip = NOT_SPENT | {"card"}
    one_off = {id(t) for t, _ in unusual(r)}  # a big one-off purchase is not expected again
    for t in r.debits:
        if id(t) not in r.repeat_ids and id(t) not in one_off and t.category not in skip:
            daily[(t.date - r.start).days] += t.amount
    weeks = [daily[i:i + 7] for i in range(0, span - 6)]
    # Card bills come once a month but vary, so they count as repeating at their average.
    cards = [t for t in r.debits if t.category == "card" and id(t) not in r.repeat_ids]
    fixed = [(k, v, day) for k, (v, day) in r.repeats.items()]
    if cards:
        per: dict[tuple[int, int], float] = defaultdict(float)
        for t in cards:
            per[_month(t.date)] += t.amount
        bills = [per[m] for m in sorted(per)]
        weights = range(1, len(bills) + 1)  # newest month weighs most, as in the spending forecast
        fixed.append(("card:", sum(w * v for w, v in zip(weights, bills)) / sum(weights), int(statistics.median(t.date.day for t in cards))))
    dates = [r.end + dt.timedelta(days=i + 1) for i in range(days)]

    # What comes in and goes out on each date, worked out once rather than in every simulation.
    money_in = [sum(amount for _n, amount, day in r.income if _on_day(day, d)) for d in dates]
    going_out = [[(key, amount) for key, amount, day in fixed if _on_day(day, d)] for d in dates]
    rng = random.Random(2025)
    paths: list[list[float]] = []
    lowest: list[float] = []
    short_at: dict[tuple[str, dt.date], int] = defaultdict(int)
    for _ in range(SIMULATIONS):
        bal, path, block = bal0, [], []
        for i, d in enumerate(dates):
            if not block:
                block = list(rng.choice(weeks))  # a random real week, so busy weekends stay together
            bal += money_in[i] - block.pop(0)
            for key, amount in going_out[i]:
                if bal - amount < keep_minimum:
                    short_at[(key, d)] += 1
                bal -= amount
            path.append(bal)
        paths.append(path)
        lowest.append(min(path))

    cols = [sorted(p[i] for p in paths) for i in range(days)]
    p10 = [quantile(c, 0.1) for c in cols]
    p50 = [quantile(c, 0.5) for c in cols]
    p90 = [quantile(c, 0.9) for c in cols]
    short = sum(1 for lo in lowest if lo < keep_minimum) / SIMULATIONS
    worst_day = min(range(days), key=p50.__getitem__)
    ranked = sorted(lowest)
    low_mid, low_bad = quantile(ranked, 0.5), quantile(ranked, 0.1)
    floor = "your minimum balance" if keep_minimum else "zero"

    if bal0 < keep_minimum:
        a = Answer("Cash-flow forecast", f"Your balance of {rupees(bal0)} is already below {floor}"
                                         + (f" of {rupees(keep_minimum)}." if keep_minimum else "."), tone="bad")
    elif short >= 0.2:
        a = Answer("Cash-flow forecast", f"There is a {round(short * 100)}% chance your balance falls below {floor} in the next {days} days.",
                   tone="bad" if short >= 0.5 else "warn")
    elif short >= 0.05:
        a = Answer("Cash-flow forecast", f"Your balance will most likely last the next {days} days, "
                                         f"with a {round(short * 100)}% chance of falling below {floor}.", tone="warn")
    else:
        a = Answer("Cash-flow forecast", f"Your balance will most likely stay above {floor} for the next {days} days.")
    a.figure("Lowest balance, most likely", f"about {_down(low_mid)}", f"around {_day(dates[worst_day])}")
    a.figure("Lowest balance, bad case", f"about {_down(low_bad)}", "1 in 10 simulated months go lower")
    a.figure(f"Chance of going below {floor}", f"{round(short * 100)}%", f"in {SIMULATIONS:,} simulated months")
    start = [[0, round(bal0)]]
    a.line_chart("Your balance, day by day", "Days after your statement ends", [
        {"name": "Most likely", "points": start + [[i + 1, round(v)] for i, v in enumerate(p50)]},
    ], band={"name": "8 in 10 simulated months", "low": start + [[i + 1, round(v)] for i, v in enumerate(p10)],
             "high": start + [[i + 1, round(v)] for i, v in enumerate(p90)]})
    if short_at:
        (key, d), n = max(short_at.items(), key=lambda kv: kv[1])
        if n / SIMULATIONS >= 0.05:
            amount = next(v for k, v, _ in fixed if k == key)
            i = (d - dates[0]).days
            before = quantile(cols[i - 1], 0.1) if i > 0 else bal0
            more = max(500.0, amount + keep_minimum - before)
            a.chart["mark"] = {"x": i + 1, "label": _payee(key)}
            a.step(f"{_payee(key)} of {rupees(amount)} goes out on {_day(d)}. In {round(n / SIMULATIONS * 100)}% of simulated months "
                   f"the money is not there. To be safe in 9 of 10 months, keep about {rupees(math.ceil(more / 500) * 500)} more in the account before then.")
            a.facts.append(BOUNCE)
    if low_mid < keep_minimum + 10_000:
        a.step(f"Your balance gets thin around {_day(dates[worst_day])}. Move big one-off purchases to after your salary.")
    a.working_title = "How the forecast is worked out"
    a.work("Balance at the start", rupees(bal0), "as you entered it" if given else f"from the statement on {_day(r.end)}")
    for name, amount, day in r.income:
        a.work("Money in", rupees(amount), f"{_nice(name) or 'Regular credit'}, around day {day} of each month")
    for key, amount, day in sorted(fixed, key=lambda f: f[2]):
        a.work(_payee(key), rupees(amount), f"around day {day} of each month")
    typical = statistics.median(sum(w) for w in weeks) if weeks else 0
    a.work("Day-to-day spending", f"{rupees(typical)} a week", "the middle week in your statement")
    a.work("Simulated months", f"{SIMULATIONS:,}", "each day's spending comes from a real week of your statement, drawn at random")
    a.assumptions.append("Repeating payments and salary arrive on their usual day. Day-to-day spending looks like the weeks in your statement.")
    a.assumptions.append("Card bills vary, so TaxIQ uses their average, newest month counting most, on their usual day.")
    a.data = {"short_chance": short, "lowest_mid": low_mid, "lowest_bad": low_bad, "start_balance": bal0, "days": days}
    return a
