import re, sys, yaml
from llm import chat_json
from ingest import load_documents, chunk_documents, Retriever
from tools import REGISTRY

def answer_text(out):
    for k in ("answer", "response", "final_answer"):
        v = out.get(k)
        if v:
            return str(v).strip()
    return ""

class Agent:
    def __init__(self, def_path):
        with open(def_path, encoding="utf-8") as f:
            self.d = yaml.safe_load(f)
        r = self.d["retrieval"]
        docs = load_documents(self.d["docs_folder"])
        self.known_files = {n for n, _ in docs}
        self.retriever = Retriever(chunk_documents(docs, r["chunk_size"], r["chunk_overlap"]))
        self.tool_names = [t["name"] for t in self.d["tools"]]

    def system(self):
        s = self.d["system_prompt"] + "\n\nRULES:\n"
        s += "\n".join(f"{i+1}. {r}" for i, r in enumerate(self.d["rules"]))
        if self.tool_names:
            s += "\n\nTOOLS you may call (only if the context is not enough):\n"
            for n in self.tool_names:
                s += f"- {n}: {REGISTRY[n]['description']} args: {REGISTRY[n]['args']}\n"
            s += ('To call a tool, reply with {"tool_call": {"name": "...", "args": {...}}} '
                  "and nothing else. Otherwise give the final answer.\n")
        s += ('\nFINAL ANSWER FORMAT, JSON only: {"answer": "...", '
              '"sources": ["file names you used"], "refused": false}')
        return s

    def _call(self, question, context, tool_log, final_only=False):
        user = f"CONTEXT:\n{context}\n"
        for t in tool_log:
            user += f"\nTOOL RESULT ({t['name']}): {t['result']}\n"
        user += f"\nQUESTION: {question}"
        if final_only:
            user += "\n\nDo NOT call any tool now. Give the final answer in the JSON answer format."
        return chat_json([{"role": "system", "content": self.system()},
                          {"role": "user", "content": user}])

    def ask(self, question):
        hits = self.retriever.search(question, top_k=self.d["retrieval"]["top_k"])
        context = "\n\n".join(f"[{h['source']}] {h['text']}" for h in hits)
        tool_log, out = [], {}
        try:
            for step in range(3):
                final_only = (step == 2)          # last step: tools not allowed
                out = self._call(question, context, tool_log, final_only)
                call = out.get("tool_call")
                if final_only or not (isinstance(call, dict) and call.get("name") in self.tool_names):
                    break
                args = call.get("args") if isinstance(call.get("args"), dict) else {}
                result = REGISTRY[call["name"]]["run"](args, {"docs_folder": self.d["docs_folder"]})
                tool_log.append({"name": call["name"], "args": args, "result": result})
            if "tool_call" in out or not answer_text(out):
                out = self._call(question, context, tool_log, True)   # one forced retry
        except Exception as e:
            out = {"answer": f"[agent error: {e}]", "sources": [], "refused": False}
        refused = out.get("refused", False)
        if isinstance(refused, str):
            refused = refused.strip().lower() == "true"
        srcs = out.get("sources", [])
        srcs = [s for s in srcs if s in self.known_files] if isinstance(srcs, list) else []
        for t in tool_log:                        # files that a table tool really read
            if t["name"] == "csv_lookup":
                for m in re.findall(r"^\[([^\]]+)\]", str(t["result"]), re.M):
                    if m in self.known_files and m not in srcs:
                        srcs.append(m)
                    if refused:
                            out["answer"] = "The documents do not cover this, so I can't answer it."
                            srcs = []            
        return {"answer": answer_text(out), "sources": srcs, "refused": bool(refused),
                "retrieved": [h["id"] for h in hits], "retrieved_sources": [h["source"] for h in hits],
                "context": context, "tool_calls": tool_log,
                "tool_text": " ".join(str(t["result"]) for t in tool_log)}

if __name__ == "__main__":
    agent = Agent(sys.argv[1])
    print(f"Loaded agent '{agent.d['name']}' with tools: {agent.tool_names or 'none'}")
    print("Type a question (empty line to quit).")
    while True:
        q = input("\nYou: ").strip()
        if not q:
            break
        r = agent.ask(q)
        print("Agent:", r["answer"])
        print("  sources:", r["sources"], "| refused:", r["refused"],
              "| tools used:", [t["name"] for t in r["tool_calls"]])