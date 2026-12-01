"""Download the same inputs again: N-PORT filings from SEC EDGAR, LEI records from GLEIF, reference rates from the ECB.

Set SEC_USER_AGENT ("Name email") first, as SEC asks automated clients to identify themselves.
"""
import csv, hashlib, io, json, os, re, sys, time, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__))
CIK = 872323                                  # Harris Associates Investment Trust (Oakmark funds)
SERIES = ["Oakmark International Fund", "Oakmark Global Fund", "Oakmark International Small Cap Fund", "Oakmark Global Select Fund"]
PERIODS = ["2026-03-31", "2026-06-30"]


def get(url, ua=None):
    req = urllib.request.Request(url, headers={"User-Agent": ua or "fund-holdings-reconciliation", "Accept-Encoding": "identity"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def main():
    ua = os.environ.get("SEC_USER_AGENT") or sys.exit("set SEC_USER_AGENT first")
    os.makedirs(f"{HERE}/raw/nport", exist_ok=True)
    sub = json.loads(get(f"https://data.sec.gov/submissions/CIK{CIK:010d}.json", ua))["filings"]["recent"]
    sources, leis, curs = [], set(), set()
    for i, form in enumerate(sub["form"]):
        if form != "NPORT-P" or sub["reportDate"][i] not in PERIODS:
            continue
        acc = sub["accessionNumber"][i]
        url = f"https://www.sec.gov/Archives/edgar/data/{CIK}/{acc.replace('-', '')}/primary_doc.xml"
        data = get(url, ua); time.sleep(0.3)
        name = re.search(rb"<seriesName>([^<]+)", data).group(1).decode()
        if name not in SERIES:
            continue
        open(f"{HERE}/raw/nport/{acc}.xml", "wb").write(data)
        sources.append(dict(source_id=acc, kind="sec_nport", url=url, sha256=hashlib.sha256(data).hexdigest(), series=name, period=sub["reportDate"][i], filed=sub["filingDate"][i]))
        leis |= set(re.findall(rb"<lei>([A-Z0-9]{20})</lei>", data)); curs |= set(re.findall(rb'curCd="([A-Z]{3})"', data))
    records = []
    leis = sorted(l.decode() for l in leis)
    for k in range(0, len(leis), 100):
        records += json.loads(get(f"https://api.gleif.org/api/v1/lei-records?filter[lei]={','.join(leis[k:k+100])}&page[size]=100"))["data"]
    g = json.dumps(records, ensure_ascii=False, indent=1).encode()
    open(f"{HERE}/raw/gleif_lei_records.json", "wb").write(g)
    sources.append(dict(source_id="gleif", kind="gleif_lei_records", url="https://api.gleif.org/api/v1/lei-records", sha256=hashlib.sha256(g).hexdigest()))
    cl = ["USD"] + sorted(c.decode() for c in curs if c != b"USD")
    url = f"https://data-api.ecb.europa.eu/service/data/EXR/D.{'+'.join(cl)}.EUR.SP00.A?startPeriod=2026-03-20&endPeriod=2026-07-10&format=csvdata"
    e = get(url); open(f"{HERE}/raw/ecb_exr_daily.csv", "wb").write(e)
    sources.append(dict(source_id="ecb", kind="ecb_exr", url=url, sha256=hashlib.sha256(e).hexdigest()))
    json.dump(dict(fetched=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), files=sources), open(f"{HERE}/sources.json", "w"), indent=1)


if __name__ == "__main__":
    main()
