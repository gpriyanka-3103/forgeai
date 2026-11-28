from ingest import tokenize

STOP = set("a an the of for and or to in on at is are be how what when who which "
           "with about by from policy policies rules rule info information "
           "ship shipping shore staff company employee employees".split())

# Words that describe what the assistant DOES, not what the documents SAY.
ACTIONS = set("compare comparison explain explanation search find lookup advice "
              "help guidance assist answer question summary".split())

# Words that mean the same thing in documents.
SYNONYMS = {"cost": ["price"], "price": ["cost"], "fee": ["charge", "price"],
            "pay": ["payment", "salary"], "salary": ["pay"], "holiday": ["leave"],
            "availability": ["stock"], "available": ["stock"],
            "inventory": ["stock"], "delivery": ["lead", "shipping"]}

def keywords(topic):
    return [w for w in tokenize(topic)
            if w not in STOP and w not in ACTIONS and len(w) > 2]

def topic_coverage(topic, retriever, top_k=3):
    kws = keywords(topic)
    if not kws:
        return {"topic": topic, "coverage": 0.0, "status": "not_a_subject",
                "best_source": None}
    query = " ".join(kws + [s for k in kws for s in SYNONYMS.get(k, [])])
    hits = retriever.search(query, top_k=top_k)
    best, best_src = 0.0, None
    for h in hits:                      # score each chunk on its own
        tokens = set(tokenize(h["text"]))
        found = 0
        for kw in kws:
            options = [kw] + SYNONYMS.get(kw, [])
            if any(t.startswith(o[:5]) for t in tokens for o in options):
                found += 1
        cov = found / len(kws)
        if cov > best:
            best, best_src = cov, h["source"]
    status = "covered" if best >= 0.6 else "unsupported"
    return {"topic": topic, "coverage": round(best, 2), "status": status,
            "best_source": best_src}

def check_requirements(req, retriever):
    results = [topic_coverage(t, retriever) for t in req["must_answer_topics"]]
    gaps = [r["topic"] for r in results if r["status"] == "unsupported"]
    actions = [r["topic"] for r in results if r["status"] == "not_a_subject"]

    # Gap topics cannot be answered from the documents, so the agent must say
    # "the documents do not cover this" instead of guessing.
    req["known_gaps"] = gaps
    req["dropped_actions"] = actions
    req["must_answer_topics"] = [t for t in req["must_answer_topics"]
                                 if t not in gaps and t not in actions]
    req["must_refuse_topics"] = req["must_refuse_topics"] + [
        f"{g} (not covered by the documents)" for g in gaps]
    req["groundability"] = {"topics": results, "unsupported": gaps,
                            "dropped_actions": actions}
    return req