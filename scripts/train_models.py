"""Train TaxIQ's models and measure them on data they have not seen.

    python scripts/train_models.py          (needs: pip install onnxruntime tokenizers huggingface_hub numpy scikit-learn)

1. Scam messages, TaxIQ's own model: logistic regression on words and word pairs
   (taxiq_money.messages.features), trained on data/messages.tsv.
2. Scam messages, open-source model: all-MiniLM-L6-v2 (the same ONNX file the browser
   runs) turns each message into 384 numbers; a logistic regression on top is trained here.
3. Bank descriptions: naive Bayes on words and three-letter groups
   (taxiq_money.spending.desc_features), trained on descriptions built from Indian
   merchants and bank formats below.
4. Next month's spending: gradient-boosted trees (scikit-learn), trained on generated
   households (scripts/households.py) and tested on households held back.

Writes src/taxiq_money/_message_model.py, src/taxiq_money/_spend_model.py, _next_model.py and
web/public/models/scam-minilm.json, copies the open-source model into web/public/models
so the site can serve it, and prints every test result.
"""

from __future__ import annotations

import json
import math
import random
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from taxiq_money.messages import features  # noqa: E402
from taxiq_money.spending import desc_features  # noqa: E402

SEED = 7
OPEN_MODEL = "Xenova/all-MiniLM-L6-v2"
OPEN_FILE = "onnx/model_quantized.onnx"  # what transformers.js loads with dtype "q8"
# L2 strength, picked by 5-fold tests over 1e-4 to 3e-3.
L2_OWN = 1e-4
L2_OPEN = 1e-4


# ---------- shared ----------

def folds(labels: list[int], k: int = 5) -> list[list[int]]:
    """Stratified folds: each fold has the same share of scams."""
    rng = random.Random(SEED)
    out: list[list[int]] = [[] for _ in range(k)]
    for cls in (0, 1):
        idx = [i for i, y in enumerate(labels) if y == cls]
        rng.shuffle(idx)
        for j, i in enumerate(idx):
            out[j % k].append(i)
    return out


def metrics(y: list[int], p: list[float]) -> dict:
    tp = sum(1 for a, b in zip(y, p) if a and b >= 0.5)
    tn = sum(1 for a, b in zip(y, p) if not a and b < 0.5)
    fp = sum(1 for a, b in zip(y, p) if not a and b >= 0.5)
    fn = sum(1 for a, b in zip(y, p) if a and b < 0.5)
    return {"accuracy": 100 * (tp + tn) / len(y), "precision": 100 * tp / max(tp + fp, 1), "recall": 100 * tp / max(tp + fn, 1),
            "tp": tp, "tn": tn, "fp": fp, "fn": fn}


def sigmoid(z):
    return 1 / (1 + np.exp(-z))


def train_lr(x: np.ndarray, y: np.ndarray, l2: float, epochs: int = 600, lr: float = 1.0) -> tuple[np.ndarray, float]:
    """Logistic regression by full-batch gradient descent with L2."""
    w, b = np.zeros(x.shape[1]), 0.0
    for _ in range(epochs):
        p = sigmoid(x @ w + b)
        g = p - y
        w -= lr * (x.T @ g / len(y) + l2 * w)
        b -= lr * g.mean()
    return w, b


# ---------- 1 and 2: scam messages ----------

def load_messages() -> tuple[list[str], list[int]]:
    texts, labels = [], []
    for line in (ROOT / "data" / "messages.tsv").read_text(encoding="utf-8").splitlines()[1:]:
        label, text = line.split("\t", 1)
        texts.append(text)
        labels.append(1 if label == "scam" else 0)
    return texts, labels


def own_matrix(texts: list[str], vocab: dict[str, int]) -> np.ndarray:
    x = np.zeros((len(texts), len(vocab)))
    for i, t in enumerate(texts):
        for k, v in features(t).items():
            if k in vocab:
                x[i, vocab[k]] = v
    return x


def own_model(texts, labels, train_idx):
    vocab: dict[str, int] = {}
    for i in train_idx:
        for k in features(texts[i]):
            vocab.setdefault(k, len(vocab))
    x = own_matrix([texts[i] for i in train_idx], vocab)
    w, b = train_lr(x, np.array([labels[i] for i in train_idx], float), l2=L2_OWN, lr=4.0)
    return vocab, w, b


