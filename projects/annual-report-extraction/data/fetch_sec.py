"""Download the 10-K documents and the filer's XBRL facts for data/filings.json from SEC EDGAR.

SEC asks automated clients to identify themselves: set SEC_USER_AGENT, e.g. "Your Name your@email".
Writes data/raw/<document> (not committed) and data/reference/<cik>_<accession>.json (facts of that accession only).
"""
import json, os, sys, time, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__))


def get(url, ua):
    req = urllib.request.Request(url, headers={"User-Agent": ua, "Accept-Encoding": "identity"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def facts_of_accession(cf, accession):
    out = {}
    for tax, concepts in cf["facts"].items():
        for c, v in concepts.items():
            for u, arr in v["units"].items():
                keep = [f for f in arr if f.get("accn") == accession]
                if keep:
                    out.setdefault(f"{tax}:{c}", {"label": v.get("label"), "units": {}})["units"][u] = keep
    return out


def main():
    ua = os.environ.get("SEC_USER_AGENT")
    if not ua:
        sys.exit("set SEC_USER_AGENT to 'Name email' first (SEC fair-access policy)")
    os.makedirs(f"{HERE}/raw", exist_ok=True); os.makedirs(f"{HERE}/reference", exist_ok=True)
    for f in json.load(open(f"{HERE}/filings.json")):
        acc = f["accession"].replace("-", "")
        html = get(f"https://www.sec.gov/Archives/edgar/data/{f['cik']}/{acc}/{f['document']}", ua)
        open(f"{HERE}/raw/{f['document']}", "wb").write(html)
        cf = json.loads(get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{f['cik']:010d}.json", ua))
        json.dump(facts_of_accession(cf, f["accession"]), open(f"{HERE}/reference/{f['cik']}_{f['accession']}.json", "w"), indent=1)
        time.sleep(0.5)      # stay well under SEC's 10 requests per second
        print("ok", f["company"])


if __name__ == "__main__":
    main()
