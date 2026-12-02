"""Charts for the README (run after src/etl.py)."""
import json
import pathlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT, FIG = ROOT / "output", ROOT / "reports" / "figures"
FIG.mkdir(parents=True, exist_ok=True)
seg = pd.read_csv(OUT / "kpi_segments.csv")
dq = json.loads((OUT / "dq_report.json").read_text(encoding="utf-8"))

fig, ax = plt.subplots(1, 2, figsize=(11, 4))
s = seg.sort_values("customers")
ax[0].barh(s["segment"], s["customers"], color="#2E6FBA"); ax[0].set_title("Customers per segment")
for y, v in enumerate(s["customers"]): ax[0].text(v + 2, y, str(v), va="center", fontsize=9)
m = seg[seg["mrr_eur"] > 0].sort_values("mrr_eur")
colors = ["#D9534F" if x == "At risk (inactive)" else "#2E6FBA" for x in m["segment"]]
ax[1].barh(m["segment"], m["mrr_eur"], color=colors); ax[1].set_title("MRR per segment (€) – red = at risk")
for y, v in enumerate(m["mrr_eur"]): ax[1].text(v + 100, y, f"{v:,.0f}", va="center", fontsize=9)
for a in ax: a.spines[["top", "right"]].set_visible(False)
plt.tight_layout(); plt.savefig(FIG / "segments.png", dpi=130)

fig, ax = plt.subplots(figsize=(7, 3.2))
labels = ["Contacts (CRM export)", "Missing e-mail", "Duplicate contacts", "Clean customers"]
vals = [dq["rows_in"]["crm_contacts"], -dq["crm_missing_email"], -dq["crm_duplicate_contacts"], dq["customer_360_rows"]]
ax.bar(labels, [abs(v) for v in vals], color=["#999", "#D9534F", "#D9534F", "#2E8B57"])
for i, v in enumerate(vals): ax.text(i, abs(v) + 5, f"{v:+d}" if 0 < i < 3 else str(v), ha="center")
ax.set_title("Data cleaning: 431 CRM rows → 400 unique customers"); ax.spines[["top", "right"]].set_visible(False)
plt.xticks(fontsize=8); plt.tight_layout(); plt.savefig(FIG / "data_quality.png", dpi=130)
print("charts saved")
