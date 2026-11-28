import json, sys
r = json.load(open(sys.argv[1] + "/results_final.json", encoding="utf-8"))
for x in r:
    if not x["passed"]:
        print(x["id"], x["type"], "|", x["failure"], x["sub"])
        print("  Q:", x["question"][:110])
        print("  facts:", x["key_facts"], "| tools:", x["tools_used"])
        print("  A:", x["answer"][:130].replace("\n", " "))
        print("  refused:", x["refused"], "| retrieval_hit:", x["retrieval_hit"])