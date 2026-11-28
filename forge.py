import argparse, json, os
from ingest import load_documents, chunk_documents, Retriever
from intake import run_intake
from groundability import check_requirements
from generator import generate_agent, save_agent
from evalgen import build_eval_set
from critic import optimize
from report import write_report

def save(path, obj):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--brief", required=True)
    ap.add_argument("--docs", required=True)
    ap.add_argument("--run", required=True)
    ap.add_argument("--auto", action="store_true", help="no questions, for unattended runs")
    ap.add_argument("--max-iter", type=int, default=3)
    ap.add_argument("--reuse-evals", action="store_true", help="reuse eval_set.json if present")
    args = ap.parse_args()
    os.makedirs(args.run, exist_ok=True)
    p = lambda name: os.path.join(args.run, name)

    print("== Stage 1: intake ==")
    req = run_intake(args.brief, args.docs, auto=args.auto)

    print("== Stage 2: groundability check ==")
    retriever = Retriever(chunk_documents(load_documents(args.docs)))
    req = check_requirements(req, retriever)
    save(p("requirements.json"), req)
    for r in req["groundability"]["topics"]:
        print(f"  [{r['status']:13}] {r['coverage']:.2f}  {r['topic']}  -> {r['best_source']}")
    if req["known_gaps"]:
        print("WARNING: documents cannot support:", req["known_gaps"])

    print("== Stage 3: agent generation ==")
    defn = generate_agent(req, args.docs, os.path.basename(args.run.rstrip("/\\")))
    save_agent(defn, p("agent_def_v1.yaml"))
    print("  tools attached:", [t["name"] for t in defn["tools"]] or "none")
    for t in defn["rejected_tools"]:
        print("  tool REJECTED:", t["name"], "-", t["reason"])

    print("== Stage 4: eval set generation ==")
    if args.reuse_evals and os.path.exists(p("eval_set.json")):
        cases = json.load(open(p("eval_set.json"), encoding="utf-8"))
        evalstats = json.load(open(p("eval_gen_stats.json"), encoding="utf-8"))
    else:
        cases, evalstats = build_eval_set(args.docs, req)
        save(p("eval_set.json"), cases)
        save(p("eval_gen_stats.json"), evalstats)
    print("  cases:", evalstats["counts"], "| rejected by filter:", evalstats["rejected_total"])
    if len(cases) < 20:
        print("  WARNING: fewer than 20 cases. Add more documents or re-run.")

    print("== Stage 5: critic-optimizer loop ==")
    final, results, score, iter_log, scorecard = optimize(args.run, defn, cases, args.max_iter)
    save(p("iteration_log.json"), iter_log)
    save(p("scorecard.json"), scorecard)
    save(p("results_final.json"), results)

    print("== Stage 6: report ==")
    write_report(args.run, req, final, iter_log, scorecard, results, evalstats)
    print("Done. Final pass rate:", score["pass_rate"], "-> see", p("report.md"))

if __name__ == "__main__":
    main()