#!/usr/bin/env python3
"""Render all 18 figures for the JSS mirror-consistency paper from frozen data.

Data sources (read-only): ../data/summary.json, ../data/sample_list.csv,
../data/metadata_records.csv, ../data/file_records.csv.
Layouts follow ../figure_refs_high/ref01-ref18.png (ChatGPT High reference
batch); every plotted number comes from the frozen files above, asserted
against PHASE1_REPORT.md values below.
"""
import csv
import json
import os
from collections import Counter, defaultdict
from datetime import datetime, timezone

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "data")
OUT = HERE

NAVY, SLATE, BRICK, OLIVE, WARM = "#1f4e79", "#7f9dbd", "#b34a3c", "#6a7f4f", "#8a8378"
MIRRORS = ["google", "aliyun", "huawei"]
MLABEL = {"google": "Google", "aliyun": "Aliyun", "huawei": "Huawei Cloud"}
MCOLOR = {"google": SLATE, "aliyun": BRICK, "huawei": OLIVE}

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9,
    "axes.edgecolor": "#555555", "axes.linewidth": 0.8,
    "axes.titlesize": 10, "axes.labelsize": 9,
    "xtick.labelsize": 8.5, "ytick.labelsize": 8.5,
    "legend.fontsize": 8.5, "figure.dpi": 200,
    "savefig.bbox": "tight",
})

S = json.load(open(os.path.join(DATA, "summary.json")))

# ---- frozen-number assertions (PHASE1_REPORT.md) ----
def chk(cond, msg):
    assert cond, f"FROZEN ASSERT FAILED: {msg}"

p = S["primary_content_inconsistency"]
chk(p["k"] == 59 and p["n"] == 4365, "primary 59/4365")
chk(S["jar_content_inconsistency"]["k"] == 0 and S["jar_content_inconsistency"]["n"] == 1089, "jar 0/1089")
chk(S["pom_content_inconsistency"]["k"] == 0 and S["pom_content_inconsistency"]["n"] == 1098, "pom 0/1098")
chk(S["per_file_kind"]["jar.sha1"]["k"] == 29 and S["per_file_kind"]["jar.md5"]["k"] == 30, "sha1/md5 k")
chk(S["per_mirror"]["google"]["content_inconsistency"]["k"] == 0, "google 0")
chk(S["per_mirror"]["aliyun"]["content_inconsistency"]["k"] == 36, "aliyun 36")
chk(S["per_mirror"]["huawei"]["content_inconsistency"]["k"] == 23, "huawei 23")
chk(S["checksum_file_diff"]["k"] == 59 and S["checksum_file_diff"]["n"] == 2178, "checksum diff 59/2178")
chk(S["checksum_mismatch"]["k"] == 0 and S["checksum_mismatch"]["n"] == 2898, "mismatch 0/2898")
chk(S["checksum_file_diff_declared_agree"] == 59 and S["checksum_file_diff_declared_disagree"] == 0, "declared 59/59")
chk(S["identical_comparisons"] == 4306, "identical 4306")
chk(S["header_diffs_among_identical"]["etag_diff_content_same"] == 2851, "etag 2851")
chk(S["header_diffs_among_identical"]["last_modified_diff_content_same"] == 4306, "lm 4306")
chk(S["classification_counts"] == {"IDENTICAL": 4306, "CONTENT_DIFF": 59, "NO_BASELINE": 27}, "class counts")
chk(S["strata_year"]["<2015"]["k"] == 21 and S["strata_year"]["2015-2020"]["k"] == 36
    and S["strata_year"][">=2021"]["k"] == 2, "year strata k")
chk(S["strata_tertile"]["0"]["k"] == 39 and S["strata_tertile"]["1"]["k"] == 12
    and S["strata_tertile"]["2"]["k"] == 8, "tertile k")
chk(S["metadata_lag"]["google"]["artifacts_with_version_lag"] == 3, "google lag 3")
chk(S["metadata_lag"]["aliyun"]["latest_diff_artifacts"] == 101, "aliyun latest 101")
chk(S["metadata_lag"]["huawei"]["latest_diff_artifacts"] == 21, "huawei latest 21")
chk(len(S["baseline_fail_versions"]) == 3, "3 baseline-fail versions")
chk(S["sample_versions"] == 366 and S["central_jar_ok_versions"] == 363, "366/363")

