"""Unpack a bundle saved from a browser session (same content as fetch_sec.py) into data/raw and data/reference."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
b = json.load(open(sys.argv[1]))
os.makedirs(f"{HERE}/raw", exist_ok=True); os.makedirs(f"{HERE}/reference", exist_ok=True)
for f in b["filings"]:
    open(f"{HERE}/raw/{f['document']}", "w", encoding="utf-8").write(f["html"])
    json.dump(f["facts"], open(f"{HERE}/reference/{f['cik']}_{f['accession']}.json", "w"), indent=1)
    print("ok", f["company"])
