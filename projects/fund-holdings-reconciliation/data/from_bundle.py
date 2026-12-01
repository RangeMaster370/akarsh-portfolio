"""Unpack a bundle saved from a browser session (same content as fetch.py) into data/raw and data/sources.json."""
import hashlib, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
b = json.load(open(sys.argv[1]))
os.makedirs(f"{HERE}/raw/nport", exist_ok=True)
sources = []
for n in b["nport"]:
    data = n["xml"].encode("utf-8")
    open(f"{HERE}/raw/nport/{n['accession']}.xml", "wb").write(data)
    sources.append(dict(source_id=n["accession"], kind="sec_nport", url=n["url"], sha256=hashlib.sha256(data).hexdigest(),
                        series=n["series"], period=n["period"], filed=n["filed"]))
g = json.dumps(b["gleif"], ensure_ascii=False, indent=1).encode("utf-8")
open(f"{HERE}/raw/gleif_lei_records.json", "wb").write(g)
sources.append(dict(source_id="gleif", kind="gleif_lei_records", url="https://api.gleif.org/api/v1/lei-records?filter[lei]=<the LEIs in the filings>", sha256=hashlib.sha256(g).hexdigest()))
e = b["ecb"]["csv"].encode("utf-8")
open(f"{HERE}/raw/ecb_exr_daily.csv", "wb").write(e)
sources.append(dict(source_id="ecb", kind="ecb_exr", url=b["ecb"]["url"], sha256=hashlib.sha256(e).hexdigest()))
json.dump(dict(fetched=b["created_utc"], files=sources), open(f"{HERE}/sources.json", "w"), indent=1)
print(len(sources), "files")