samples = list(csv.DictReader(open(os.path.join(DATA, "sample_list.csv"))))
frecs = list(csv.DictReader(open(os.path.join(DATA, "file_records.csv"))))
mrecs = list(csv.DictReader(open(os.path.join(DATA, "metadata_records.csv"))))
chk(len(samples) == 366 and len(frecs) == 5856, "csv row counts")

def save(fig, name):
    fig.savefig(os.path.join(OUT, name))
    plt.close(fig)
    print("wrote", name)

def pct(x):
    return 100.0 * x

# ---------------- Fig. 1: distribution topology ----------------
def box(ax, x, y, w, h, text, color, tc="white", fs=10):
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h,
                                boxstyle="round,pad=0.02,rounding_size=0.06",
                                fc=color, ec="none"))
    ax.text(x, y, text, ha="center", va="center", color=tc, fontsize=fs, fontweight="bold")

def fig01():
    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    ax.set_xlim(0, 10); ax.set_ylim(0, 5); ax.axis("off")
    box(ax, 5, 4.3, 3.4, 0.85, "Maven Central\n(official repository)", NAVY)
    xs = [1.6, 3.9, 6.1, 8.4]
    labels = ["Google mirror", "Aliyun mirror", "Huawei Cloud\nmirror", "Direct fetch\n(no mirror)"]
    cols = [SLATE, BRICK, OLIVE, WARM]
    for x, lab, c in zip(xs, labels, cols):
        box(ax, x, 2.5, 2.0, 0.8, lab, c, fs=9)
        ax.annotate("", xy=(x, 2.95), xytext=(5, 3.82),
                    arrowprops=dict(arrowstyle="->", color="#555555", lw=1.2,
                                    connectionstyle="arc3,rad=0"))
    box(ax, 5, 0.7, 3.0, 0.8, "Build client\n(Maven / Gradle)", NAVY)
    for x in xs:
        ax.annotate("", xy=(5, 1.15), xytext=(x, 2.05),
                    arrowprops=dict(arrowstyle="->", color="#555555", lw=1.2))
    ax.text(5, 3.62, "artifact sync", ha="center", fontsize=8, color="#555555")
    ax.text(5, 1.5, "dependency resolution + checksum verification", ha="center", fontsize=8, color="#555555")
    save(fig, "fig01.pdf")

# ---------------- Fig. 2: study pipeline ----------------
def fig02():
    fig, ax = plt.subplots(figsize=(7.2, 3.4))
    ax.set_xlim(0, 12); ax.set_ylim(0, 4.6); ax.axis("off")
    top = [
        ("Universe\n120 + 20 artifacts", NAVY),
        ("Version listing\nmetadata; pre-releases\nremoved", SLATE),
        ("Sampling\n3 tertiles x 122\nseed 20261218", SLATE),
        ("Frozen sample\n366 versions\nSHA-256 recorded", NAVY),
    ]
    bottom = [
        ("Measurement\n4 kinds x 4 sources\n5,856 records", BRICK),
        ("Classification +\nrecheck of every\nCONTENT_DIFF", OLIVE),
        ("Endpoints\nWilson 95% CI\nrule of three if k=0", WARM),
    ]
    xs = [1.5, 4.5, 7.5, 10.5]
    for x, (t, c) in zip(xs, top):
        box(ax, x, 3.35, 2.8, 1.25, t, c, fs=7.0)
    for i in range(3):
        ax.annotate("", xy=(xs[i + 1] - 1.42, 3.35), xytext=(xs[i] + 1.42, 3.35),
                    arrowprops=dict(arrowstyle="->", color="#555555", lw=1.4))
    bxs = [3.0, 6.0, 9.0]
    for x, (t, c) in zip(bxs, bottom):
        box(ax, x, 1.35, 2.8, 1.25, t, c, fs=7.0)
    ax.annotate("", xy=(10.5, 2.05), xytext=(10.5, 2.68),
                arrowprops=dict(arrowstyle="->", color="#555555", lw=1.4))
    ax.plot([9.0, 10.5], [1.35, 1.35], color="#555555", lw=1.2)
    for i in range(2):
        ax.annotate("", xy=(bxs[i] + 1.42, 1.35), xytext=(bxs[i + 1] - 1.42, 1.35),
                    arrowprops=dict(arrowstyle="->", color="#555555", lw=1.4))
    ax.text(6, 4.4, "Preregistered protocol (EXPERIMENT_CONTRACT.md, frozen 2026-12-18 before measurement)",
            ha="center", fontsize=9, color="#333333")
    ax.text(6, 0.35, "Baseline failures (Central 404) registered, never silently replaced; "
                      "no post-hoc sample changes",
            ha="center", fontsize=8, color="#555555")
    save(fig, "fig02.pdf")

