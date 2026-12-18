"""
ECO346 Assignment 4 (Fall 2026, Section A) -- Food insecurity across Pakistan's districts
Registration: FA24-BED-033  ->  N = 33, k = ((33 - 1) mod 126) + 1 = 33

All data are read directly from the course repository (no local copies).
Run from the repository root:   python code/a4_food_insecurity.py
Outputs: SVG figures in figures/, numbers printed and saved to code/results.txt
"""
import io
import os

import geopandas as gpd
import mapclassify as mc
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import BoundaryNorm, ListedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

BASE = "https://raw.githubusercontent.com/rafi-amiruddin/DVTE/main/data/"
REG_LAST3 = 33
FIG = "figures"
os.makedirs(FIG, exist_ok=True)
plt.rcParams.update({"font.family": "DejaVu Sans", "svg.fonttype": "none"})

# Equal-area projection for Pakistan: Asia South Albers Equal Area Conic
CRS = "ESRI:102028"
CRS_NAME = "Asia South Albers Equal Area Conic (ESRI:102028)"
SRC = "Source: PBS, PSLM 2019-20 household survey (FIES module), via DVTE course repository"
GRAY = "#c8c8c8"
PAL5 = ["#fef0d9", "#fdcc8a", "#fc8d59", "#e34a33", "#b30000"]   # one 5-colour palette for both maps

out = io.StringIO()


def say(*a):
    line = " ".join(str(x) for x in a)
    print(line)
    out.write(line + "\n")


# ------------------------------------------------------------------ data
dmap = gpd.read_file(BASE + "geo/pak_districts_pslm2019.gpkg")          # 133 units
codes = pd.read_csv(BASE + "geo/pslm2019_district_codes.csv")            # 126 districts
hh = pd.read_csv(BASE + "pslm_hh_subset.csv",
                 usecols=["hhid", "dist_code", "prov_code", "hhweight", "fies_raw"])

say("Households in file:", len(hh), "| with missing fies_raw:", int(hh["fies_raw"].isna().sum()))
hh["n_all"] = 1
v = hh[hh["fies_raw"].notna()].copy()                 # missing fies_raw left out of every share
v["insecure"] = (v["fies_raw"] >= 4).astype(float)


def wshare(d):
    w, y = d["hhweight"], d["insecure"]
    p = np.average(y, weights=w)
    n_eff = w.sum() ** 2 / (w ** 2).sum()             # Kish effective sample size (used in Q5)
    se = np.sqrt(p * (1 - p) / n_eff)
    return pd.Series({"share": 100 * p, "se": 100 * se, "n_fies": len(d)})


# ============================================================ QUESTION 1
say("\n=== Q1.1 ===")
dist = v.groupby("dist_code").apply(wshare, include_groups=False)
dist["n_hh"] = hh.groupby("dist_code").size()       # households in the file (all rows)
dist = codes[["dist_code", "pslm_name"]].merge(dist.reset_index(), on="dist_code", how="left")
say("Districts with a share:", dist["share"].notna().sum())
say(f"Share range: {dist['share'].min():.2f}% to {dist['share'].max():.2f}%; "
    f"median {dist['share'].median():.2f}%")
dist.round(4).to_csv("code/q1_district_shares.csv", index=False)

say("\n=== Q1.2 ===")
m = dmap.merge(dist, on="dist_code", how="left")
say("Map units:", len(m), "| receiving a value:", int(m["share"].notna().sum()))
small = m[m["n_hh"] < 50]
say("Districts with fewer than 50 households:", len(small))
for _, r in small.sort_values("n_hh").iterrows():
    say(f"   {r['district']} ({int(r['dist_code'])}): {int(r['n_hh'])} households, share {r['share']:.1f}%")
say("Not surveyed:", "; ".join(m.loc[m["share"].isna(), "district"]))

