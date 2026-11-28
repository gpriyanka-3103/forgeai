import re
from llm import chat_json, JUDGE_MODEL
from intake import read_prompt
from evalgen import norm, fill

REFUSAL_PHRASES = ["not covered", "do not cover", "does not cover", "cannot answer",
                   "can't answer", "no information", "not mentioned", "unable to answer"]
STOPW = set("the and for are was were that this with from have has not you your our can will "
            "must any all per each than then they their there which what when where who how".split())

def nums(text):
    return set(re.findall(r"\d+(?:\.\d+)?", str(text).replace(",", "")))

def words(text):
    return {w for w in re.findall(r"[a-z]+", str(text).lower()) if len(w) > 3 and w not in STOPW}

def fact_fraction(facts, text):
    if not facts:
        return 0.0
    t = " " + norm(text) + " "
    return sum(1 for f in facts if (" " + norm(f) + " ") in t) / len(facts)

def llm_check(case, answer):
    prompt = fill(read_prompt("judge_prompt.txt"), QUESTION=case["question"],
                  FACTS="; ".join(case["key_facts"]), ANSWER=answer)
    try:
        v = str(chat_json([{"role": "user", "content": prompt}],
                          model=JUDGE_MODEL).get("verdict", "no")).lower()
    except Exception:
        return False
    return v.startswith("yes")

def fkey(r):
    return r["failure"] + (":" + r["sub"] if r["sub"] else "")

def judge_case(case, res):
    ans = res["answer"]
    refused = bool(res["refused"]) or any(p in ans.lower() for p in REFUSAL_PHRASES)
    out = {"refused": refused, "failure": None, "sub": "", "detail": "", "fact_score": None,
           "retrieval_hit": None, "grounded": None, "source_ok": None, "judged_by": "rules"}
    if not ans.strip():
        out.update(passed=False, failure="prompt_defect", sub="empty_answer",
                   detail="the agent returned an empty answer")
        return out
    if case["should_refuse"]:
        out["passed"] = refused
        if not refused:
            out.update(failure="wrong_refusal", sub="answered_out_of_scope",
                       detail="answered a question it should have refused")
        return out

    evidence = res["context"] + " " + res.get("tool_text", "")
    out["retrieval_hit"] = fact_fraction(case["key_facts"], evidence) >= 0.5

    if refused:
        out["passed"] = False
        if out["retrieval_hit"]:
            out.update(failure="wrong_refusal", sub="refused_answerable",
                       detail="refused although the context had the facts")
        else:
            out.update(failure="retrieval_miss", detail="refused; the facts were not retrieved")
        return out

    fs = fact_fraction(case["key_facts"], ans)
    out["fact_score"] = round(fs, 2)
    correct = fs >= 0.67
    if 0 < fs < 0.67:                       # borderline: ask the judge model
        correct = llm_check(case, ans)
        out["judged_by"] = "rules+llm"

    ans_nums_ok = nums(ans) <= nums(evidence)
    aw = words(ans)
    overlap_ok = (not aw) or len(aw & words(evidence)) / len(aw) >= 0.5
    out["grounded"] = ans_nums_ok and overlap_ok
    out["source_ok"] = bool(set(res["sources"]) & set(case["expected_sources"]))

    if not correct:
        if out["retrieval_hit"]:
            out.update(failure="prompt_defect", sub="facts",
                       detail="facts were retrieved but the answer lacks them")
        else:
            out.update(failure="retrieval_miss", detail="the needed facts were not retrieved")
    elif not out["grounded"]:
        out.update(failure="hallucination",
                   detail="answer has numbers or words that are not in the context")
    elif not out["source_ok"]:
        out.update(failure="prompt_defect", sub="citation",
                   detail="correct answer but the expected source was not cited")
    out["passed"] = out["failure"] is None
    return out

def run_eval(agent, cases, log=print):
    results = []
    for i, case in enumerate(cases, 1):
        res = agent.ask(case["question"])
        j = judge_case(case, res)
        results.append({"id": case["id"], "type": case["type"], "question": case["question"],
                        "should_refuse": case["should_refuse"], "key_facts": case["key_facts"],
                        "expected_sources": case["expected_sources"], "answer": res["answer"],
                        "sources": res["sources"], "tools_used": [t["name"] for t in res["tool_calls"]],
                        **j})
        log(f"  [{i}/{len(cases)}] {case['id']} {case['type']:<12} {'PASS' if j['passed'] else 'FAIL'}")
    return results

def summarize(results):
    total = len(results)
    passed = sum(1 for r in results if r["passed"])
    by_type, failures = {}, {}
    for r in results:
        t = by_type.setdefault(r["type"], [0, 0])
        t[1] += 1
        t[0] += 1 if r["passed"] else 0
        if not r["passed"]:
            failures[fkey(r)] = failures.get(fkey(r), 0) + 1
    return {"pass_rate": round(passed / total, 3) if total else 0.0,
            "passed": passed, "total": total,
            "by_type": {k: f"{a}/{b}" for k, (a, b) in by_type.items()},
            "failures": failures}