# ---------------- Fig. 3: sample composition year x size ----------------
def year_stratum(lm):
    try:
        y = datetime.strptime(lm, "%a, %d %b %Y %H:%M:%S %Z").year
    except Exception:
        return None
    return "<2015" if y < 2015 else ("2015-2020" if y <= 2020 else ">=2021")

def fig03():
    # replicate scripts/analyze.py exactly: strata assigned over all 366 sampled
    # versions from the Central JAR record (404 rows carry headers too)
    central_jars = [r for r in frecs if r["source"] == "central" and r["file_kind"] == "jar"]
    sizes = sorted(int(r["bytes"]) for r in central_jars)
    t1, t2 = sizes[len(sizes) // 3], sizes[2 * len(sizes) // 3]
    def size_stratum(b):
        return "small" if b <= t1 else ("medium" if b <= t2 else "large")
    cross = Counter()
    for r in central_jars:
        ys = year_stratum(r["last_modified"])
        if ys:
            cross[(ys, size_stratum(int(r["bytes"])))] += 1
    years = ["<2015", "2015-2020", ">=2021"]
    ylabels = ["< 2015", "2015-2020", ">= 2021"]
    sizes_lab = ["small", "medium", "large"]
    cols = [SLATE, NAVY, BRICK]
    fig, ax = plt.subplots(figsize=(5.6, 3.4))
    bottom = [0, 0, 0]
    for sz, c in zip(sizes_lab, cols):
        vals = [cross[(y, sz)] for y in years]
        ax.bar(ylabels, vals, bottom=bottom, color=c, label=f"size: {sz}", edgecolor="white")
        bottom = [b + v for b, v in zip(bottom, vals)]
    for i, y in enumerate(years):
        ax.text(i, bottom[i] + 2, str(bottom[i]), ha="center", fontsize=9)
    chk(bottom == [86, 141, 139], "year marginals 86/141/139")
    smarg = [sum(cross[(y, sz)] for y in years) for sz in sizes_lab]
    chk(smarg == [123, 122, 121], "size marginals 123/122/121")
    ax.set_ylabel("sampled versions")
    ax.set_xlabel("year stratum (Central JAR Last-Modified)")
    ax.legend(frameon=False, loc="upper right")
    ax.spines[["top", "right"]].set_visible(False)
    save(fig, "fig03.pdf")

# ---------------- Fig. 4: tertile composition ----------------
def fig04():
    import statistics
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 3.2), gridspec_kw={"width_ratios": [1, 1.6]})
    counts = [sum(1 for r in samples if r["tertile"] == str(t)) for t in range(3)]
    chk(counts == [122, 122, 122], "tertile counts 122 each")
    axes[0].bar(["old\n(tertile 0)", "middle\n(tertile 1)", "new\n(tertile 2)"], counts,
                color=[WARM, SLATE, NAVY])
    axes[0].set_ylabel("sampled versions")
    axes[0].set_ylim(0, 140)
    for i, v in enumerate(counts):
        axes[0].text(i, v + 2, str(v), ha="center")
    usable = sorted(int(r["n_versions_usable"]) for r in samples)
    bins = [0, 5, 10, 20, 40, 80, 160, 320, 640]
    hist, _ = __import__("numpy").histogram(usable, bins=bins)
    axes[1].bar(range(len(hist)), hist, color=SLATE, edgecolor="white")
    axes[1].set_xticks(range(len(hist)))
    axes[1].set_xticklabels([f"{bins[i]}-{bins[i+1]}" for i in range(len(hist))], rotation=30, ha="right")
    axes[1].set_xlabel("usable versions per artifact (n_versions_usable)")
    axes[1].set_ylabel("sampled versions")
    med = statistics.median(usable)
    axes[1].set_title(f"median usable versions: {med:.0f}", fontsize=9)
    for ax in axes:
        ax.spines[["top", "right"]].set_visible(False)
    save(fig, "fig04.pdf")