# ============================================================ QUESTION 2
say("\n=== Q2.1 ===")
y = dist["share"].to_numpy()
q = mc.Quantiles(y, k=5)
fj = mc.FisherJenks(y, k=5)
say("Quantile breaks (upper bounds, %):     ", ", ".join(f"{b:.2f}" for b in q.bins))
say("Fisher-Jenks breaks (upper bounds, %): ", ", ".join(f"{b:.2f}" for b in fj.bins))
say("Quantile class counts:    ", list(q.counts))
say("Fisher-Jenks class counts:", list(fj.counts))
lo = y.min()
m["cls_q"] = np.nan
m["cls_fj"] = np.nan
has = m["share"].notna()
m.loc[has, "cls_q"] = mc.UserDefined(m.loc[has, "share"].to_numpy(), q.bins).yb + 1
m.loc[has, "cls_fj"] = mc.UserDefined(m.loc[has, "share"].to_numpy(), fj.bins).yb + 1

mp = m.to_crs(CRS)


def class_map(ax, col, bins, title):
    cmap = ListedColormap(PAL5)
    mp[mp["share"].isna()].plot(ax=ax, color=GRAY, edgecolor="white", linewidth=0.3)
    mp[mp["share"].notna()].plot(ax=ax, column=col, cmap=cmap, vmin=0.5, vmax=5.5,
                                 edgecolor="white", linewidth=0.3)
    sm = mp[mp["n_hh"] < 50]
    pts = sm.geometry.representative_point()
    ax.scatter(pts.x, pts.y, marker="o", s=22, facecolor="none", edgecolor="black", linewidth=1)
    edges = [lo] + list(bins)
    handles = [Patch(facecolor=PAL5[i], edgecolor="#999", label=f"{edges[i]:.1f} – {edges[i+1]:.1f}")
               for i in range(5)]
    handles += [Patch(facecolor=GRAY, label="Not surveyed"),
                Line2D([], [], marker="o", ls="", mfc="none", mec="black", label="Fewer than 50 households")]
    ax.legend(handles=handles, title="Food-insecure households (%)", loc="lower right",
              fontsize=8, title_fontsize=8, frameon=False)
    ax.set_title(title, fontsize=10, loc="left")
    ax.set_axis_off()


fig, axes = plt.subplots(1, 2, figsize=(16, 9))
class_map(axes[0], "cls_q", q.bins, "Quantile breaks (5 classes, ~25 districts each)")
class_map(axes[1], "cls_fj", fj.bins, "Fisher–Jenks natural breaks (5 classes)")
fig.suptitle("Share of food-insecure households (FIES raw score ≥ 4, survey-weighted), by district, "
             "Pakistan 2019-20\n" + SRC + f"\nProjection: {CRS_NAME}", fontsize=11, x=0.02, ha="left")
fig.savefig(f"{FIG}/q2_quantile_vs_fisher_jenks.svg", bbox_inches="tight")
plt.close(fig)

# ============================================================ QUESTION 3
say("\n=== Q3.1 ===")
PROV = {1: "Khyber Pakhtunkhwa", 2: "Punjab (incl. Islamabad)", 3: "Sindh", 4: "Balochistan"}
# Islamabad's households carry prov_code 2 (Punjab) in PSLM; check via the map's pslm_prov too
pp = dmap[["dist_code", "pslm_prov"]].dropna()
v2 = v.merge(pp, on="dist_code", how="left")
say("Households whose prov_code differs from map pslm_prov:", int((v2["prov_code"] != v2["pslm_prov"]).sum()))
prov = v2.groupby("pslm_prov").apply(wshare, include_groups=False)
prov.index = prov.index.astype(int)
for p, r in prov.iterrows():
    say(f"   {PROV[p]}: {r['share']:.1f}%  (households with FIES: {int(r['n_fies'])})")
nat = v.pipe(wshare)
say(f"Pakistan (surveyed areas): {nat['share']:.1f}%")

