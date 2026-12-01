"""Copies of the real inputs with one known fault each, to prove every check fires on what it is meant to catch."""
import copy


def _flip_digit(s, pos):
    return s[:pos] + str((int(s[pos]) + 1) % 10) + s[pos + 1:]


def faults(inp):
    """Return (inputs_with_faults, expected) where expected maps 'kind:name' to the number of rows that must be flagged."""
    x = copy.deepcopy(inp)
    H = x["holdings"]
    acc = x["funds"][0]["accession"]
    rows = [h for h in H if h["accession"] == acc and h["lei"] not in (None, "N/A") and h["isin"] and h["cur_cd"] not in ("USD", "EUR")]
    a, b, c, d, e = rows[0], rows[1], rows[2], rows[3], rows[4]
    a["lei"] = _flip_digit(a["lei"], 19)                                   # wrong LEI check digit
    b["isin"] = _flip_digit(b["isin"], 11)                                 # wrong ISIN check digit
    c["pct_val"] = f"{float(c['pct_val']) * 1.1:.12f}"                     # percentage that does not match value / net assets
    d["val_usd"] = "12,5O0.00"                                             # value that is not a number
    dup = dict(e); dup["holding_no"] = max(h["holding_no"] for h in H if h["accession"] == acc) + 1
    H.append(dup)                                                          # the same holding twice
    # one fund rate 2 % off for every holding of one currency in one filing
    cur = rows[5]["cur_cd"]
    for h in H:
        if h["accession"] == acc and h["cur_cd"] == cur:
            h["exchange_rt"] = f"{float(h['exchange_rt']) * 1.02:.8f}"
    expected = {"issue:lei_checksum": 1, "issue:isin_check_digit": 1, "issue:pct_of_net_assets_mismatch": 1,
                "reject:holdings:not_numeric": 1, "reject:holdings:duplicate_holding": 1, "fx:" + cur: 1}
    return x, expected