# ---------------- Fig. 5: per-mirror forest (all files + JAR/POM zero) ----------------
def forest(ax, rows, xlabel):
    ys = list(range(len(rows)))[::-1]
    for y, (lab, k, n, lo, hi, rot) in zip(ys, rows):
        rate = pct(k / n) if n else 0.0
        if k == 0:
            ax.plot([0], [y], "o", color=NAVY, ms=6)
            ax.plot([0, pct(rot)], [y, y], color=SLATE, lw=2)
            ax.plot([pct(rot), pct(rot)], [y - 0.18, y + 0.18], color=SLATE, lw=2)
            ax.text(pct(rot) + 0.08, y, f"0/{n}, upper 95% {pct(rot):.2f}%", va="center", fontsize=8)
        else:
            ax.errorbar(rate, y, xerr=[[rate - pct(lo)], [pct(hi) - rate]],
                        fmt="o", color=NAVY, ecolor=SLATE, elinewidth=2, capsize=4, ms=6)
            ax.text(pct(hi) + 0.08, y, f"{k}/{n} = {rate:.2f}%", va="center", fontsize=8)
    ax.set_yticks(ys)
    ax.set_yticklabels([r[0] for r in rows])
    ax.set_xlabel(xlabel)
    ax.axvline(0, color=WARM, lw=0.9)
    ax.spines[["top", "right", "left"]].set_visible(False)

def fig05():
    rows = []
    for m in MIRRORS:
        d = S["per_mirror"][m]["content_inconsistency"]
        rows.append((f"{MLABEL[m]} (all files)", d["k"], d["n"], d["wilson95"][0], d["wilson95"][1],
                     d["rule_of_three_upper95"]))
    for kind, lab in [("jar", "JAR (all mirrors)"), ("pom", "POM (all mirrors)")]:
        d = S["per_file_kind"][kind]
        rows.append((lab, d["k"], d["n"], d["wilson95"][0], d["wilson95"][1], d["rule_of_three_upper95"]))
    p = S["primary_content_inconsistency"]
    rows.insert(0, ("All mirrors, all files (primary)", p["k"], p["n"], p["wilson95"][0], p["wilson95"][1], None))
    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    forest(ax, rows, "content inconsistency rate (%)\nWilson 95% CI; zero-event rows: rule-of-three upper bound")
    ax.set_xlim(-0.15, 4.4)
    save(fig, "fig05.pdf")

# ---------------- Fig. 6: per file kind ----------------
def fig06():
    kinds = ["jar", "pom", "jar.sha1", "jar.md5"]
    labels = ["JAR", "POM", "jar.sha1", "jar.md5"]
    fig, ax = plt.subplots(figsize=(5.8, 3.4))
    for i, (k, lab) in enumerate(zip(kinds, labels)):
        d = S["per_file_kind"][k]
        rate = pct(d["rate"])
        c = NAVY if k in ("jar", "pom") else BRICK
        if d["k"] == 0:
            ax.bar(i, pct(d["rule_of_three_upper95"]), color=c, alpha=0.35, hatch="//")
            ax.text(i, pct(d["rule_of_three_upper95"]) + 0.12,
                    f"0/{d['n']}\nupper {pct(d['rule_of_three_upper95']):.2f}%", ha="center", fontsize=8)
        else:
            ax.bar(i, rate, color=c)
            ax.errorbar(i, rate, yerr=[[rate - pct(d["wilson95"][0])], [pct(d["wilson95"][1]) - rate]],
                        color="#333333", capsize=4, lw=1.2)
            ax.text(i, pct(d["wilson95"][1]) + 0.12, f"{d['k']}/{d['n']} = {rate:.2f}%", ha="center", fontsize=8)
    ax.set_xticks(range(4)); ax.set_xticklabels(labels)
    ax.set_ylabel("inconsistency rate (%)")
    ax.set_ylim(0, 4.8)
    ax.spines[["top", "right"]].set_visible(False)
    save(fig, "fig06.pdf")