def embed(texts: list[str]) -> np.ndarray:
    import onnxruntime as ort
    from huggingface_hub import hf_hub_download
    from tokenizers import Tokenizer

    tok = Tokenizer.from_file(hf_hub_download(OPEN_MODEL, "tokenizer.json"))
    tok.enable_truncation(256)
    tok.enable_padding()
    sess = ort.InferenceSession(hf_hub_download(OPEN_MODEL, OPEN_FILE))
    names = {i.name for i in sess.get_inputs()}
    out = []
    for start in range(0, len(texts), 32):
        enc = tok.encode_batch(texts[start:start + 32])
        ids = np.array([e.ids for e in enc], dtype=np.int64)
        mask = np.array([e.attention_mask for e in enc], dtype=np.int64)
        feeds = {"input_ids": ids, "attention_mask": mask}
        if "token_type_ids" in names:
            feeds["token_type_ids"] = np.zeros_like(ids)
        hidden = sess.run(None, feeds)[0]
        m = mask[..., None].astype(np.float32)
        pooled = (hidden * m).sum(1) / m.sum(1)  # mean pooling, as transformers.js does with pooling "mean"
        out.append(pooled / np.linalg.norm(pooled, axis=1, keepdims=True))
    return np.vstack(out)


def train_messages() -> None:
    texts, labels = load_messages()
    y = np.array(labels, float)
    emb = embed(texts)
    own_p, open_p = [0.0] * len(texts), [0.0] * len(texts)
    for test in folds(labels):
        train = [i for i in range(len(texts)) if i not in set(test)]
        vocab, w, b = own_model(texts, labels, train)
        p = sigmoid(own_matrix([texts[i] for i in test], vocab) @ w + b)
        ow, ob = train_lr(emb[train], y[train], l2=L2_OPEN, lr=4.0, epochs=4000)
        q = sigmoid(emb[test] @ ow + ob)
        for j, i in enumerate(test):
            own_p[i], open_p[i] = float(p[j]), float(q[j])
    both_p = [(a + b) / 2 for a, b in zip(own_p, open_p)]
    m_own, m_open, m_both = metrics(labels, own_p), metrics(labels, open_p), metrics(labels, both_p)
    print(f"Scam messages: {len(texts)} ({sum(labels)} scams), 5-fold tests")
    for name, m in (("own model", m_own), ("open-source", m_open), ("both", m_both)):
        print(f"  {name:12s} accuracy {m['accuracy']:.1f}%  precision {m['precision']:.1f}%  recall {m['recall']:.1f}%  "
              f"(missed scams {m['fn']}, false alarms {m['fp']})")

    vocab, w, b = own_model(texts, labels, list(range(len(texts))))
    weights = {k: round(float(w[i]), 4) for k, i in vocab.items() if abs(w[i]) >= 0.005}
    ev = {"messages": len(texts), "scams": sum(labels),
          "own_accuracy": round(m_own["accuracy"], 1), "own_recall": round(m_own["recall"], 1), "own_precision": round(m_own["precision"], 1),
          "open_accuracy": round(m_open["accuracy"], 1), "both_accuracy": round(m_both["accuracy"], 1), "both_recall": round(m_both["recall"], 1)}
    (ROOT / "src" / "taxiq_money" / "_message_model.py").write_text(
        '"""Written by scripts/train_models.py. Do not edit by hand."""\n\n'
        f"BIAS = {round(float(b), 4)}\n\nEVAL = {json.dumps(ev)}\n\nWEIGHTS = {json.dumps(weights, ensure_ascii=False, sort_keys=True)}\n",
        encoding="utf-8")
    ow, ob = train_lr(emb, y, l2=L2_OPEN, lr=4.0, epochs=4000)
    out = ROOT / "web" / "public" / "models"
    out.mkdir(parents=True, exist_ok=True)
    (out / "scam-minilm.json").write_text(json.dumps({
        "model": OPEN_MODEL, "dtype": "q8", "pooling": "mean", "normalize": True,
        "bias": round(float(ob), 5), "weights": [round(float(v), 5) for v in ow], "eval": ev}), encoding="utf-8")


# ---------- 3: bank descriptions ----------

