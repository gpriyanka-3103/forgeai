import json, re, requests

OLLAMA_URL = "http://localhost:11434/api/chat"
AGENT_MODEL = "qwen2.5:3b"   # builds and runs agents
JUDGE_MODEL = "llama3.2:3b"  # different model for judging

def chat(messages, model=AGENT_MODEL, json_mode=False, temperature=0.2):
    payload = {"model": model, "messages": messages, "stream": False,
               "options": {"temperature": temperature}}
    if json_mode:
        payload["format"] = "json"
    r = requests.post(OLLAMA_URL, json=payload, timeout=600)
    r.raise_for_status()
    return r.json()["message"]["content"]

def chat_json(messages, model=AGENT_MODEL, retries=3):
    last = ""
    for _ in range(retries):
        last = chat(messages, model, json_mode=True)
        try:
            return json.loads(last)
        except Exception:
            m = re.search(r"\{.*\}", last, re.S)
            if m:
                try:
                    return json.loads(m.group(0))
                except Exception:
                    pass
    raise ValueError("Model never returned valid JSON: " + last[:200])