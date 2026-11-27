import csv, re
from llm import chat

HEADER = ["part_no", "description", "category", "unit_price_usd",
          "stock", "supplier", "lead_time_days"]
SUPPLIERS = {"MarineParts Ltd", "OceanTech Supply"}

PROMPT = """Output ONLY CSV rows, no header, no explanation, no markdown.
Columns in this exact order: part_no,description,category,unit_price_usd,stock,supplier,lead_time_days
Generate 20 rows of realistic ship engine and deck spare parts.
Rules:
- description must be SPECIFIC and UNIQUE, include a size or engine model,
  for example: Fuel injector O-ring kit for MAN B&W S50ME
- never repeat a description
- category is one of: Engine, Pumps, Filters, Seals, Bearings, Valves, Lubricants, Electrical
- unit_price_usd is a number like 245.50 (vary widely from 5 to 3000)
- stock is a whole number from 0 to 60
- supplier is exactly one of: MarineParts Ltd, OceanTech Supply
- lead_time_days is a whole number from 1 to 30
- part_no is any placeholder like SP-0000"""

def parse(text):
    rows = []
    for line in text.splitlines():
        line = line.strip().strip("`")
        if not line or line.lower().startswith("part_no"):
            continue
        try:
            parts = next(csv.reader([line]))
        except Exception:
            continue
        if len(parts) != 7:
            continue
        desc, cat, price, stock, sup, lead = [p.strip() for p in parts[1:]]
        try:
            price = float(price); stock = int(stock); lead = int(lead)
        except ValueError:
            continue
        if sup not in SUPPLIERS or len(desc) < 8:
            continue
        rows.append([desc, cat, f"{price:.2f}", stock, sup, lead])
    return rows

good, seen = [], set()
for attempt in range(8):
    if len(good) >= 30:
        break
    print("Attempt", attempt + 1, "- have", len(good), "good rows")
    text = chat([{"role": "user", "content": PROMPT}], temperature=0.8)
    for r in parse(text):
        key = r[0].lower()
        if key not in seen:
            seen.add(key)
            good.append(r)

good = good[:30]
print("Final rows:", len(good))
with open("docs_ship/spares_catalogue.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(HEADER)
    for i, r in enumerate(good, start=1):
        w.writerow([f"SP-{1000 + i}"] + r)