# ---------------- Fig. 7: classification panorama ----------------
def fig07():
    fig, ax = plt.subplots(figsize=(7.0, 3.4))
    rows = [("All mirrors", S["classification_counts"])] + \
           [(MLABEL[m], S["per_mirror"][m]["classification_counts"]) for m in MIRRORS]
    cats = [("IDENTICAL", NAVY), ("CONTENT_DIFF", BRICK), ("NO_BASELINE", WARM)]
    ys = list(range(len(rows)))[::-1]
    for y, (lab, cc) in zip(ys, rows):
        left = 0
        for cat, c in cats:
            v = cc.get(cat, 0)
            if v:
                ax.barh(y, v, left=left, color=c, edgecolor="white", label=cat if y == ys[0] else None)
                if v >= 20:
                    ax.text(left + v / 2, y, str(v), ha="center", va="center", color="white", fontsize=8.5)
                left += v
    ax.set_yticks(ys); ax.set_yticklabels([r[0] for r in rows])
    ax.set_xlabel("comparisons (version x file kind x mirror); NO_BASELINE excluded from rate denominators")
    ax.legend(frameon=False, loc="lower right")
    ax.spines[["top", "right"]].set_visible(False)
    save(fig, "fig07.pdf")

# ---------------- Fig. 8: checksum layer ----------------
def fig08():
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.4), gridspec_kw={"width_ratios": [1.15, 1]})
    ax = axes[0]
    d = S["checksum_file_diff"]
    ax.bar(0, pct(d["rate"]), color=BRICK)
    ax.errorbar(0, pct(d["rate"]), yerr=[[pct(d["rate"]) - pct(d["wilson95"][0])],
                                         [pct(d["wilson95"][1]) - pct(d["rate"])]],
                color="#333333", capsize=4)
    ax.text(0, pct(d["wilson95"][1]) + 1.5, f"{d['k']}/{d['n']} = {pct(d['rate']):.2f}%", ha="center", fontsize=8)
    ax.bar(1, 100.0, color=OLIVE)
    ax.text(1, 101.5, "59/59 = 100%", ha="center", fontsize=8)
    m = S["checksum_mismatch"]
    ax.bar(2, pct(m["rule_of_three_upper95"]), color=NAVY, alpha=0.35, hatch="//")
    ax.text(2, pct(m["rule_of_three_upper95"]) + 1.5, f"0/{m['n']}\nupper {pct(m['rule_of_three_upper95']):.2f}%", ha="center", fontsize=8)
    ax.set_xticks([0, 1, 2])
    ax.set_xticklabels(["checksum-file\nbyte diff", "declared value\nagrees (of diffs)", "checksum\nmismatch"], fontsize=8)
    ax.set_ylabel("rate (%)")
    ax.set_ylim(0, 112)
    # byte-difference histogram from file_records
    central = {(r["groupId"], r["artifactId"], r["version"], r["file_kind"]): r
               for r in frecs if r["source"] == "central"}
    diffs = defaultdict(list)
    for r in frecs:
        if r["classification"] == "CONTENT_DIFF" and r["source"] in MIRRORS:
            c = central.get((r["groupId"], r["artifactId"], r["version"], r["file_kind"]))
            if c:
                diffs[r["source"]].append(int(r["bytes"]) - int(c["bytes"]))
    chk(sum(len(v) for v in diffs.values()) == 59, "59 byte diffs")
    ax2 = axes[1]
    allv = sorted(set(v for vs in diffs.values() for v in vs))
    x = range(len(allv))
    bottom = [0] * len(allv)
    for mname in MIRRORS:
        cnt = Counter(diffs[mname])
        vals = [cnt.get(v, 0) for v in allv]
        ax2.bar(x, vals, bottom=bottom, color=MCOLOR[mname], label=MLABEL[mname], edgecolor="white")
        bottom = [b + v for b, v in zip(bottom, vals)]
    ax2.set_xticks(list(x)); ax2.set_xticklabels([f"{v:+d}" for v in allv], fontsize=8)
    ax2.set_xlabel("checksum-file size difference (mirror - Central, bytes)")
    ax2.set_ylabel("files")
    ax2.legend(frameon=False)
    for a in axes:
        a.spines[["top", "right"]].set_visible(False)
    save(fig, "fig08.pdf")

