import os
from judge import fkey

EXPLAIN = {
    "retrieval_miss": "The keyword search (BM25) did not bring the right passage into the context.",
        "prompt_defect:empty_answer": "The agent returned a blank answer instead of answering or refusing.",
    "prompt_defect:facts": "The passage was retrieved but the small model did not use its facts.",
    "prompt_defect:citation": "The answer was right but the expected source file was not cited.",
    "hallucination": "The answer contains numbers or words that are not in the retrieved context.",
    "wrong_refusal:refused_answerable": "The agent refused a question the documents can answer.",
    "wrong_refusal:answered_out_of_scope": "The agent answered a question it should have refused.",
}

def write_report(run_dir, req, defn, iter_log, scorecard, results, evalstats):
    final = scorecard[-1] if scorecard[-1]["kept"] else [s for s in scorecard if s["kept"]][-1]
    L = [f"# ForgeAI report: {defn['name']}", "",
         f"**Brief:** {req['brief']}", "",
         f"**Final pass rate:** {final['passed']}/{final['total']} = {final['pass_rate']:.0%} "
         f"(baseline was {scorecard[0]['pass_rate']:.0%})", "",
         f"**Tools attached:** {[t['name'] for t in defn['tools']] or 'none'}  ",
         f"**Gaps flagged at requirements stage (documents cannot support):** "
         f"{req.get('known_gaps') or 'none'}", "", "## Scorecard per iteration", "",
         "| Iteration | Pass rate | Passed | Kept | By type | Failures |", "|---|---|---|---|---|---|"]
    for s in scorecard:
        L.append(f"| {s['iteration']} | {s['pass_rate']:.0%} | {s['passed']}/{s['total']} | "
                 f"{'yes' if s['kept'] else 'rolled back'} | {s['by_type']} | {s['failures']} |")
    L += ["", "## Changes made", ""]
    if not iter_log:
        L.append("No changes were made (baseline already met the target, or no fix was available).")
    for it in iter_log:
        L.append(f"**Iteration {it['iteration']}**: {it['score_before']:.0%} -> {it['score_after']:.0%}"
                 + (" (rolled back, it made things worse)" if it["rolled_back"] else ""))
        for c in it["changes"]:
            L.append(f"- `{c['category']}`: {c['change']}. Why: {c['why']}. Cases: {c['addresses']}")
        L.append("")
    L += ["## What still fails and why", ""]
    groups = {}
    for r in results:
        if not r["passed"]:
            groups.setdefault(fkey(r), []).append(r)
    if not groups:
        L.append("Every case passed. That does not prove the agent is perfect: see limitations below.")
    for key, items in groups.items():
        L.append(f"**{key}**: {len(items)} case(s). {EXPLAIN.get(key, '')}")
        for r in items[:2]:
            L.append(f"- Q: {r['question']}  \n  A: {r['answer'][:160]}  \n  Detail: {r['detail']}")
        L.append("")
    L += ["## Eval set quality", "",
          f"- Cases: {evalstats['total']} {evalstats['counts']}",
          f"- Generation attempts: {evalstats['attempted']}; rejected by the automatic filter: "
          f"{evalstats['rejected_total']} {evalstats['rejected']}", "",
          "## Limitations (read before trusting the score)", "",
          "- Tests, agent and judge are all small local models; the judge is a different model "
          "from the agent and is used only for borderline correctness.",
          "- Correctness is mostly string matching of key facts, so a right answer in different "
          "words can be marked wrong, and a lucky partial match can slip through.",
          f"- With {final['total']} cases, one case moves the score by about "
          f"{100 / final['total']:.1f} points. Small differences between iterations are noise.",
          "- Tests come from the same documents the agent reads, so this measures groundedness, "
          "not real-world coverage."]
    with open(os.path.join(run_dir, "report.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L))