import json, os, re
from llm import chat

def clean(text):
    text = re.sub(r"^```[a-z]*\n?", "", text.strip())
    text = re.sub(r"\n?```$", "", text)
    return text.strip()

items = json.load(open("prompts/synth_prompts.json", encoding="utf-8"))
for item in items:
    if not item["out"].startswith("docs_test/"):
        continue
    print("Generating", item["out"], "...")
    text = clean(chat([{"role": "user", "content": item["prompt"]}], temperature=0.7))
    os.makedirs(os.path.dirname(item["out"]), exist_ok=True)
    with open(item["out"], "w", encoding="utf-8") as f:
        f.write(text)
    print("  saved,", len(text.split()), "words")