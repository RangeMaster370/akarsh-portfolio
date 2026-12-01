"""Checks on the real filings; skipped when data/raw has not been downloaded (python3 data/fetch_sec.py)."""
import hashlib, json, os, sys
import pytest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(ROOT, "src"))
from fx10k.strip import tables

DATA = os.path.join(ROOT, "data")
FILINGS = json.load(open(f"{DATA}/filings.json"))
HAVE = all(os.path.exists(f"{DATA}/raw/{f['document']}") for f in FILINGS)
pytestmark = pytest.mark.skipif(not HAVE, reason="raw filings not downloaded")


def test_raw_files_match_the_manifest():
    man = json.load(open(f"{DATA}/manifest.json"))["sha256"]
    for f in FILINGS:
        assert hashlib.sha256(open(f"{DATA}/raw/{f['document']}", "rb").read()).hexdigest() == man[f["document"]]


@pytest.mark.parametrize("f", FILINGS, ids=lambda f: f["company"])
def test_no_xbrl_markup_reaches_the_extractor(f):
    text = " ".join(c for t in tables(open(f"{DATA}/raw/{f['document']}", "rb").read()) for r in t.rows for c in r).lower()
    assert "us-gaap:" not in text and "contextref" not in text


def test_extraction_rules_are_the_frozen_version():
    lines = open(f"{ROOT}/results/FROZEN_ROUND2_27_FIELDS.sha256").read().split("\n")
    frozen = {l.split()[1]: l.split()[0] for l in lines if len(l.split()) == 2 and l.split()[1].startswith("src/fx10k/") and l.split()[1].split("/")[-1] in ("strip.py", "parse.py", "extract.py")}
    for path, digest in frozen.items():
        assert hashlib.sha256(open(os.path.join(ROOT, path), "rb").read()).hexdigest() == digest, path


def test_reported_results_have_no_wrong_values_and_match_the_report():
    s = json.load(open(f"{ROOT}/results/summary.json"))
    assert s["wrong_values"] == 0
    assert s["development"]["precision_when_answered"] == 1.0 and s["held_out"]["precision_when_answered"] == 1.0