MERCHANTS = {
    "food": ["SWIGGY", "ZOMATO", "DOMINOS PIZZA", "MCDONALDS", "KFC", "HALDIRAMS", "BIKANERVALA", "CAFE COFFEE DAY", "STARBUCKS",
             "BURGER KING", "PIZZA HUT", "BARBEQUE NATION", "CHAAYOS", "SAGAR RATNA", "HOTEL SHIVAM RESTAURANT", "SHARMA DHABA",
             "ANNAPURNA FAMILY RESTAURANT", "TASTY BITES CAFE", "MOMO POINT", "SRI KRISHNA SWEETS", "BAKERS CORNER", "EATSURE",
             "WOW MOMO", "SUBWAY", "PARADISE BIRYANI", "UDUPI CAFE", "CHAI POINT"],
    "groceries": ["BIGBASKET", "BLINKIT", "ZEPTO", "DMART", "RELIANCE FRESH", "RELIANCE SMART", "MORE SUPERMARKET", "SPENCERS",
                  "INSTAMART", "JIOMART", "NATURES BASKET", "GUPTA KIRANA STORE", "SHREE GANESH GENERAL STORE", "MOTHER DAIRY",
                  "AMUL MILK PARLOUR", "FRESH VEGETABLES", "SAI PROVISION STORE", "BALAJI SUPERMARKET", "STAR BAZAAR", "COUNTRY DELIGHT",
                  "MILKBASKET", "VISHAL MEGA MART", "KIRANA", "FRUITS AND VEGETABLES"],
    "shopping": ["AMAZON", "FLIPKART", "MYNTRA", "AJIO", "MEESHO", "NYKAA", "TATACLIQ", "CROMA", "RELIANCE DIGITAL", "DECATHLON",
                 "LIFESTYLE", "PANTALOONS", "WESTSIDE", "IKEA", "LENSKART", "BATA SHOE STORE", "RAYMOND SHOP", "VIJAY SALES",
                 "FASHION POINT GARMENTS", "SHOPPERS STOP", "MAX FASHION", "ZUDIO", "TRENDS", "FIRSTCRY", "PEPPERFRY", "TANISHQ"],
    "travel": ["UBER", "OLA", "RAPIDO", "IRCTC", "MAKEMYTRIP", "GOIBIBO", "INDIGO", "AIR INDIA", "REDBUS", "DMRC METRO",
               "BMTC BUS PASS", "YATRA", "CLEARTRIP", "AKASA AIR", "NAMMA YATRI", "BLUSMART", "FASTAG RECHARGE", "PARKING CHARGES",
               "MUMBAI METRO", "IXIGO", "ABHIBUS", "OYO ROOMS", "TOLL PLAZA"],
    "fuel": ["INDIAN OIL", "IOCL", "HPCL", "BHARAT PETROLEUM", "BPCL", "SHELL", "NAYARA ENERGY", "JIO BP", "SRI SAI PETROLEUM",
             "HP PETROL PUMP", "FILLING STATION", "FUEL STATION", "SERVICE STATION PETROL", "KRISHNA FUELS", "CNG STATION"],
    "bills": ["AIRTEL", "JIO PREPAID", "VODAFONE IDEA", "BSNL", "ACT FIBERNET", "TATA PLAY", "BESCOM", "MSEDCL", "TATA POWER",
              "BSES RAJDHANI", "UPPCL", "ADANI ELECTRICITY", "TORRENT POWER", "MAHANAGAR GAS", "INDANE GAS", "BHARAT GAS",
              "WATER BOARD", "PROPERTY TAX MUNICIPAL CORPORATION", "ELECTRICITY BILL", "BROADBAND BILL", "MOBILE RECHARGE",
              "DTH RECHARGE", "SOCIETY MAINTENANCE", "HATHWAY BROADBAND", "PIPED GAS BILL", "POSTPAID BILL"],
    "rent": ["HOUSE RENT", "RENT DECEMBER", "NOBROKER RENT", "MONTHLY RENT", "PG RENT", "FLAT RENT", "RENT PAYMENT", "CRED RENTPAY",
             "RENT FOR FLAT", "HOSTEL RENT", "ROOM RENT", "LANDLORD RENT"],
    "emi": ["BAJAJ FINANCE", "HDFC BANK LOAN EMI", "ICICI HOME LOAN", "SBI CAR LOAN", "TATA CAPITAL", "HOME CREDIT", "LOAN EMI",
            "AXIS PERSONAL LOAN", "KOTAK LOAN", "MUTHOOT FINANCE", "LIC HOUSING FINANCE", "IDFC FIRST LOAN", "TVS CREDIT",
            "HERO FINCORP", "MAHINDRA FINANCE", "EMI DEBIT", "PERSONAL LOAN EMI", "GOLD LOAN INTEREST", "CONSUMER DURABLE EMI"],
    "card": ["CREDIT CARD PAYMENT", "CC BILL PAYMENT", "CRED CLUB", "HDFC CARD PAYMENT", "SBI CARD PAYMENT", "ICICI CREDIT CARD",
             "AMEX CARD PAYMENT", "BILLDESK CREDIT CARD", "AXIS CARD BILL", "CARD OUTSTANDING PAYMENT"],
    "invest": ["ZERODHA", "GROWW", "UPSTOX", "COIN BY ZERODHA", "KUVERA", "PAYTM MONEY", "SIP", "MUTUAL FUND", "BSE STAR MF",
               "NSE CLEARING", "NPS TRUST", "PPF DEPOSIT", "RECURRING DEPOSIT", "ICCL", "ANGEL ONE", "SBI MUTUAL FUND",
               "HDFC MUTUAL FUND", "SUKANYA SAMRIDDHI", "FIXED DEPOSIT", "INDMONEY", "DIGITAL GOLD"],
    "insurance": ["LIC OF INDIA", "LIC PREMIUM", "HDFC LIFE", "ICICI PRUDENTIAL LIFE", "SBI LIFE", "STAR HEALTH", "NIVA BUPA",
                  "CARE HEALTH INSURANCE", "TATA AIG", "POLICYBAZAAR", "ACKO", "DIGIT INSURANCE", "INSURANCE PREMIUM", "MAX LIFE",
                  "BAJAJ ALLIANZ", "TERM PLAN PREMIUM", "HEALTH POLICY RENEWAL"],
    "health": ["APOLLO PHARMACY", "APOLLO HOSPITALS", "MEDPLUS", "PHARMEASY", "TATA 1MG", "NETMEDS", "FORTIS HOSPITAL",
               "MAX HEALTHCARE", "DR LAL PATHLABS", "THYROCARE", "SHARMA MEDICAL STORE", "CITY HOSPITAL", "LIFE CARE CLINIC",
               "DENTAL CLINIC", "EYE HOSPITAL", "NEW MEDICOS", "PRACTO", "WELLNESS FOREVER", "DIAGNOSTIC CENTRE", "CHEMIST",
               "NURSING HOME", "PHYSIOTHERAPY CENTRE", "AYURVEDIC MEDICINES"],
    "education": ["DPS SCHOOL FEES", "SCHOOL FEES", "COLLEGE FEES", "KENDRIYA VIDYALAYA", "BYJUS", "UNACADEMY", "PHYSICS WALLAH",
                  "COURSERA", "UDEMY", "TUITION FEES", "COACHING CLASSES", "UNIVERSITY FEES", "BOOK DEPOT", "VEDANTU", "EXAM FEES",
                  "PUBLIC SCHOOL", "ACADEMY FEES", "STATIONERY"],
    "subscriptions": ["NETFLIX", "SPOTIFY", "YOUTUBE PREMIUM", "PRIME VIDEO", "DISNEY HOTSTAR", "JIOCINEMA", "SONYLIV", "ZEE5",
                      "APPLE COM BILL", "GOOGLE PLAY", "GOOGLE ONE", "MICROSOFT 365", "CULTFIT", "GYM MEMBERSHIP", "AUDIBLE",
                      "LINKEDIN PREMIUM", "CHATGPT SUBSCRIPTION", "TIMES PRIME", "OTT SUBSCRIPTION", "MEMBERSHIP RENEWAL"],
    "cash": ["ATM WDL", "ATM CASH WITHDRAWAL", "CASH WITHDRAWAL", "NFS ATM WDL", "ATW CASH", "CASH WDL BRANCH", "ATM WITHDRAWAL SELF",
             "CARDLESS CASH"],
    "people": ["RAMESH KUMAR", "SUNITA DEVI", "AMIT SHARMA", "PRIYA SINGH", "MOHAN LAL", "ANJALI VERMA", "RAJESH GUPTA", "POOJA YADAV",
               "SURESH BABU", "KAVITA NAIR", "ARJUN REDDY", "MEENA KUMARI", "VIKAS JAIN", "NEHA AGARWAL", "RAHUL MISHRA",
               "DEEPAK PATEL", "SANJAY CHAUHAN", "LAKSHMI IYER", "IMRAN KHAN", "FATIMA SHAIKH", "GURPREET SINGH", "JOHN DSOUZA",
               "MANOJ TIWARI", "REKHA SHARMA", "ABHISHEK KUMAR", "SNEHA PATIL", "RAVI SHANKAR", "KIRAN BALA"],
}
BANKS = ["SBIN", "HDFC", "ICIC", "UTIB", "KKBK", "YESB", "BARB", "PUNB"]
PSP = ["ybl", "oksbi", "okaxis", "okicici", "paytm", "ibl", "axl", "okhdfcbank"]
# Landlords: rent often goes to a person, with RENT in the remark.
OWNERS = MERCHANTS["people"] + ["SURESH YADAV", "KAMLA DEVI", "VIJAY MEHTA", "NEETA JAIN", "ARUN NAIR", "GEETA RAO", "HARISH CHAND", "MEENA IYER",
          "DINESH PATEL", "USHA MISHRA"]