pm = dmap[dmap["pslm_prov"].notna()].dissolve(by="pslm_prov").reset_index()
pm["pslm_prov"] = pm["pslm_prov"].astype(int)
pm = pm.merge(prov["share"].rename("pshare"), left_on="pslm_prov", right_index=True).to_crs(CRS)
ns = dmap[dmap["pslm_prov"].isna()].to_crs(CRS)

# common scale: same classed bins (Fisher-Jenks) for both maps
fig, axes = plt.subplots(1, 2, figsize=(16, 9))
cmap = ListedColormap(PAL5)
edges = [0] + list(fj.bins)
norm = BoundaryNorm(edges, cmap.N)
ns.plot(ax=axes[0], color=GRAY, edgecolor="white", linewidth=0.3)
pm.plot(ax=axes[0], column="pshare", cmap=cmap, norm=norm, edgecolor="white", linewidth=0.8)
for _, r in pm.iterrows():
    c = r.geometry.representative_point()
    axes[0].annotate(f"{PROV[r['pslm_prov']]}\n{r['pshare']:.1f}%", (c.x, c.y), ha="center", fontsize=8)
axes[0].set_title("By province (Islamabad grouped with Punjab)", fontsize=10, loc="left")
mp[mp["share"].isna()].plot(ax=axes[1], color=GRAY, edgecolor="white", linewidth=0.3)
mp[mp["share"].notna()].plot(ax=axes[1], column="share", cmap=cmap, norm=norm, edgecolor="white", linewidth=0.3)
axes[1].set_title("By district", fontsize=10, loc="left")
for ax in axes:
    ax.set_axis_off()
handles = [Patch(facecolor=PAL5[i], edgecolor="#999", label=f"{edges[i]:.1f} – {edges[i+1]:.1f}") for i in range(5)]
handles += [Patch(facecolor=GRAY, label="Not surveyed")]
axes[1].legend(handles=handles, title="Food-insecure households (%)", loc="lower right",
               fontsize=8, title_fontsize=8, frameon=False)
fig.suptitle("Share of food-insecure households (FIES raw score ≥ 4, survey-weighted), Pakistan 2019-20: "
             "province vs district, one common colour scale (Fisher–Jenks breaks)\n" + SRC +
             f"\nProjection: {CRS_NAME}", fontsize=11, x=0.02, ha="left")
fig.savefig(f"{FIG}/q3_province_vs_district.svg", bbox_inches="tight")
plt.close(fig)

# districts furthest from their province average
dd = m[m["share"].notna()].merge(prov["share"].rename("pshare"), left_on="pslm_prov", right_index=True)
dd["gap"] = dd["share"] - dd["pshare"]
say("Largest gaps from province average:")
for _, r in dd.reindex(dd["gap"].abs().sort_values(ascending=False).index).head(8).iterrows():
    say(f"   {r['district']} ({r['province']}): {r['share']:.1f}% vs province {r['pshare']:.1f}% "
        f"(gap {r['gap']:+.1f}, n={int(r['n_hh'])})")
for p in sorted(dd["pslm_prov"].unique()):
    s = dd[dd["pslm_prov"] == p]
    say(f"   range in {PROV[int(p)]}: {s['share'].min():.1f}% ({s.loc[s['share'].idxmin(),'district']}) to "
        f"{s['share'].max():.1f}% ({s.loc[s['share'].idxmax(),'district']})")

# ============================================================ QUESTION 4
say("\n=== Q4.1 ===")
k = ((REG_LAST3 - 1) % 126) + 1
f = codes.iloc[k - 1]
fr = m[m["dist_code"] == f["dist_code"]].iloc[0]
say(f"N = {REG_LAST3}, k = {k}, focus district = {fr['district']} ({int(f['dist_code'])}), {fr['province']}")
say(f"Share: {fr['share']:.2f}%  | households in file: {int(fr['n_hh'])} "
    f"(with FIES answered: {int(fr['n_fies'])})")
