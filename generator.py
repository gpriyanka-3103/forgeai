import yaml
from llm import chat_json, AGENT_MODEL
from intake import read_prompt
from tools import REGISTRY

DEFAULT_RULES = [
    "Answer ONLY from the CONTEXT passages and tool results. Never use outside knowledge.",
    "If the context does not contain the answer, set refused to true and say the documents do not cover it.",
    "Copy numbers, dates and names exactly as written in the context.",
    "Keep answers short: 1 to 4 sentences.",
]

def propose_tools(req):
    catalog = "\n".join(f"- {n}: {t['description']}" for n, t in REGISTRY.items())
    prompt = (read_prompt("gen_tools.txt")
              .replace("{BRIEF}", req["brief"]).replace("{SCOPE}", req["scope"])
              .replace("{TOPICS}", ", ".join(req["must_answer_topics"]))
              .replace("{FILES}", ", ".join(req["documents"]))
              .replace("{TOOLS}", catalog))
    data = chat_json([{"role": "user", "content": prompt}])
    out = data.get("tools", [])
    return out if isinstance(out, list) else []

def has_evidence(name, text, has_csv):
    spec = REGISTRY[name]
    if spec["needs_csv"] and not has_csv:
        return False
    return (not spec["triggers"]) or any(x in text for x in spec["triggers"])

def select_tools(req):
    has_csv = any(f.lower().endswith(".csv") for f in req["documents"])
    text = (req["brief"] + " " + req["scope"]).lower()
    chosen, rejected = [], []
    for t in propose_tools(req):
        if not isinstance(t, dict):
            continue
        name, why = str(t.get("name", "")), str(t.get("why", ""))
        if name not in REGISTRY or any(c["name"] == name for c in chosen):
            continue
        if has_evidence(name, text, has_csv):
            chosen.append({"name": name, "why": why})
        else:
            rejected.append({"name": name, "why": why,
                             "reason": "no evidence for this tool in the brief or documents"})
    return chosen, rejected

def make_persona(req):
    prompt = (read_prompt("gen_system_prompt.txt")
              .replace("{SCOPE}", req["scope"]).replace("{AUDIENCE}", req["audience"])
              .replace("{TONE}", req["tone"])
              .replace("{TOPICS}", ", ".join(req["must_answer_topics"])))
    try:
        text = str(chat_json([{"role": "user", "content": prompt}]).get("system_prompt", "")).strip()
    except Exception:
        text = ""
    if len(text) < 40:      # fallback if the small model failed
        text = (f"You are an assistant. {req['scope']} You serve: {req['audience']} "
                f"Tone: {req['tone']}")
    return text

def generate_agent(req, docs_folder, name):
    rules = list(DEFAULT_RULES)
    if req["must_refuse_topics"]:
        rules.append("Refuse politely (refused = true) if asked about: "
                     + "; ".join(req["must_refuse_topics"]) + ".")
    tools, rejected = select_tools(req)
    return {
        "name": name,
        "version": 1,
        "brief": req["brief"],
        "docs_folder": docs_folder,
        "system_prompt": make_persona(req),
        "rules": rules,
        "retrieval": {"mode": "bm25", "chunk_size": 150, "chunk_overlap": 30, "top_k": 4},
        "tools": tools,
        "rejected_tools": rejected,
        "output_contract": {"answer": "string", "sources": "list of document file names",
                            "refused": "true or false"},
        "model": AGENT_MODEL,
    }

def save_agent(defn, path):
    with open(path, "w", encoding="utf-8") as f:
        yaml.safe_dump(defn, f, sort_keys=False, allow_unicode=True, width=100)