def describe(rng: random.Random, cat: str, name: str) -> str:
    ref = str(rng.randrange(10 ** 11, 10 ** 12))
    handle = name.lower().replace(" ", "")[:12]
    upi = rng.choice([f"UPI/DR/{ref}/{name}/{rng.choice(BANKS)}/{handle}@{rng.choice(PSP)}/Payment",
                      f"UPI-{name}-{handle}@{rng.choice(PSP)}-{rng.choice(BANKS)}0001234-{ref}-UPI",
                      f"UPI/{ref}/{name}/{rng.choice(['Paid', 'Pay', 'UPI', 'Sent'])}"])
    card = rng.choice([f"POS {rng.randrange(4000, 4999)}XXXXXXXX{rng.randrange(1000, 9999)} {name}",
                       f"{name} {rng.choice(['MUMBAI', 'BANGALORE', 'DELHI', 'LUCKNOW', 'PUNE', 'HYDERABAD'])} IN",
                       f"ECOM PUR {name} {ref[:6]}"])
    if cat == "emi":
        return rng.choice([f"NACH DR {name} {ref[:8]}", f"ACH D- {name}-{ref[:10]}", f"EMI {ref[:8]} {name}", upi])
    if cat in ("insurance", "invest"):
        return rng.choice([f"NACH DR {name} {ref[:8]}", f"BIL/ONL/{ref[:9]}/{name}", upi, card])
    if cat == "bills":
        return rng.choice([f"BIL/BPAY/{ref[:9]}/{name}", upi, card])
    if cat == "card":
        return rng.choice([f"BIL/ONL/{ref[:9]}/{name}", f"IB BILLPAY DR-{name}", upi])
    if cat == "cash":
        return rng.choice([f"{name} {ref[:6]} {rng.choice(['MUMBAI', 'LUCKNOW', 'PUNE'])}", f"ATW-{rng.randrange(4000, 4999)}XX-{name}"])
    if cat == "rent" and rng.random() < 0.5:
        owner = rng.choice(OWNERS)
        tag = rng.choice(["RENT", "Rent", "HOUSE RENT", "RENT " + rng.choice(["OCT", "NOV", "DEC", "JAN"])])
        return rng.choice([f"IMPS/P2A/{ref}/{owner}/{tag}", f"UPI/DR/{ref}/{owner}/{rng.choice(BANKS)}/{owner.lower().replace(' ', '')[:12]}@{rng.choice(PSP)}/{tag}",
                           f"NEFT DR-{rng.choice(BANKS)}0004321-{owner}-{tag}-{ref[:10]}"])
    if cat in ("people", "rent"):
        return rng.choice([upi, f"IMPS/P2A/{ref}/{name}", f"NEFT DR-{rng.choice(BANKS)}0004321-{name}-{ref[:10]}"])
    return rng.choice([upi, upi, card])


