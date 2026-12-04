"""The family money file: who owns what, who owes what, and what needs attention.

The file stays on the person's device. Schema "taxiq/v1":

    {"schema": "taxiq/v1",
     "people": [{"id": "p1", "name": "You", "relation": "self"}],
     "items": [{"id": "i1", "owner": "p1", "kind": "bank", "name": "SBI savings",
                "value": 120000, "nominee": "Mother", "emi": 0, "rate": 0, "date": "2027-03-01",
                "covers": ["p1", "p2"]}],
     "monthly": {"take_home": 60000, "essentials": 30000}}

`value` is the balance for assets, the amount owed for loans and cards, and the sum
insured for cover. `date` is the maturity date of an FD and the renewal date of cover.
`covers` lists who a health cover includes; it defaults to the owner.
"""

from __future__ import annotations

import datetime as dt

from taxiq_money.answer import Answer, rupees, short_rupees

SCHEMA = "taxiq/v1"

KINDS = {
    # kind: (label, group)
    "bank": ("Bank account", "asset"),
    "fd": ("Fixed deposit", "asset"),
    "mutual_fund": ("Mutual funds", "asset"),
    "shares": ("Shares", "asset"),
    "epf": ("EPF", "asset"),
    "ppf": ("PPF", "asset"),
    "nps": ("NPS", "asset"),
    "gold": ("Gold", "asset"),
    "property": ("Property", "asset"),
    "vehicle": ("Vehicle", "asset"),
    "other_asset": ("Other savings", "asset"),
    "home_loan": ("Home loan", "debt"),
    "other_loan": ("Other loan", "debt"),
    "credit_card": ("Credit card", "debt"),
    "life_cover": ("Life cover", "cover"),
    "health_cover": ("Health cover", "cover"),
}
LIQUID = ("bank", "fd")
NEEDS_NOMINEE = ("bank", "fd", "mutual_fund", "shares", "epf", "ppf", "nps", "life_cover")


def _num(x) -> float:
    try:
        return float(x or 0)
    except (TypeError, ValueError):
        return 0.0


def summary(file: dict, today: dt.date | None = None) -> Answer:
    """What the family has and owes, and every gap worth fixing, most urgent first."""
    if not file or file.get("schema") != SCHEMA:
        raise ValueError("This is not a TaxIQ money file.")
    today = today or dt.date.today()
    people = {p["id"]: p.get("name") or "Someone" for p in file.get("people", [])}
    items = [i for i in file.get("items", []) if i.get("kind") in KINDS]
    monthly = file.get("monthly", {})
    take_home = _num(monthly.get("take_home"))
    essentials = _num(monthly.get("essentials"))

    totals = {"asset": 0.0, "debt": 0.0}
    by_kind: dict[str, float] = {}
    emis = 0.0
    for i in items:
        group = KINDS[i["kind"]][1]
        v = _num(i.get("value"))
        by_kind[i["kind"]] = by_kind.get(i["kind"], 0.0) + v
        if group in totals:
            totals[group] += v
        if group == "debt":
            emis += _num(i.get("emi"))
    net = totals["asset"] - totals["debt"]
    liquid = sum(by_kind.get(k, 0.0) for k in LIQUID)

    a = Answer("Your money", "")
    if not items:
        a.headline = "Add what your family has and owes. It stays on this device."
        a.data = {"net": 0}
        return a
    if not totals["asset"] and not totals["debt"]:
        a.headline = "Add a bank account, a loan or a card to see what your family has and owes."
    else:
        a.headline = f"After debts, your family has {short_rupees(net)}." if net >= 0 else f"Your family owes {short_rupees(-net)} more than it has."
        a.figure("You have", short_rupees(totals["asset"]))
    if totals["debt"]:
        a.figure("You owe", short_rupees(totals["debt"]))
    for pid, name in people.items():
        mine = [i for i in items if i.get("owner") == pid]
        if mine:
            own = sum(_num(i.get("value")) * {"asset": 1, "debt": -1}.get(KINDS[i["kind"]][1], 0) for i in mine)
            a.work(name, rupees(own), "has minus owes")

    if by_kind.get("home_loan") and not by_kind.get("property"):
        a.step("Add the home that the home loan is for, at its value today. Without it, TaxIQ counts the loan but not the home.")

    dated: list[tuple[str, str]] = []
    for i in items:
        d = i.get("date")
        if not d:
            continue
        try:
            days = (dt.date.fromisoformat(d) - today).days
        except ValueError:
            continue
        name = i.get("name") or KINDS[i["kind"]][0]
        if i["kind"] in ("life_cover", "health_cover") and 0 <= days <= 45:
            dated.append((d, f"{name} renews in {days} days. Pay on time: a lapse restarts the waiting periods."))
        elif i["kind"] == "fd" and 0 <= days <= 60:
            dated.append((d, f"{name} matures in {days} days. Decide where the money goes before it renews by itself."))
    for d, text in sorted(dated):
        a.step(text, when=d)
    if by_kind.get("credit_card"):
        a.step(f"You owe {rupees(by_kind['credit_card'])} on credit cards at card interest. Clear it before you invest.")
    if take_home and emis / take_home > 0.5:
        a.step(f"EMIs take {emis / take_home * 100:.0f}% of take-home pay. Make a plan under My EMIs or card bills feel heavy.", link="#/s/debts", link_label="My EMIs or card bills feel heavy")
    if essentials and liquid / essentials < 6:
        a.step(f"Your bank balance and FDs cover {liquid / essentials:.1f} months of essentials. Build it to 6 months ({rupees(essentials * 6)}).")
    for i in items:
        if i["kind"] in NEEDS_NOMINEE and not (i.get("nominee") or "").strip():
            a.step(f"Add a nominee to {i.get('name') or KINDS[i['kind']][0]} ({people.get(i.get('owner'), 'someone')}).")
    covered = set()
    for i in items:
        if i["kind"] == "health_cover":
            covered.update(i.get("covers") or [i.get("owner")])
    missing = ["you" if pid == "p1" and name == "You" else name for pid, name in people.items() if pid not in covered]
    if missing:
        who = missing[0] if len(missing) == 1 else ", ".join(missing[:-1]) + " and " + missing[-1]
        a.step(f"No health cover is listed for {who}. Add a policy, or tick them under Who it covers.")
    a.tone = "warn" if a.steps else "good"
    a.data = {"net": net, "assets": totals["asset"], "debts": totals["debt"], "liquid": liquid, "emis": emis, "by_kind": by_kind}
    return a
