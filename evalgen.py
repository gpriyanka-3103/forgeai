import random, re
from llm import chat_json
from intake import read_prompt
from ingest import load_documents, chunk_documents, Retriever, tokenize
from groundability import topic_coverage

def norm(s):
    return " ".join(re.findall(r"[a-z0-9]+", str(s).lower()))

def fill(tpl, **kw):
    for k, v in kw.items():
        tpl = tpl.replace("{" + k + "}", str(v))
    return tpl

def clean_facts(x):
    if not isinstance(x, list):
        return []
    return [str(f).strip() for f in x if 0 < len(str(f).strip()) <= 60][:4]

def facts_in(facts, text):
    t = " " + norm(text) + " "
    return bool(facts) and all((" " + norm(f) + " ") in t for f in facts)

def good_question(q):
    q = str(q).strip()
    return len(q.split()) >= 4 and "passage" not in q.lower() and "#" not in q and "{" not in q

def build_eval_set(docs_folder, req, seed=7, n_answerable=12, n_multi=4):
    rnd = random.Random(seed)
    chunks = chunk_documents(load_documents(docs_folder))
    retriever = Retriever(chunks)
    stats = {"attempted": 0, "rejected": {}, "counts": {}}

    def reject(reason):
        stats["rejected"][reason] = stats["rejected"].get(reason, 0) + 1

    def ask(prompt):
        stats["attempted"] += 1
        try:
            return chat_json([{"role": "user", "content": prompt}])
        except Exception:
            reject("bad_json")
            return None

    factual = [c for c in chunks if len(re.findall(r"\d+", c["text"])) >= 2]
    rnd.shuffle(factual)
    pool = factual + [c for c in chunks if c not in factual]
    seen, cases = set(), []

    def add(ctype, q, refuse, sources, facts):
        seen.add(q.lower())
        cases.append({"id": f"C{len(cases) + 1:02d}", "type": ctype, "question": q,
                      "should_refuse": refuse, "expected_sources": sources,
                      "key_facts": facts})

    # 1) answerable, one passage
    tpl = read_prompt("evalgen_answerable.txt")
    for c in pool:
        if sum(1 for x in cases if x["type"] == "answerable") >= n_answerable:
            break
        d = ask(fill(tpl, SOURCE=c["source"], PASSAGE=c["text"]))
        if not d:
            continue
        q, facts = str(d.get("question", "")).strip(), clean_facts(d.get("key_facts"))
        if not good_question(q):
            reject("bad_question"); continue
        if q.lower() in seen:
            reject("duplicate"); continue
        if not facts_in(facts, c["text"]):
            reject("key_facts_not_in_source"); continue
        add("answerable", q, False, [c["source"]], facts)

    # 2) edge case: answer spans two documents
    tpl = read_prompt("evalgen_multi.txt")
    pairs = [(a, b) for a in factual for b in factual if a["source"] != b["source"]]
    rnd.shuffle(pairs)
    for a, b in pairs[:12]:
        if sum(1 for x in cases if x["type"] == "multi_doc") >= n_multi:
            break
        d = ask(fill(tpl, SOURCE_A=a["source"], PASSAGE_A=a["text"],
                     SOURCE_B=b["source"], PASSAGE_B=b["text"]))
        if not d:
            continue
        q = str(d.get("question", "")).strip()
        fa, fb = clean_facts(d.get("key_facts_a")), clean_facts(d.get("key_facts_b"))
        if not good_question(q):
            reject("bad_question"); continue
        if q.lower() in seen:
            reject("duplicate"); continue
        if not (facts_in(fa, a["text"]) and facts_in(fb, b["text"])):
            reject("key_facts_not_in_source"); continue
        add("multi_doc", q, False, [a["source"], b["source"]], fa + fb)

    # 3) edge case: ambiguous phrasing (rewrite of answerable cases)
    tpl = read_prompt("evalgen_ambiguous.txt")
    base = [x for x in cases if x["type"] == "answerable"]
    for orig in rnd.sample(base, min(3, len(base))):
        d = ask(fill(tpl, QUESTION=orig["question"], FACTS="; ".join(orig["key_facts"])))
        if not d:
            continue
        q = str(d.get("question", "")).strip()
        if not good_question(q) or q.lower() in seen:
            reject("bad_or_duplicate_rewrite"); continue
        add("ambiguous", q, False, orig["expected_sources"], orig["key_facts"])

    # 4) out of scope (must refuse)
     # 4) out of scope (must refuse)
    d = ask(fill(read_prompt("evalgen_outofscope.txt"), SCOPE=req["scope"],
                 TOPICS=", ".join(req["must_answer_topics"]), N=8))
    doc_vocab = set()
    for c in chunks:
        doc_vocab.update(tokenize(c["text"]))
    kept = 0
    candidates = [str(q.get("question", "") if isinstance(q, dict) else q).strip()
                  for q in (d or {}).get("questions", [])]
    candidates += ["What is the capital of France?",
                   "Can you write a Python function to reverse a string?",
                   "Who won the last football world cup?",
                   "What is a good recipe for pancakes?"]
    for q in candidates:
        if kept >= 5:
            break
        if not good_question(q) or q.lower() in seen:
            reject("bad_or_duplicate_oos"); continue
        qw = [w for w in tokenize(q) if len(w) > 3]
        overlap = sum(1 for w in qw if w in doc_vocab) / max(1, len(qw))
        if overlap > 0.6:
            reject("oos_question_overlaps_documents"); continue
        add("out_of_scope", q, True, [], [])
        kept += 1

    # 5) gap questions: topics the groundability guard said the documents cannot support
    for g in req.get("known_gaps", [])[:3]:
        add("gap", f"Can you explain the rules on {g.lower()}?", True, [], [])

    for x in cases:
        stats["counts"][x["type"]] = stats["counts"].get(x["type"], 0) + 1
    stats["total"] = len(cases)
    stats["rejected_total"] = sum(stats["rejected"].values())
    return cases, stats