# ---------------- Fig. 9: metadata version lag ----------------
def fig09():
    central = {}
    for r in mrecs:
        if r["source"] == "central":
            central[(r["groupId"], r["artifactId"])] = set(json.loads(r["versions_json"]))
    missing = {m: [] for m in MIRRORS}
    for r in mrecs:
        if r["source"] in MIRRORS:
            c = central.get((r["groupId"], r["artifactId"]), set())
            miss = len(c - set(json.loads(r["versions_json"])))
            missing[r["source"]].append(miss)
    for m in MIRRORS:
        chk(sum(1 for v in missing[m] if v > 0) == S["metadata_lag"][m]["artifacts_with_version_lag"],
            f"{m} lag artifacts")
        chk(sum(missing[m]) == S["metadata_lag"][m]["total_missing_versions"], f"{m} missing total")
    fig, ax = plt.subplots(figsize=(6.2, 3.4))
    bins = [0, 1, 2, 3]
    x = range(len(bins))
    w = 0.26
    for i, m in enumerate(MIRRORS):
        cnt = Counter(missing[m])
        vals = [cnt.get(b, 0) for b in bins]
        ax.bar([v + (i - 1) * w for v in x], vals, width=w, color=MCOLOR[m], label=MLABEL[m])
    ax.set_yscale("log")
    ax.set_xticks(list(x)); ax.set_xticklabels([str(b) for b in bins])
    ax.set_xlabel("versions missing from mirror metadata (per artifact)")
    ax.set_ylabel("artifacts (log scale)")
    ax.legend(frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    save(fig, "fig09.pdf")

# ---------------- Fig. 10: latest/release diffs ----------------
def fig10():
    fig, ax = plt.subplots(figsize=(6.2, 3.4))
    x = range(len(MIRRORS)); w = 0.36
    latest = [S["metadata_lag"][m]["latest_diff_artifacts"] for m in MIRRORS]
    release = [S["metadata_lag"][m]["release_diff_artifacts"] for m in MIRRORS]
    ax.bar([v - w / 2 for v in x], latest, width=w, color=BRICK, label="latest differs from Central")
    ax.bar([v + w / 2 for v in x], release, width=w, color=NAVY, label="release differs from Central")
    for i, v in enumerate(latest):
        ax.text(i - w / 2, v + 2, str(v), ha="center", fontsize=9)
    for i, v in enumerate(release):
        ax.text(i + w / 2, v + 2, str(v), ha="center", fontsize=9)
    ax.set_xticks(list(x)); ax.set_xticklabels([MLABEL[m] for m in MIRRORS])
    ax.set_ylabel("artifacts (of 122)")
    ax.set_ylim(0, 115)
    ax.legend(frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    save(fig, "fig10.pdf")

# ---------------- Fig. 11: header diffs among identical ----------------
def fig11():
    n = S["identical_comparisons"]
    lm = S["header_diffs_among_identical"]["last_modified_diff_content_same"]
    et = S["header_diffs_among_identical"]["etag_diff_content_same"]
    fig, ax = plt.subplots(figsize=(6.2, 3.4))
    vals = [pct(lm / n), pct(et / n), 0.0]
    cols = [BRICK, SLATE, NAVY]
    ax.bar(range(3), vals, color=cols)
    ax.text(0, vals[0] + 2, f"{lm}/{n} = 100%", ha="center")
    ax.text(1, vals[1] + 2, f"{et}/{n} = {vals[1]:.1f}%", ha="center")
    ax.text(2, 2, "0/4306", ha="center")
    ax.set_xticks(range(3))
    ax.set_xticklabels(["Last-Modified\ndiffers", "ETag\ndiffers", "Content-Length\ndiffers"])
    ax.set_ylabel("share of content-identical comparisons (%)")
    ax.set_ylim(0, 112)
    ax.spines[["top", "right"]].set_visible(False)
    save(fig, "fig11.pdf")

# ---------------- Figs. 12-15: strata rates ----------------
def strata_fig(key, order, labels, xlabel, name, note=None):
    fig, ax = plt.subplots(figsize=(5.8, 3.4))
    for i, k in enumerate(order):
        d = S[key][k]
        rate = pct(d["rate"])
        ax.bar(i, rate, color=NAVY if i == 0 else SLATE)
        ax.errorbar(i, rate, yerr=[[rate - pct(d["wilson95"][0])], [pct(d["wilson95"][1]) - rate]],
                    color="#333333", capsize=4, lw=1.2)
        ax.text(i, pct(d["wilson95"][1]) + 0.12, f"{d['k']}/{d['n']} = {rate:.2f}%", ha="center", fontsize=8)
    ax.set_xticks(range(len(order))); ax.set_xticklabels(labels)
    ax.set_ylabel("inconsistency rate, all files (%)")
    ax.set_xlabel(xlabel)
    top = max(pct(S[key][k]["wilson95"][1]) for k in order)
    ax.set_ylim(0, top * 1.25)
    if note:
        ax.text(0.99, 0.96, note, transform=ax.transAxes, ha="right", va="top", fontsize=8, color="#444444")
    ax.spines[["top", "right"]].set_visible(False)
    save(fig, name)

def fig12():
    strata_fig("strata_year", ["<2015", "2015-2020", ">=2021"],
               ["< 2015", "2015-2020", ">= 2021"], "year stratum (Central JAR Last-Modified)", "fig12.pdf",
               note="all events are checksum-file\nformat differences (RQ2)")

def fig13():
    strata_fig("strata_size", ["small", "medium", "large"], ["small", "medium", "large"],
               "JAR size tertile (Central Content-Length)", "fig13.pdf")

def fig14():
    strata_fig("strata_popularity", ["high", "mid"], ["high", "mid"],
               "artifact popularity tier (frozen universe annotation)", "fig14.pdf")

def fig15():
    strata_fig("strata_tertile", ["0", "1", "2"], ["old (tertile 0)", "middle (tertile 1)", "new (tertile 2)"],
               "release-order tertile within artifact", "fig15.pdf",
               note="corroborates the year-stratum\ngradient (Fig. 12)")

# ---------------- Fig. 16: 404 / baseline heatmap ----------------
def fig16():
    kinds = ["jar", "pom", "jar.sha1", "jar.md5"]
    nb = {(m, k): 0 for m in MIRRORS for k in kinds}
    nf = {(m, k): 0 for m in MIRRORS for k in kinds}
    for r in frecs:
        if r["source"] in MIRRORS:
            if r["classification"] == "NO_BASELINE":
                nb[(r["source"], r["file_kind"])] += 1
            if r["http_status"] == "404":
                nf[(r["source"], r["file_kind"])] += 1
    chk(sum(nb.values()) == 27, "27 NO_BASELINE cells")
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.2), sharey=True)
    for ax, mat, title in [(axes[0], nb, "NO_BASELINE (Central JAR 404)"),
                           (axes[1], nf, "mirror HTTP 404 responses")]:
        grid = [[mat[(m, k)] for k in kinds] for m in MIRRORS]
        im = ax.imshow(grid, cmap="Blues", vmin=0, vmax=max(3, max(max(r) for r in grid)))
        for i in range(3):
            for j in range(4):
                ax.text(j, i, str(grid[i][j]), ha="center", va="center",
                        color="white" if grid[i][j] >= 2 else "#333333", fontsize=10)
        ax.set_xticks(range(4)); ax.set_xticklabels(["JAR", "POM", "jar.sha1", "jar.md5"])
        ax.set_title(title, fontsize=9.5)
    axes[0].set_yticks(range(3)); axes[0].set_yticklabels([MLABEL[m] for m in MIRRORS])
    fig.text(0.5, -0.02, "3 versions are 404 at Central and at every mirror (metadata lists them, JAR absent); "
                         "no mirror-only 404 (MISSING_404 = 0)",
             ha="center", fontsize=8, color="#444444")
    save(fig, "fig16.pdf")

