#!/usr/bin/env python3
import csv
from pathlib import Path
import statistics

CSV = Path(r"C:/Users/DanielW1814/Desktop/Spa11y Ready/downloads/translation_embeddings.csv")
if not CSV.exists():
    print("Embeddings CSV not found:", CSV)
    raise SystemExit(1)

sims = []
rows = []
with CSV.open(newline='', encoding='utf-8') as f:
    r = csv.DictReader(f)
    for row in r:
        val = row.get('embed_sim')
        try:
            sim = float(val) if val not in (None, '', 'None') else None
        except Exception:
            sim = None
        rows.append(row)
        if sim is not None:
            sims.append(sim)

print(f"Total pairs in CSV: {len(rows)}")
print(f"Pairs with embedding similarity: {len(sims)}")
if sims:
    print(f"Mean embed_sim: {statistics.mean(sims):.4f}")
    print(f"Median embed_sim: {statistics.median(sims):.4f}")
    thresh = 0.65
    ge = sum(1 for s in sims if s >= thresh)
    print(f"Pairs >= {thresh}: {ge} ({ge/len(sims):.1%})")
else:
    print('No embedding similarities computed.')
