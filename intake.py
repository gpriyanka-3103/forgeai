from llm import chat_json
from ingest import load_documents

def read_prompt(name):
    with open(f"prompts/{name}", encoding="utf-8") as f:
        return f.read()

def doc_overview(docs):
    lines = []
    for name, text in docs:
        words = text.split()
        lines.append(f"- {name} ({len(words)} words): {' '.join(words[:80])}")
    return "\n".join(lines)

def ask_questions(brief, overview):
    prompt = (read_prompt("intake_questions.txt")
              .replace("{BRIEF}", brief).replace("{DOCS}", overview))
    data = chat_json([{"role": "user", "content": prompt}])
    qs = [str(q).strip() for q in data.get("questions", []) if str(q).strip()]
    return qs[:5]  # hard limit, in code, not just in the prompt

def run_intake(brief, docs_folder, auto=False):
    docs = load_documents(docs_folder)
    if not docs:
        raise SystemExit(f"No readable documents found in {docs_folder}")
    overview = doc_overview(docs)

    qa = []
    for q in ask_questions(brief, overview):
        if auto:
            a = "(requester not available - use sensible defaults)"
        else:
            a = input(f"\nQ: {q}\nYour answer (Enter to skip): ").strip() or "(skipped)"
        qa.append({"question": q, "answer": a})

    qa_text = "\n".join(f"Q: {x['question']}\nA: {x['answer']}" for x in qa) or "(none)"
    prompt = (read_prompt("intake_requirements.txt")
              .replace("{BRIEF}", brief).replace("{DOCS}", overview).replace("{QA}", qa_text))

    req = {}
    for _ in range(2):
        req = chat_json([{"role": "user", "content": prompt}])
        if req.get("must_answer_topics"):
            break

    for key in ("scope", "audience", "tone"):
        req[key] = str(req.get(key, ""))
    for key in ("must_answer_topics", "must_refuse_topics"):
        val = req.get(key, [])
        req[key] = [str(x) for x in val] if isinstance(val, list) else []
    if not req["must_answer_topics"]:
        raise SystemExit("Intake failed: model produced no must-answer topics.")

    req["brief"] = brief
    req["clarifications"] = qa
    req["documents"] = [name for name, _ in docs]
    return req