def nb_fit(rows: list[tuple[str, str]], cats: list[str]) -> tuple[dict, list[int]]:
    counts: dict[str, dict[int, int]] = defaultdict(lambda: defaultdict(int))
    totals = [0] * len(cats)
    for desc, cat in rows:
        c = cats.index(cat)
        for f in desc_features(desc):
            counts[f][c] += 1
            totals[c] += 1
    return counts, totals


def nb_predict(desc: str, counts, totals, cats) -> str:
    vocab = len(counts)
    score = [0.0] * len(cats)
    for f in desc_features(desc):
        if f not in counts:
            continue
        for c in range(len(cats)):
            score[c] += math.log((counts[f].get(c, 0) + 0.5) / (totals[c] + 0.5 * vocab))
    return cats[max(range(len(cats)), key=score.__getitem__)]


def train_spending() -> None:
    rng = random.Random(SEED)
    cats = list(MERCHANTS)
    per = 12  # descriptions per merchant
    seen_rows, unseen_rows, test_seen = [], [], []
    for cat, names in MERCHANTS.items():
        shuffled = names[:]
        rng.shuffle(shuffled)
        hold = set(shuffled[: max(2, len(names) // 5)])  # a fifth of the merchants never reach training
        for name in names:
            rows = [(describe(rng, cat, name), cat) for _ in range(per)]
            if name in hold:
                unseen_rows += rows
            else:
                seen_rows += rows[: per - 3]
                test_seen += rows[per - 3:]
    counts, totals = nb_fit(seen_rows, cats)
    acc = lambda rows: 100 * sum(nb_predict(d, counts, totals, cats) == c for d, c in rows) / len(rows)
    seen_acc, unseen_acc = acc(test_seen), acc(unseen_rows)
    print(f"Bank descriptions: {sum(len(v) for v in MERCHANTS.values())} merchants in {len(cats)} categories")
    print(f"  new descriptions, known shops    {seen_acc:.1f}%  ({len(test_seen)} tests)")
    print(f"  shops the model never saw        {unseen_acc:.1f}%  ({len(unseen_rows)} tests)")

    final = [(describe(rng, cat, name), cat) for cat, names in MERCHANTS.items() for name in names for _ in range(per)]
    counts, totals = nb_fit(final, cats)
    kept = {f: {str(c): k for c, k in sorted(v.items())} for f, v in sorted(counts.items()) if sum(v.values()) >= 2}
    ev = {"seen_accuracy": round(seen_acc, 1), "unseen_accuracy": round(unseen_acc, 1), "merchants": sum(len(v) for v in MERCHANTS.values()),
          "descriptions": len(final)}
    (ROOT / "src" / "taxiq_money" / "_spend_model.py").write_text(
        '"""Written by scripts/train_models.py. Do not edit by hand.\n\n'
        'Naive Bayes counts: for each feature, how often it appeared in each category."""\n\n'
        f"CATEGORIES = {json.dumps(cats)}\n\nTOTALS = {json.dumps(totals)}\n\nEVAL = {json.dumps(ev)}\n\n"
        f"COUNTS = {json.dumps(kept, separators=(',', ':'))}\n", encoding="utf-8")


# ---------- next month's spending: gradient-boosted trees ----------

HOUSEHOLDS = 2000
TEST_SHARE = 0.25  # households held back from training, for the test
CALIBRATION_SHARE = 0.15  # households held back to set the width of the range
DRAWS = 12  # (month to forecast, months of statement) pairs per household
HISTORY = [1, 2, 2, 3, 3, 3, 4, 6, 6, 12]  # months of statement people paste: short ones most often
TREES = 200
LEAVES = 31


def next_month_rows(homes: list, rng: random.Random) -> list[tuple]:
    """A row per household, month, statement length and category: features, actual amount, weighted average."""
    from households import MONTHS, month_list
    from taxiq_money.next_month import CATS, features, weighted
    from taxiq_money.next_month import surges as nm_surges

    months = month_list()
    parts = CATS[:-1]
    rows = []
    for hid, home in enumerate(homes):
        for draw in range(DRAWS):
            h = rng.choice(HISTORY)
            t = rng.randrange(h, MONTHS)
            past_rows, past = home[t - h:t], months[t - h:t]
            totals = [sum(r[c] for c in parts) for r in past_rows]
            surge = nm_surges({c: [r[c] for r in past_rows] for c in parts})
            for c in CATS:
                hist = totals if c == "total" else [r[c] for r in past_rows]
                actual = sum(home[t][k] for k in parts) if c == "total" else home[t][c]
                base = weighted(hist)
                x = features(c, hist, past, months[t], surge) if base > 0 else None
                rows.append((hid, draw, h, c, x, actual, base, hist))
    return rows


def fit_trees(q: float, xs, ys):
    """Gradient-boosted trees for one quantile of next month as a share of the weighted average."""
    from sklearn.ensemble import HistGradientBoostingRegressor

    m = HistGradientBoostingRegressor(loss="quantile", quantile=q, max_iter=TREES, learning_rate=0.08, max_leaf_nodes=LEAVES,
                                      min_samples_leaf=40, l2_regularization=1.0, early_stopping=False, random_state=SEED)
    return m.fit(xs, ys)


def export_trees(model) -> tuple[float, list]:
    """The fitted trees as plain lists, so the app can run them without scikit-learn."""
    trees = []
    for (pred,) in model._predictors:
        n = pred.nodes
        leaf = n["is_leaf"].astype(bool)
        trees.append([
            [-1 if lf else int(f) for f, lf in zip(n["feature_idx"], leaf)],
            [0 if lf else float(v) for v, lf in zip(n["num_threshold"], leaf)],  # full precision: many features are exactly 1
            [int(v) for v in n["left"]],
            [int(v) for v in n["right"]],
            [float(f"{v:.7g}") if lf else 0 for v, lf in zip(n["value"], leaf)],
        ])
    return float(np.ravel(model._baseline_prediction)[0]), trees


def train_next_month() -> None:
    from households import household, month_list

    from taxiq_money import next_month as nm

    rng = random.Random(SEED)
    homes = [household(rng) for _ in range(HOUSEHOLDS)]
    held = rng.sample(range(HOUSEHOLDS), int(HOUSEHOLDS * (TEST_SHARE + CALIBRATION_SHARE)))
    test_ids = set(held[:int(HOUSEHOLDS * TEST_SHARE)])
    calib_ids = set(held[int(HOUSEHOLDS * TEST_SHARE):])
    rows = next_month_rows(homes, rng)
    fit_rows = [r for r in rows if r[0] not in test_ids | calib_ids and r[4] is not None]
    x = np.array([r[4] for r in fit_rows])
    y = np.array([min(r[5] / r[6], 8.0) for r in fit_rows])

    models = [fit_trees(q, x, y) for q in nm.QUANTILES]

    # Conformal calibration: on households the trees never saw, find the factor that stretches or
    # shrinks the range of the total around its middle so that 8 in 10 months fall inside it.
    cal = [r for r in rows if r[0] in calib_ids and r[3] == "total" and r[4] is not None]
    cq = np.sort(np.maximum(np.stack([m.predict(np.array([r[4] for r in cal])) for m in models], axis=1), 0), axis=1)
    scores = sorted(max((mid - r[5] / r[6]) / max(mid - lo, 1e-6), (r[5] / r[6] - mid) / max(hi - mid, 1e-6))
                    for r, (lo, mid, hi) in zip(cal, cq))
    widen = scores[min(len(scores) - 1, math.ceil((len(scores) + 1) * 0.8) - 1)]

    # The test: households the model never saw, against TaxIQ's plain method (the weighted average).
    test = [r for r in rows if r[0] in test_ids]
    by_case: dict[tuple, list] = defaultdict(list)
    for r in test:
        by_case[(r[0], r[1])].append(r)
    xs = [r[4] for r in test if r[4] is not None]
    preds = np.stack([m.predict(np.array(xs)) for m in models], axis=1)
    it = iter(np.sort(np.maximum(preds, 0), axis=1))
    ratio = {id(r): next(it) for r in test if r[4] is not None}

    err = {k: [0.0, 0.0] for k in ("model", "average", "model_short", "average_short", "model_festival", "average_festival")}
    at_festival = len(nm.CATS) + 1  # where the festival share of the month sits in the features
    inside = {"model": 0, "average": 0}
    for case in by_case.values():
        h = case[0][2]
        total = next(r for r in case if r[3] == "total")
        parts = [r for r in case if r[3] != "total"]
        actual = total[5]
        guess = {"model": sum(r[6] * ratio[id(r)][1] for r in parts if r[4] is not None), "average": sum(r[6] for r in parts)}
        festive = total[4] is not None and total[4][at_festival] >= 0.5
        for k, v in guess.items():
            for key in [k] + ([k + "_short"] if h <= 3 else []) + ([k + "_festival"] if festive else []):
                err[key][0] += abs(v - actual)
                err[key][1] += actual
        if total[4] is not None:
            lo, mid, hi = ratio[id(total)]
            inside["model"] += max(0.0, mid - widen * (mid - lo)) * total[6] <= actual <= (mid + widen * (hi - mid)) * total[6]
        sd = math.sqrt(sum((np.std(r[7], ddof=1) if len(r[7]) > 1 else 0.25 * r[6]) ** 2 for r in parts))
        least = 0.2 if h < 1.5 else 0.12 if h < 2.5 else 0.0
        half = max(1.28 * sd, least * guess["average"])
        inside["average"] += guess["average"] - half <= actual <= guess["average"] + half
    pct = lambda k: 100 * err[k][0] / err[k][1]  # noqa: E731

    # How big the festival rise is in the generated households, to compare with NPCI data.
    months = month_list()
    sep, octo = months.index((2025, 9)), months.index((2025, 10))
    spend = lambda i: sum(sum(v for c, v in home[i].items() if c not in ("card", "education", "insurance")) for home in homes)  # noqa: E731
    rise = 100 * (spend(octo) / spend(sep) - 1)

    ev = {"households": HOUSEHOLDS, "test_households": len(test_ids), "tests": len(by_case), "trees": TREES,
          "model_error": round(pct("model"), 1), "average_error": round(pct("average"), 1),
          "short_model_error": round(pct("model_short"), 1), "short_average_error": round(pct("average_short"), 1),
          "range_inside": round(100 * inside["model"] / len(by_case), 1), "average_range_inside": round(100 * inside["average"] / len(by_case), 1),
          "festival_model_error": round(pct("model_festival"), 1), "festival_average_error": round(pct("average_festival"), 1),
          "festival_rise": round(rise, 1), "widen": round(widen, 4)}
    print(f"Next month's spending: {HOUSEHOLDS} generated households, {len(test_ids)} held back, {len(by_case)} forecasts tested")
    print(f"  error on the total, model           {ev['model_error']:.1f}%   (weighted average {ev['average_error']:.1f}%)")
    print(f"  error with 3 months or less, model  {ev['short_model_error']:.1f}%   (weighted average {ev['short_average_error']:.1f}%)")
    print(f"  error in festival months, model     {ev['festival_model_error']:.1f}%   (weighted average {ev['festival_average_error']:.1f}%)")
    print(f"  months inside the 8 in 10 range     {ev['range_inside']:.1f}%   (old range {ev['average_range_inside']:.1f}%)")
    print(f"  festival rise, Sep to Oct 2025      {rise:.1f}%   (NPCI UPI Oct 2025: 9.6%)")
    print(f"  range scaled by                     {widen:.3f} (conformal calibration)")

    # The app runs the tested trees without scikit-learn. Check that it gets the same numbers.
    exported = [export_trees(m) for m in models]
    sample = np.array(xs[:500])
    for (base, trees), m in zip(exported, models):
        mine = [base + sum(nm._tree(t, list(row)) for t in trees) for row in sample]
        assert max(abs(a - b) for a, b in zip(mine, m.predict(sample))) < 1e-4, "exported trees differ"
    # The trees go in a JSON file: it loads far faster than the same numbers as Python code.
    (ROOT / "src" / "taxiq_money" / "_next_model.json").write_text(
        json.dumps([t for _, t in exported], separators=(",", ":")), encoding="utf-8")
    (ROOT / "src" / "taxiq_money" / "_next_model.py").write_text(
        '"""Written by scripts/train_models.py. Do not edit by hand.\n\n'
        "Gradient-boosted trees for next month's spending, one set per quantile (0.1, 0.5, 0.9).\n"
        "The trees are in _next_model.json. Each tree: feature, threshold, left, right, value per node;\n"
        'feature -1 is a leaf."""\n\n'
        "import json\nfrom pathlib import Path\n\n"
        f"EVAL = {json.dumps(ev)}\n\nNAMES = {json.dumps(nm.NAMES)}\n\n"
        f"BASELINE = {json.dumps([b for b, _ in exported])}\n\nWIDEN = {float(widen)!r}\n\n"
        "_TREES: list | None = None\n\n\n"
        "def trees() -> list:\n"
        "    global _TREES\n"
        "    if _TREES is None:\n"
        '        _TREES = json.loads(Path(__file__).with_name("_next_model.json").read_text(encoding="utf-8"))\n'
        "    return _TREES\n", encoding="utf-8")


def copy_open_model() -> None:
    """Serve the open-source model from the site itself, so it loads fast. Not in git: too big."""
    import shutil

    from huggingface_hub import hf_hub_download

    out = ROOT / "web" / "public" / "models" / OPEN_MODEL
    for name in ("config.json", "tokenizer.json", "tokenizer_config.json", "special_tokens_map.json", OPEN_FILE):
        dest = out / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(hf_hub_download(OPEN_MODEL, name), dest)
    print(f"Copied {OPEN_MODEL} to {out.relative_to(ROOT)}")


if __name__ == "__main__":
    train_spending()
    train_next_month()
    train_messages()
    copy_open_model()
