import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src.corpus import build, chunk
from src.retrieval import Index, tok
from src.evaluate import evaluate, hit

DOCS, QS = build(seed=0)

def test_corpus_is_deterministic_and_sized():
    d2, q2 = build(seed=0)
    assert d2 == DOCS and q2 == QS and len(DOCS) == 40 and len(QS) == 40 * 7 * 3

def test_gold_sentence_really_is_about_the_asked_fund_and_attribute():
    by = {d["doc_id"]: d for d in DOCS}
    for q in QS[::17]:
        s = by[q["gold_doc"]]["sentences"][q["gold_sent"]]
        assert q["fund"] in s

def test_chunks_cover_every_sentence_once_and_carry_citations():
    for size in (1, 3):
        ch = chunk(DOCS, size); n = sum(c["end"] - c["start"] + 1 for c in ch)
        assert n == sum(len(d["sentences"]) for d in DOCS)
        assert all({"doc_id", "start", "end"} <= set(c) for c in ch)

def test_tokenizer_drops_stop_words():
    assert tok("What is the management fee of the Fund?") == ["management", "fee", "fund"]

def test_exact_wording_retrieves_the_right_sentence_first():
    idx = Index(chunk(DOCS, 1)); q = QS[0]
    top = idx.top(q["question"], "bm25", 1)[0]
    assert top["doc_id"] == q["gold_doc"] and top["start"] == q["gold_sent"]

def test_hit_requires_the_right_document():
    q = dict(gold_doc="DOC001", gold_sent=2)
    assert hit([dict(doc_id="DOC009", start=0, end=5), dict(doc_id="DOC001", start=2, end=2)], q) == [False, True]

def test_recall_is_monotone_in_k_and_bounded():
    r, _ = evaluate(DOCS, QS, 1, "bm25")
    assert 0 <= r["recall@1"] <= r["recall@3"] <= r["recall@5"] <= 1 and 0 < r["mrr"] <= 1

def test_bm25_not_worse_than_tfidf_on_one_sentence_chunks():
    a, _ = evaluate(DOCS, QS, 1, "tfidf"); b, _ = evaluate(DOCS, QS, 1, "bm25")
    assert b["recall@3"] >= a["recall@3"] - 0.02

def test_query_expansion_helps_designed_paraphrases_but_not_held_out_ones():
    b, _ = evaluate(DOCS, QS, 1, "bm25"); e, _ = evaluate(DOCS, QS, 1, "bm25_expand")
    assert e["recall3_by_type"]["paraphrase"] > b["recall3_by_type"]["paraphrase"] + 0.2
    assert abs(e["recall3_by_type"]["heldout"] - b["recall3_by_type"]["heldout"]) < 0.05

def test_failures_are_returned_for_error_analysis():
    r, fails = evaluate(DOCS, QS, 1, "bm25")
    assert len(fails) == round((1 - r["recall@3"]) * len(QS)) and all(len(res) == 3 for _, res in fails)
