import argparse, json, os
from ingest import load_documents, chunk_documents, Retriever
from intake import run_intake
from groundability import check_requirements

def save(path, obj):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--brief", required=True)
    ap.add_argument("--docs", required=True)
    ap.add_argument("--run", required=True)
    ap.add_argument("--auto", action="store_true", help="no questions, for unattended runs")
    args = ap.parse_args()
    os.makedirs(args.run, exist_ok=True)

    print("== Stage 1: intake ==")
    req = run_intake(args.brief, args.docs, auto=args.auto)

    print("== Stage 2: groundability check ==")
    retriever = Retriever(chunk_documents(load_documents(args.docs)))
    req = check_requirements(req, retriever)
    save(os.path.join(args.run, "requirements.json"), req)

    for r in req["groundability"]["topics"]:
        print(f"  [{r['status']:11}] {r['coverage']:.2f}  {r['topic']}  -> {r['best_source']}")
    if req["known_gaps"]:
        print("WARNING: documents cannot support:", req["known_gaps"])
    print("Saved", os.path.join(args.run, "requirements.json"))

if __name__ == "__main__":
    main()