say(f"Class, quantile: {int(fr['cls_q'])} of 5 | class, Fisher-Jenks: {int(fr['cls_fj'])} of 5")
ci = (fr["share"] - 1.96 * fr["se"], fr["share"] + 1.96 * fr["se"])
say(f"Approx. 95% interval (Kish effective n): {ci[0]:.1f}% to {ci[1]:.1f}%  (SE {fr['se']:.2f} pp)")
say(f"Province ({fr['province']}) share: {prov.loc[int(fr['pslm_prov']), 'share']:.1f}%")
rank = int((dist["share"] < fr["share"]).sum()) + 1
say(f"Rank among 126 districts (1 = lowest): {rank}")

# ============================================================ QUESTION 5  -- redesign
say("\n=== Q5 ===")
r5 = m[m["share"].notna()].copy().sort_values("share").reset_index(drop=True)
r5["lo"] = (r5["share"] - 1.96 * r5["se"]).clip(lower=0)
r5["hi"] = r5["share"] + 1.96 * r5["se"]
# which districts are clearly above / below the national share?
r5["vs_nat"] = np.where(r5["lo"] > nat["share"], "above", np.where(r5["hi"] < nat["share"], "below", "unclear"))
say("Districts clearly above national share:", int((r5["vs_nat"] == "above").sum()),
    "| clearly below:", int((r5["vs_nat"] == "below").sum()),
    "| cannot tell:", int((r5["vs_nat"] == "unclear").sum()))
say("Median interval width (pp):", round(float((r5["hi"] - r5["lo"]).median()), 1))
top_q = r5[r5["cls_q"] == 5]
say(f"Top quantile class spans {top_q['share'].min():.1f}% to {top_q['share'].max():.1f}% "
    f"({len(top_q)} districts)")

PCOL = {1: "#1b7837", 2: "#2166ac", 3: "#b2182b", 4: "#8c510a"}
fig, ax = plt.subplots(figsize=(10, 22))
yy = np.arange(len(r5))
for p, col in PCOL.items():
    s = r5[r5["pslm_prov"] == p]
    ax.hlines(s.index, s["lo"], s["hi"], color=col, alpha=0.45, linewidth=2)
    big = s[s["n_hh"] >= 50]
    sm_ = s[s["n_hh"] < 50]
    ax.scatter(big["share"], big.index, color=col, s=22, zorder=3, label=PROV[p])
    ax.scatter(sm_["share"], sm_.index, facecolor="white", edgecolor=col, s=26, zorder=3, linewidth=1.3)
ax.axvline(nat["share"], color="black", linestyle="--", linewidth=1)
ax.text(nat["share"] + 0.5, len(r5) - 1, f"Pakistan {nat['share']:.1f}%", fontsize=8, va="top")
labels = [f"{d} ({int(n)})" for d, n in zip(r5["district"], r5["n_hh"])]
ax.set_yticks(yy)
ax.set_yticklabels(labels, fontsize=6.5)
ax.set_ylim(-1, len(r5))
ax.set_xlabel("Food-insecure households, % (survey-weighted), with approx. 95% interval")
ax.grid(axis="x", color="#e5e5e5")
for s in ["top", "right"]:
    ax.spines[s].set_visible(False)
handles = [Line2D([], [], marker="o", ls="", color=c, label=PROV[p]) for p, c in PCOL.items()]
handles += [Line2D([], [], marker="o", ls="", mfc="white", mec="#555", label="Fewer than 50 households"),
            Line2D([], [], color="black", ls="--", label="Pakistan (surveyed areas)")]
ax.legend(handles=handles, loc="lower right", fontsize=8, frameon=False)
ax.set_title("Food-insecure households by district, Pakistan 2019-20 (FIES raw score ≥ 4)\n"
             "All 126 surveyed districts ranked, with uncertainty; household count in brackets\n"
             "Source: PBS, PSLM 2019-20, via DVTE course repository. Not a map, so no projection.",
             fontsize=10, loc="left")
fig.savefig(f"{FIG}/q5_redesign_ranked_intervals.svg", bbox_inches="tight")
plt.close(fig)

with open("code/results.txt", "w") as fh:
    fh.write(out.getvalue())