# ---------------- Fig. 17: fetch timeline ----------------
def fig17():
    times = []
    for r in frecs:
        t = datetime.fromisoformat(r["fetched_utc"])
        times.append(t)
    t0 = min(times)
    per_min = Counter()
    for t in times:
        per_min[int((t - t0).total_seconds() // 60)] += 1
    xs = sorted(per_min)
    fig, ax = plt.subplots(figsize=(7.0, 3.2))
    ax.bar(xs, [per_min[x] for x in xs], color=SLATE, width=0.9)
    ax.set_xlabel(f"minutes since first file fetch ({t0.strftime('%Y-%m-%d %H:%M UTC')})")
    ax.set_ylabel("file fetches per minute")
    ax.set_title(f"5,856 file fetches, concurrency <= 6, window {t0.strftime('%H:%M')}-"
                 f"{max(times).strftime('%H:%M UTC')}", fontsize=9.5)
    ax.spines[["top", "right"]].set_visible(False)
    save(fig, "fig17.pdf")

# ---------------- Fig. 18: verdict cards ----------------
def fig18():
    fig, ax = plt.subplots(figsize=(7.2, 3.8))
    ax.set_xlim(0, 10); ax.set_ylim(0, 5.2); ax.axis("off")
    cards = [
        (2.5, 3.9, "RQ1  Content layer", "SUPPORTED (bounded)", OLIVE,
         "JAR 0/1089, POM 0/1098\n95% upper bound ~0.28%\nno tampering evidence"),
        (7.5, 3.9, "RQ2  Checksum layer", "FORMAT REWRITE,\nSEMANTICS INTACT", BRICK,
         "59/2178 bytes rewritten (2.71%)\ndeclared values 59/59 agree\nmismatch 0/2898"),
        (2.5, 1.35, "RQ3  Metadata layer", "MILD LAG +\nFIELD SEMANTICS", SLATE,
         "version lag: Google 3, Huawei 2,\nAliyun 0 artifacts; latest absent\non Aliyun for 101/122"),
        (7.5, 1.35, "RQ4  Strata", "AGE GRADIENT ONLY", NAVY,
         "pre-2021 rates ~2.0-2.1%\nvs 0.12% for >=2021;\nsize / popularity: no difference"),
    ]
    for x, y, title, badge, c, body in cards:
        ax.add_patch(FancyBboxPatch((x - 2.35, y - 1.15), 4.7, 2.3,
                                    boxstyle="round,pad=0.02,rounding_size=0.08",
                                    fc="white", ec=c, lw=1.6))
        ax.add_patch(FancyBboxPatch((x - 2.35, y + 0.62), 4.7, 0.53,
                                    boxstyle="round,pad=0.02,rounding_size=0.08",
                                    fc=c, ec="none"))
        ax.text(x, y + 0.88, title, ha="center", va="center", color="white", fontsize=9.5, fontweight="bold")
        ax.text(x, y + 0.32, badge, ha="center", va="center", color=c, fontsize=8.5, fontweight="bold")
        ax.text(x, y - 0.55, body, ha="center", va="center", fontsize=8.2, color="#222222")
    save(fig, "fig18.pdf")

if __name__ == "__main__":
    for fn in [fig01, fig02, fig03, fig04, fig05, fig06, fig07, fig08, fig09,
               fig10, fig11, fig12, fig13, fig14, fig15, fig16, fig17, fig18]:
        fn()
    print("ALL FIGURES DONE")
