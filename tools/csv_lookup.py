import csv, os, re

def run(args, ctx):
    words = [w for w in re.findall(r"[a-z0-9.\-]+", str(args.get("query", "")).lower())
             if len(w) > 2]
    found = []
    for name in sorted(os.listdir(ctx["docs_folder"])):
        if not name.lower().endswith(".csv"):
            continue
        with open(os.path.join(ctx["docs_folder"], name), encoding="utf-8") as f:
            for row in csv.DictReader(f):
                line = " ".join(str(v) for v in row.values()).lower()
                score = sum(1 for w in words if w in line)
                if score:
                    found.append((score, name, row))
    found.sort(key=lambda x: -x[0])
    if not found:
        return "No matching rows."
    return "\n".join(f"[{n}] " + "; ".join(f"{k}: {v}" for k, v in r.items())
                     for _, n, r in found[:5])