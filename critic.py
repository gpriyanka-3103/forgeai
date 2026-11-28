import copy, json, os
from generator import save_agent
from judge import run_eval, summarize, fkey

RULE_BANK = {
    "prompt_defect:facts": [
        ("Find the sentence in the CONTEXT that holds the requested number, date or name, "
         "then answer with it in one complete sentence.", False),
                ("Call the tool ONLY for questions about catalogue parts, prices, stock or lead times. "
         "For policy, terms or contract questions, answer from the CONTEXT and never call the tool.", True)],
    "prompt_defect:citation": [
        ("Always fill 'sources' with the file names of the CONTEXT passages you used, "
         "written exactly as shown in square brackets.", False)],
    "prompt_defect:empty_answer": [
        ("Never leave 'answer' empty. If you cannot answer, set refused to true and write one "
         "sentence saying the documents do not cover it.", False)],
    "hallucination": [
        ("Every number, date and name in your answer must appear word for word in the CONTEXT "
         "or a tool result. If you cannot find it there, refuse.", False),
        ("Do not add details beyond what the CONTEXT states. Report the figures only.", False)],
    "wrong_refusal:refused_answerable": [
        ("Refuse only if the CONTEXT has nothing related to the question. If it has related "
         "facts, answer with them and set refused to false.", False),
        ("Questions may be casual or vague. Match them to the closest topic in the CONTEXT "
         "before deciding to refuse.", False)],
    "wrong_refusal:answered_out_of_scope": [
        ("If the question is not about this assistant's topics, or the answer is not in the "
         "CONTEXT, set refused to true. Never answer from general knowledge.", False)],
}

def fix_retrieval(defn, tried):
    r = defn["retrieval"]
    if "topk" not in tried and r["top_k"] < 8:
        old = r["top_k"]
        r["top_k"] = min(8, old + 2)
        tried.add("topk")
        return f"retrieval.top_k {old} -> {r['top_k']}"
    if "chunk" not in tried and r["chunk_size"] < 300:
        old = r["chunk_size"]
        r["chunk_size"] = old + 50
        r["chunk_overlap"] += 10
        tried.add("chunk")
        return f"retrieval.chunk_size {old} -> {r['chunk_size']}"
    return None

def fix_rule(defn, key, tried):
    for i, (text, needs_tools) in enumerate(RULE_BANK.get(key, [])):
        tid = f"{key}#{i}"
        if tid in tried or (needs_tools and not defn["tools"]):
            continue
        tried.add(tid)
        defn["rules"].append(text)
        return f"added rule: {text}"
    return None

def apply_fixes(defn, results, tried):
    groups = {}
    for r in results:
        if not r["passed"]:
            groups.setdefault(fkey(r), []).append(r)
    changes = []
    for key, items in sorted(groups.items(), key=lambda kv: -len(kv[1]))[:2]:
        ids = [r["id"] for r in items]
        multi = sum(1 for r in items if r["type"] == "multi_doc")
        if key == "retrieval_miss" or multi >= max(1, len(items) // 2):
            change = fix_retrieval(defn, tried) or fix_rule(defn, key, tried)
        else:
            change = fix_rule(defn, key, tried)
        if change:
            changes.append({"category": key, "change": change, "addresses": ids,
                            "why": f"{len(ids)} case(s) failed as '{key}'"
                                   + (" (mostly multi-document)" if multi else "")})
    return changes

def optimize(run_dir, defn, cases, max_iter=3, target=0.9, log=print):
    from runner import Agent
    path = os.path.join(run_dir, "agent_def.yaml")
    tried, iter_log, scorecard = set(), [], []

    def evaluate(d, tag):
        save_agent(d, path)
        res = run_eval(Agent(path), cases, log)
        with open(os.path.join(run_dir, f"results_iter{tag}.json"), "w", encoding="utf-8") as f:
            json.dump(res, f, indent=2, ensure_ascii=False)
        return res, summarize(res)

    cur = copy.deepcopy(defn)
    log("-- iteration 0 (baseline) --")
    res, score = evaluate(cur, 0)
    scorecard.append({"iteration": 0, "kept": True, **score})
    log(f"   baseline pass rate: {score['pass_rate']}")

    for it in range(1, max_iter + 1):
        if score["pass_rate"] >= target or not score["failures"]:
            break
        new = copy.deepcopy(cur)
        new["version"] = cur["version"] + 1
        changes = apply_fixes(new, res, tried)
        if not changes:
            log("   no more fixes available")
            break
        log(f"-- iteration {it}: {[c['change'] for c in changes]} --")
        res2, score2 = evaluate(new, it)
        rolled = score2["pass_rate"] < score["pass_rate"]
        iter_log.append({"iteration": it, "score_before": score["pass_rate"],
                         "score_after": score2["pass_rate"], "rolled_back": rolled,
                         "changes": changes})
        scorecard.append({"iteration": it, "kept": not rolled, **score2})
        log(f"   {score['pass_rate']} -> {score2['pass_rate']}" + ("  ROLLED BACK" if rolled else ""))
        if not rolled:
            cur, res, score = new, res2, score2

    save_agent(cur, path)
    return cur, res, score, iter_log, scorecard