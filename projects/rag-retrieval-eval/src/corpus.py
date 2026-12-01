"""Synthetic fund-policy documents and labelled questions (no real fund documents)."""
import numpy as np

STYLES = ["Equity Income", "Global Bond", "Sustainable Equity", "Multi Asset", "Emerging Markets", "Small Cap", "Euro Credit", "Infrastructure"]
PREFIX = ["Northwind", "Northgate", "Riverstone", "Riverside", "Alder", "Alderwood"]   # similar names on purpose
BENCH = ["MSCI World", "Bloomberg Euro Aggregate", "MSCI Europe", "FTSE All-World", "ICE BofA Euro Corporate", "MSCI Emerging Markets"]
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
ESG = ["thermal coal", "controversial weapons", "tobacco", "unconventional oil and gas"]

# attribute -> (sentence template, direct question, paraphrased question)
ATTR = {
 "fee": ("The management fee of {name} is {v} percent per year.", "What is the management fee of {name}?", "What annual charge does {name} levy?"),
 "benchmark": ("{name} measures its performance against the {v} index.", "Which index does {name} measure its performance against?", "What reference index is used to judge {name}?"),
 "rebalance": ("{name} rebalances its holdings every {v}.", "How often does {name} rebalance its holdings?", "At what interval does {name} adjust its portfolio weights?"),
 "issuer": ("No single issuer may exceed {v} percent of the net assets of {name}.", "What is the maximum share of net assets in one issuer for {name}?", "What cap applies to exposure to a single issuer in {name}?"),
 "exclusion": ("{name} excludes companies involved in {v}.", "Which activity does {name} exclude?", "What sort of company is barred from {name}?"),
 "dealing": ("Subscriptions and redemptions in {name} are processed on {v}.", "On which day are subscriptions and redemptions processed for {name}?", "When can investors buy or sell shares of {name}?"),
 "minimum": ("The minimum initial investment in {name} is {v} euro.", "What is the minimum initial investment in {name}?", "How much must an investor put into {name} at the start?"),
}

# held-out paraphrases, written after the synonym map was frozen and not used to design it
HELD = {"fee": "What do shareholders of {name} pay the manager each year?", "benchmark": "Against what yardstick is {name} compared?",
        "rebalance": "How frequently are the positions of {name} reset?", "issuer": "What is the largest permitted weight of one company in {name}?",
        "exclusion": "What kind of business will {name} not invest in?", "dealing": "Which weekday does {name} deal on?",
        "minimum": "What is the smallest first deposit accepted by {name}?"}

def build(seed=0, n_funds=40):
    rng = np.random.default_rng(seed)
    names, seen = [], set()
    while len(names) < n_funds:
        nm = f"{PREFIX[rng.integers(len(PREFIX))]} {STYLES[rng.integers(len(STYLES))]} Fund"
        if nm not in seen: seen.add(nm); names.append(nm)
    docs, questions = [], []
    for di, nm in enumerate(names):
        vals = {"fee": f"{rng.choice([0.35, 0.45, 0.60, 0.75, 0.90, 1.10]):.2f}", "benchmark": BENCH[rng.integers(len(BENCH))],
                "rebalance": ["month", "quarter", "six months", "year"][rng.integers(4)], "issuer": str(rng.choice([5, 8, 10, 15, 20])),
                "exclusion": ESG[rng.integers(len(ESG))], "dealing": DAYS[rng.integers(5)], "minimum": str(rng.choice([1000, 5000, 10000, 50000, 100000]))}
        keys = list(ATTR); rng.shuffle(keys)
        sents = [ATTR[k][0].format(name=nm, v=vals[k]) for k in keys]
        docs.append(dict(doc_id=f"DOC{di:03d}", fund=nm, sentences=sents, attrs=keys))
        for k in keys:
            for qtype, tmpl in (("direct", ATTR[k][1]), ("paraphrase", ATTR[k][2]), ("heldout", HELD[k])):
                questions.append(dict(question=tmpl.format(name=nm), type=qtype, attr=k, gold_doc=f"DOC{di:03d}", gold_sent=keys.index(k), fund=nm))
    return docs, questions

def chunk(docs, size):
    """size = sentences per chunk; every chunk keeps doc id and sentence range so it can be cited."""
    out = []
    for d in docs:
        for s in range(0, len(d["sentences"]), size):
            out.append(dict(doc_id=d["doc_id"], start=s, end=min(s + size, len(d["sentences"])) - 1, text=" ".join(d["sentences"][s:s + size])))
    return out
