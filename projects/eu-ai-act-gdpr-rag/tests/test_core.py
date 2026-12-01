import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from rag import corpus, evaluate, llm, retrieve  # noqa: E402

HTML = """<html><body><p>Whereas:</p><p class="ti-art">Article 1</p><p>Subject-matter</p>
<p>1. This Regulation lays down rules.</p><p class="ti-art">Article 2</p><p>Scope</p>
<p>It applies to processing.</p><p>This Regulation shall be binding in its entirety.</p>
<p class="ti-art">Article 9</p><p>Stray</p></body></html>"""


class CorpusTests(unittest.TestCase):
    def test_split_articles(self):
        arts = corpus.split_articles(corpus.html_to_lines(HTML), "GDPR")
        self.assertEqual([a["article"] for a in arts], [1, 2])
        self.assertEqual(arts[0]["title"], "Subject-matter")
        self.assertIn("lays down rules", arts[0]["text"])

    def test_chunks_keep_article(self):
        arts = [{"law": "GDPR", "article": 5, "title": "T", "text": " ".join(f"w{i}" for i in range(500))}]
        ch = corpus.chunk_articles(arts, max_words=220, overlap=40)
        self.assertGreater(len(ch), 1)
        self.assertTrue(all(c["article"] == 5 for c in ch))
        self.assertIn("w499", ch[-1]["text"])  # no words lost at the end


class RetrievalTests(unittest.TestCase):
    def test_bm25_prefers_matching_doc(self):
        b = retrieve.BM25(["breach notification within 72 hours", "fines for providers"])
        self.assertEqual(retrieve.rank(b.scores("notify breach hours"))[0], 0)

    def test_rrf_combines(self):
        self.assertEqual(retrieve.rrf([[0, 1, 2], [1, 0, 2]])[2], 2)

    def test_top_articles_dedup(self):
        ch = [{"law": "GDPR", "article": 1}, {"law": "GDPR", "article": 1}, {"law": "AI Act", "article": 5}]
        self.assertEqual(retrieve.top_articles([0, 1, 2], ch, 2), [("GDPR", 1), ("AI Act", 5)])


class AnswerTests(unittest.TestCase):
    def test_citations(self):
        t = "Within 72 hours.\nSources: GDPR Article 33, AI Act Art. 5"
        self.assertEqual(llm.parse_citations(t), {("GDPR", 33), ("AI Act", 5)})

    def test_refusal(self):
        self.assertTrue(llm.is_refusal("NOT IN SOURCES"))
        self.assertFalse(llm.is_refusal("Sources: GDPR Article 33"))

    def _row(self, answer, cited, refused, in_scope=True):
        q = {"law": "GDPR", "article": 33, "in_scope": in_scope, "expect": ["72 hours"]}
        return {"q": q, "answer": answer, "cited": cited, "refused": refused,
                "latency_s": 1.0, "prompt_tokens": 100, "output_tokens": 10}

    def test_metrics(self):
        rows = [self._row("within 72 hours", [("GDPR", 33)], False),
                self._row("NOT IN SOURCES", [], True, in_scope=False)]
        m = evaluate.answer_metrics(rows)
        self.assertEqual(m["correct_citation_rate"], 1.0)
        self.assertEqual(m["correct_refusal_rate"], 1.0)

    # deliberate-fault tests: the metrics must catch wrong answers
    def test_fault_wrong_article_is_not_counted(self):
        m = evaluate.answer_metrics([self._row("within 72 hours", [("GDPR", 34)], False)])
        self.assertEqual(m["correct_citation_rate"], 0.0)

    def test_fault_missing_fact_is_not_counted(self):
        m = evaluate.answer_metrics([self._row("without undue delay", [("GDPR", 33)], False)])
        self.assertEqual(m["expected_fact_rate"], 0.0)

    def test_fault_answering_out_of_scope_is_caught(self):
        m = evaluate.answer_metrics([self._row("the VAT rate is 19%", [], False, in_scope=False)])
        self.assertEqual(m["correct_refusal_rate"], 0.0)


if __name__ == "__main__":
    unittest.main()
