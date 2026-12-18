#!/usr/bin/env python3
"""JSS mirror-consistency analysis: compute frozen summary statistics from records.

Reads data/file_records.csv + data/metadata_records.csv + data/sample_list.csv and
writes data/summary.json. All numbers in PHASE1_REPORT.md come from this output.
"""
import csv, json, math, sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

def wilson(k, n, z=1.959964):
    if n == 0:
        return [None, None]
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [max(0.0, c - h), min(1.0, c + h)]

def rate_block(k, n):
    return {"k": k, "n": n, "rate": (k / n if n else None),
            "wilson95": wilson(k, n),
            "rule_of_three_upper95": (3.0 / n if (n and k == 0) else None)}

def parse_lm(s):
    try:
        return datetime.strptime(s, "%a, %d %b %Y %H:%M:%S %Z")
    except Exception:
        return None

def year_stratum(dt):
    if dt is None:
        return "unknown"
    return "<2015" if dt.year < 2015 else ("2015-2020" if dt.year <= 2020 else ">=2021")

def main():
    data_dir = Path(sys.argv[1] if len(sys.argv) > 1 else "data")
    sample = {(r["groupId"], r["artifactId"], r["version"]): r
              for r in csv.DictReader(open(data_dir / "sample_list.csv"))}
    files = list(csv.DictReader(open(data_dir / "file_records.csv")))
    metas = list(csv.DictReader(open(data_dir / "metadata_records.csv")))

    central = {(r["groupId"], r["artifactId"], r["version"], r["file_kind"]): r
               for r in files if r["source"] == "central"}
    # year + size strata from central jar record
    jar_sizes = []
    ver_year, ver_size = {}, {}
    for (g, a, v), srow in sample.items():
        cj = central.get((g, a, v, "jar"), {})
        ver_year[(g, a, v)] = year_stratum(parse_lm(cj.get("last_modified", "")))
        try:
            jar_sizes.append(int(cj["bytes"]))
        except Exception:
            pass
    jar_sizes.sort()
    def size_stratum(nbytes):
        if not jar_sizes or nbytes is None:
            return "unknown"
        lo = jar_sizes[len(jar_sizes) // 3]; hi = jar_sizes[2 * len(jar_sizes) // 3]
        return "small" if nbytes <= lo else ("medium" if nbytes <= hi else "large")
    for (g, a, v) in sample:
        cj = central.get((g, a, v, "jar"), {})
        try:
            ver_size[(g, a, v)] = size_stratum(int(cj["bytes"]))
        except Exception:
            ver_size[(g, a, v)] = "unknown"

    mirrors = ["google", "aliyun", "huawei"]
    comp = [r for r in files if r["source"] in mirrors]
    # A comparison is only valid when both sides completed hashing (non-empty sha256).
    # Rows with an empty sha256 are incomplete downloads (deadline), not content diffs.
    def valid(r):
        c = central.get((r["groupId"], r["artifactId"], r["version"], r["file_kind"]), {})
        return bool(r["sha256"]) and bool(c.get("sha256"))
    incomplete = [r for r in comp if r["classification"] in ("IDENTICAL", "CONTENT_DIFF") and not valid(r)]
    comparable = [r for r in comp if r["classification"] in ("IDENTICAL", "CONTENT_DIFF") and valid(r)]
    summary = {}
    summary["sample_versions"] = len(sample)
    summary["central_jar_ok_versions"] = sum(
        1 for (g, a, v) in sample
        if central.get((g, a, v, "jar"), {}).get("http_status") == "200")
    summary["file_records_total"] = len(files)
    summary["classification_counts"] = dict(Counter(r["classification"] for r in comp))
    summary["incomplete_downloads_excluded"] = len(incomplete)
    summary["incomplete_rows"] = [
        {k: r[k] for k in ("groupId", "artifactId", "version", "file_kind", "source", "bytes", "error")}
        for r in incomplete]
    # checksum-file diffs: do the declared values agree despite byte differences?
    declared_agree = declared_disagree = 0
    for r in comparable:
        if r["file_kind"] in ("jar.sha1", "jar.md5") and r["classification"] == "CONTENT_DIFF":
            c = central[(r["groupId"], r["artifactId"], r["version"], r["file_kind"])]
            if (r.get("declared_checksum") or "") == (c.get("declared_checksum") or ""):
                declared_agree += 1
            else:
                declared_disagree += 1
    summary["checksum_file_diff_declared_agree"] = declared_agree
    summary["checksum_file_diff_declared_disagree"] = declared_disagree
    summary["primary_content_inconsistency"] = rate_block(
        sum(1 for r in comparable if r["classification"] == "CONTENT_DIFF"), len(comparable))
    summary["confirmed_content_diff"] = sum(
        1 for r in comparable if r.get("recheck_classification") == "CONFIRMED_DIFF")
    jar_comp = [r for r in comparable if r["file_kind"] == "jar"]
    summary["jar_content_inconsistency"] = rate_block(
        sum(1 for r in jar_comp if r["classification"] == "CONTENT_DIFF"), len(jar_comp))
    summary["jar_confirmed_diff"] = sum(
        1 for r in jar_comp if r.get("recheck_classification") == "CONFIRMED_DIFF")
    pom_comp = [r for r in comparable if r["file_kind"] == "pom"]
    summary["pom_content_inconsistency"] = rate_block(
        sum(1 for r in pom_comp if r["classification"] == "CONTENT_DIFF"), len(pom_comp))
    summary["per_mirror"] = {}
    for m in mirrors:
        sub = [r for r in comparable if r["source"] == m]
        summary["per_mirror"][m] = {
            "content_inconsistency": rate_block(
                sum(1 for r in sub if r["classification"] == "CONTENT_DIFF"), len(sub)),
            "classification_counts": dict(Counter(r["classification"] for r in comp if r["source"] == m)),
        }
    summary["per_file_kind"] = {}
    for kind in ["jar", "pom", "jar.sha1", "jar.md5"]:
        sub = [r for r in comparable if r["file_kind"] == kind]
        summary["per_file_kind"][kind] = rate_block(
            sum(1 for r in sub if r["classification"] == "CONTENT_DIFF"), len(sub))

    # checksum semantics: checksum-file diff + checksum mismatch (computed vs declared)
    def declared_value(rec):
        # checksum files are tiny; their sha256 identity already compared via CONTENT_DIFF.
        # Mismatch uses central's declared value recovered from file_records of checksum kinds:
        return None
    # checksum mismatch: compare jar sha1/md5 computed at a source vs that source's checksum file.
    # The checksum file body itself was not stored; mismatch is detected via central cross-check:
    # a source jar whose computed sha1 equals central jar sha1 but whose sha1-file differs from
    # central sha1-file implies checksum-file inconsistency. Direct mismatch count uses the
    # retained diff bodies when present; here we count checksum-file CONTENT_DIFF as the proxy
    # and flag it explicitly in the report.
    summary["checksum_file_diff"] = rate_block(
        sum(1 for r in comparable if r["file_kind"] in ("jar.sha1", "jar.md5")
            and r["classification"] == "CONTENT_DIFF"),
        sum(1 for r in comparable if r["file_kind"] in ("jar.sha1", "jar.md5")))
    # direct checksum mismatch: source jar computed sha1/md5 vs same-source declared value
    by_key = {(r["groupId"], r["artifactId"], r["version"], r["file_kind"], r["source"]): r for r in files}
    mm_k = mm_n = 0; mm_rows = []
    for (g, a, v) in sample:
        for s in ["central"] + mirrors:
            jar = by_key.get((g, a, v, "jar", s), {})
            if jar.get("http_status") != "200":
                continue
            for kind, field in (("jar.sha1", "sha1"), ("jar.md5", "md5")):
                cf = by_key.get((g, a, v, kind, s), {})
                declared = (cf.get("declared_checksum") or "").strip().lower()
                if cf.get("http_status") == "200" and declared and jar[field]:
                    mm_n += 1
                    if declared != jar[field].lower():
                        mm_k += 1
                        mm_rows.append({"groupId": g, "artifactId": a, "version": v,
                                        "source": s, "kind": kind, "declared": declared,
                                        "computed": jar[field]})
    summary["checksum_mismatch"] = rate_block(mm_k, mm_n)
    summary["checksum_mismatch_rows"] = mm_rows[:200]

    # header differences among IDENTICAL files
    hdr = Counter()
    for r in comparable:
        if r["classification"] != "IDENTICAL":
            continue
        c = central[(r["groupId"], r["artifactId"], r["version"], r["file_kind"])]
        if (r["etag"] or "") != (c["etag"] or ""):
            hdr["etag_diff_content_same"] += 1
        if (r["last_modified"] or "") != (c["last_modified"] or ""):
            hdr["last_modified_diff_content_same"] += 1
        if (r["content_length_hdr"] or "") != (c["content_length_hdr"] or ""):
            hdr["content_length_hdr_diff_content_same"] += 1
    summary["header_diffs_among_identical"] = dict(hdr)
    summary["identical_comparisons"] = sum(1 for r in comparable if r["classification"] == "IDENTICAL")

    # strata
    def stratum_block(keyfn):
        groups = defaultdict(lambda: [0, 0])
        for r in comparable:
            k = keyfn(r)
            groups[k][1] += 1
            if r["classification"] == "CONTENT_DIFF":
                groups[k][0] += 1
        return {k: rate_block(v[0], v[1]) for k, v in sorted(groups.items())}
    summary["strata_year"] = stratum_block(lambda r: ver_year[(r["groupId"], r["artifactId"], r["version"])])
    summary["strata_size"] = stratum_block(lambda r: ver_size[(r["groupId"], r["artifactId"], r["version"])])
    summary["strata_popularity"] = stratum_block(
        lambda r: sample[(r["groupId"], r["artifactId"], r["version"])]["popularity_tier"])
    summary["strata_tertile"] = stratum_block(
        lambda r: sample[(r["groupId"], r["artifactId"], r["version"])]["tertile"])
    summary["year_stratum_version_counts"] = dict(Counter(ver_year.values()))
    summary["size_stratum_version_counts"] = dict(Counter(ver_size.values()))

    # metadata lag
    meta_by = {(m["groupId"], m["artifactId"], m["source"]): m for m in metas}
    lag = {}
    for m in mirrors:
        lag_counts, latest_diff, release_diff, missing_meta = [], 0, 0, 0
        for (g, a) in {(k[0], k[1]) for k in sample}:
            c = meta_by.get((g, a, "central")); x = meta_by.get((g, a, m))
            if not c or c["http_status"] != "200":
                continue
            if not x or x["http_status"] != "200":
                missing_meta += 1; continue
            cv = set(json.loads(c["versions_json"] or "[]"))
            xv = set(json.loads(x["versions_json"] or "[]"))
            lag_counts.append(len(cv - xv))
            if c["latest"] != x["latest"]:
                latest_diff += 1
            if c["release"] != x["release"]:
                release_diff += 1
        lag[m] = {"artifacts_compared": len(lag_counts),
                  "artifacts_with_version_lag": sum(1 for n in lag_counts if n > 0),
                  "total_missing_versions": sum(lag_counts),
                  "max_missing_versions": max(lag_counts) if lag_counts else 0,
                  "latest_diff_artifacts": latest_diff,
                  "release_diff_artifacts": release_diff,
                  "metadata_missing_or_error": missing_meta}
    summary["metadata_lag"] = lag

    # checksum mismatch direct check: central jar sha1 vs central sha1-file identity is
    # verified by comparing computed sha1 of central jar with sha1 declared in the
    # sha1 file body. Bodies were discarded except diffs, so we verify via the sha256
    # identity chain: if a mirror jar is IDENTICAL to central jar and its sha1 file is
    # IDENTICAL to central sha1 file, mismatch status equals central's. Central self-
    # consistency is checked in download phase via retained diffs only; report as
    # "not directly measurable from stored records" unless diffs exist.
    summary["content_diff_rows"] = [
        {k: r[k] for k in ("groupId", "artifactId", "version", "file_kind", "source",
                           "bytes", "sha256", "recheck_classification", "size_diff", "url")}
        for r in comparable if r["classification"] == "CONTENT_DIFF"]
    summary["missing_404_rows"] = [
        {k: r[k] for k in ("groupId", "artifactId", "version", "file_kind", "source", "url")}
        for r in comp if r["classification"] == "MISSING_404"][:200]
    summary["baseline_fail_versions"] = [
        {"groupId": g, "artifactId": a, "version": v,
         "jar_status": central.get((g, a, v, "jar"), {}).get("http_status", "")}
        for (g, a, v) in sample
        if central.get((g, a, v, "jar"), {}).get("http_status") != "200"]

    (data_dir / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False))
    print(json.dumps({k: summary[k] for k in
                      ("sample_versions", "central_jar_ok_versions", "primary_content_inconsistency",
                       "confirmed_content_diff", "checksum_file_diff")}, indent=2))
    print("ANALYZE_DONE")

if __name__ == "__main__":
    main()
