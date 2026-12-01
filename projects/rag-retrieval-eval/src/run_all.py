import csv, datetime, hashlib, json, os, platform, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
from src.corpus import build
from src.evaluate import evaluate, error_analysis, METHODS
from src.svgplot import bar_plot
OUT = os.path.join(ROOT, "results")

def main():
    os.makedirs(OUT, exist_ok=True)
    docs, qs = build(seed=0)
    rows, summ, ea = [], {}, {}
    for size in (1, 3):
        for m in METHODS:
            r, fails = evaluate(docs, qs, size, m)
            rows.append(dict(chunk_sentences=size, method=m, mrr=r["mrr"], recall1=r["recall@1"], recall3=r["recall@3"], recall5=r["recall@5"],
                             recall3_direct=r["recall3_by_type"]["direct"], recall3_paraphrase=r["recall3_by_type"]["paraphrase"], recall3_heldout=r["recall3_by_type"]["heldout"]))
            summ[f"{m}_chunk{size}"] = r
            counts, ex = error_analysis(docs, fails); ea[f"{m}_chunk{size}"] = dict(failures=len(fails), by_category=counts, examples=ex)
    with open(f"{OUT}/retrieval_metrics.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    bar_plot(f"{OUT}/recall_by_method.svg", "Recall@3 by retriever and chunk size (synthetic corpus)",
             [f"{r['method']} / {r['chunk_sentences']} sent" for r in rows], [r["recall3"] for r in rows])
    summary = dict(documents=len(docs), questions=len(qs), question_types={"direct": sum(q["type"] == "direct" for q in qs), "paraphrase": sum(q["type"] == "paraphrase" for q in qs), "heldout": sum(q["type"] == "heldout" for q in qs)},
                   metrics=summ, error_analysis=ea, note="Retrieval only: no language model, no generation. Corpus and questions are synthetic, written from templates.")
    json.dump(summary, open(f"{OUT}/summary.json", "w"), indent=2)
    rep = ["# Results", "", f"{len(docs)} synthetic fund-policy documents, {len(qs)} questions ({summary['question_types']['direct']} direct, {summary['question_types']['paraphrase']} paraphrased, {summary['question_types']['heldout']} held-out paraphrases). Retrieval only.", "",
           "| chunk (sentences) | method | MRR | recall@1 | recall@3 | recall@5 | recall@3 direct | recall@3 paraphrase | recall@3 held-out |", "|---|---|---|---|---|---|---|---|---|"]
    rep += [f"| {r['chunk_sentences']} | {r['method']} | {r['mrr']:.3f} | {r['recall1']:.3f} | {r['recall3']:.3f} | {r['recall5']:.3f} | {r['recall3_direct']:.3f} | {r['recall3_paraphrase']:.3f} | {r['recall3_heldout']:.3f} |" for r in rows]
    rep += ["", "## Error analysis (recall@3 failures)", ""]
    for k, v in ea.items():
        rep.append(f"- {k}: {v['failures']} failures, by category {v['by_category']}")
    best = ea["bm25_expand_chunk1"]
    rep += ["", "Examples for bm25_expand with 1-sentence chunks:"] + [f"- [{e['category']}] {e['question']} | gold {e['gold']} | top result {e['top1']}" for e in best["examples"]]
    open(f"{OUT}/REPORT.md", "w").write("\n".join(rep) + "\n")
    man = {"generated_utc": datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat(), "python": platform.python_version(),
           "results": {fn: hashlib.sha256(open(f"{OUT}/{fn}", "rb").read()).hexdigest() for fn in sorted(os.listdir(OUT)) if fn != "manifest.json"}}
    json.dump(man, open(f"{OUT}/manifest.json", "w"), indent=2)
    print(open(f"{OUT}/REPORT.md").read())

if __name__ == "__main__":
    main()
