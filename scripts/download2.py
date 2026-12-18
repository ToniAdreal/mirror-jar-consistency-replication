#!/usr/bin/env python3
"""JSS mirror-consistency measurement v2 (engineering revision of download.py).

Same sample, sources, file kinds, classification and recheck rules as v1
(EXPERIMENT_CONTRACT.md). Engineering changes only: per-thread persistent
HTTPS connections (keep-alive) to cut handshake latency at the same
concurrency cap of 6, a 120 s per-file deadline, and incremental JSONL
checkpointing so an interrupted run resumes instead of restarting.
Metadata records from v1 (already complete: 488) are reused if present in
data/metadata_records.csv; otherwise they are re-fetched.
"""
import csv, hashlib, http.client, json, ssl, sys, threading, time
import urllib.parse
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

UA = "JSS-mirror-consistency-study/1.0 (academic measurement; contact: toniadreal11@gmail.com)"
SOURCES = {
    "central": "repo.maven.apache.org",
    "google": "maven-central.storage-download.googleapis.com",
    "aliyun": "maven.aliyun.com",
    "huawei": "repo.huaweicloud.com",
}
BASE_PATH = {"central": "/maven2", "google": "/maven2",
             "aliyun": "/repository/public", "huawei": "/repository/maven"}
FILE_KINDS = ["jar", "pom", "jar.sha1", "jar.md5"]
DEADLINE_S = 120

_local = threading.local()
def conn_for(host):
    conns = getattr(_local, "conns", None)
    if conns is None:
        conns = {}; _local.conns = conns
    c = conns.get(host)
    if c is None:
        c = http.client.HTTPSConnection(host, timeout=30,
                                        context=ssl.create_default_context())
        conns[host] = c
    return c

def drop_conn(host):
    conns = getattr(_local, "conns", {})
    c = conns.pop(host, None)
    if c:
        try: c.close()
        except Exception: pass

def fetch(host, path, keep_body=False):
    url = f"https://{host}{path}"
    rec = {"url": url, "fetched_utc": datetime.now(timezone.utc).isoformat(),
           "http_status": None, "content_length_hdr": "", "etag": "", "last_modified": "",
           "bytes": 0, "sha256": "", "sha1": "", "md5": "", "error": "", "body": None}
    for attempt in range(2):
        start = time.time()
        try:
            c = conn_for(host)
            c.request("GET", path, headers={"User-Agent": UA, "Accept-Encoding": "identity"})
            r = c.getresponse()
            rec["http_status"] = r.status
            rec["content_length_hdr"] = r.getheader("Content-Length") or ""
            rec["etag"] = r.getheader("ETag") or ""
            rec["last_modified"] = r.getheader("Last-Modified") or ""
            h256, h1, hm = hashlib.sha256(), hashlib.sha1(), hashlib.md5()
            chunks = []
            while True:
                if time.time() - start > DEADLINE_S:
                    raise TimeoutError(f"deadline {DEADLINE_S}s exceeded")
                chunk = r.read(1 << 16)
                if not chunk:
                    break
                h256.update(chunk); h1.update(chunk); hm.update(chunk)
                rec["bytes"] += len(chunk)
                if keep_body:
                    chunks.append(chunk)
            rec["sha256"], rec["sha1"], rec["md5"] = h256.hexdigest(), h1.hexdigest(), hm.hexdigest()
            if keep_body:
                rec["body"] = b"".join(chunks)
            if r.status == 404:
                return rec
            if r.status != 200:
                rec["error"] = f"HTTP {r.status}"
                if attempt == 0:
                    time.sleep(5); continue
            return rec
        except Exception as e:
            rec["error"] = repr(e)
            drop_conn(host)
            if attempt == 0:
                time.sleep(5)
    return rec

def rel_path(g, a, v, kind):
    base = f"{g.replace('.','/')}/{a}/{v}/{a}-{v}"
    return base + (".jar" if kind == "jar" else ".pom" if kind == "pom" else ".jar." + kind.split(".")[1])

def fetch_metadata_record(g, a, source):
    host = SOURCES[source]
    path = f"{BASE_PATH[source]}/{g.replace('.','/')}/{a}/maven-metadata.xml"
    rec = fetch(host, path, keep_body=True)
    out = {"groupId": g, "artifactId": a, "source": source, "http_status": rec["http_status"],
           "fetched_utc": rec["fetched_utc"], "bytes": rec["bytes"], "sha256": rec["sha256"],
           "etag": rec["etag"], "last_modified": rec["last_modified"],
           "n_versions": "", "latest": "", "release": "", "last_updated": "", "versions_json": "",
           "error": rec["error"]}
    if rec["body"]:
        try:
            root = ET.fromstring(rec["body"])
            vs = [v.text.strip() for v in root.findall(".//versioning/versions/version") if v.text]
            out["n_versions"] = len(vs)
            out["latest"] = root.findtext(".//versioning/latest") or ""
            out["release"] = root.findtext(".//versioning/release") or ""
            out["last_updated"] = root.findtext(".//versioning/lastUpdated") or ""
            out["versions_json"] = json.dumps(vs)
        except Exception as e:
            out["error"] = (out["error"] + f" parse:{e!r}").strip()
    return out

def main():
    data_dir = Path(sys.argv[1] if len(sys.argv) > 1 else "data")
    diffs_dir = data_dir / "diffs"; diffs_dir.mkdir(parents=True, exist_ok=True)
    with open(data_dir / "sample_list.csv") as f:
        sample = list(csv.DictReader(f))
    print(f"sample versions: {len(sample)}", flush=True)

    meta_path = data_dir / "metadata_records.csv"
    if meta_path.exists():
        meta_rows = list(csv.DictReader(open(meta_path)))
        print(f"metadata reused: {len(meta_rows)}", flush=True)
    else:
        artifacts = sorted({(r["groupId"], r["artifactId"]) for r in sample})
        meta_rows = []
        with ThreadPoolExecutor(max_workers=6) as ex:
            futs = {ex.submit(fetch_metadata_record, g, a, s): (g, a, s)
                    for (g, a) in artifacts for s in SOURCES}
            for fut in as_completed(futs):
                meta_rows.append(fut.result())
        with open(meta_path, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(meta_rows[0].keys())); w.writeheader(); w.writerows(meta_rows)
        print(f"metadata records: {len(meta_rows)}", flush=True)

    ckpt = data_dir / "file_checkpoint.jsonl"
    results = {}
    if ckpt.exists():
        for line in open(ckpt):
            try:
                k, rec = json.loads(line)
                results[tuple(k)] = rec
            except Exception:
                pass
        print(f"checkpoint resumed: {len(results)}", flush=True)

    tasks = []
    for r in sample:
        for kind in FILE_KINDS:
            for s in SOURCES:
                key = (r["groupId"], r["artifactId"], r["version"], kind, s)
                if key not in results:
                    tasks.append((r, kind, s))
    print(f"files to fetch: {len(tasks)}", flush=True)
    ckpt_f = open(ckpt, "a")
    lock = threading.Lock()
    done = 0
    def job(r, kind, s):
        path = f"{BASE_PATH[s]}/{rel_path(r['groupId'], r['artifactId'], r['version'], kind)}"
        rec = fetch(SOURCES[s], path, keep_body=kind in ("jar.sha1", "jar.md5"))
        if rec.get("body") is not None:
            rec["body"] = rec["body"].decode("utf-8", "replace")
        return (r["groupId"], r["artifactId"], r["version"], kind, s), rec
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = {ex.submit(job, r, kind, s): (r, kind, s) for (r, kind, s) in tasks}
        for fut in as_completed(futs):
            key, rec = fut.result()
            results[key] = rec
            with lock:
                ckpt_f.write(json.dumps([list(key), rec]) + "\n"); ckpt_f.flush()
                done += 1
                if done % 200 == 0:
                    print(f"files fetched: {done}/{len(tasks)}", flush=True)
    ckpt_f.close()

    file_rows = []
    for (g, a, v, kind, s), rec in sorted(results.items()):
        cen = results.get((g, a, v, kind, "central"), {})
        row = {"groupId": g, "artifactId": a, "version": v, "file_kind": kind, "source": s,
               "http_status": rec["http_status"], "bytes": rec["bytes"], "sha256": rec["sha256"],
               "sha1": rec["sha1"], "md5": rec["md5"], "content_length_hdr": rec["content_length_hdr"],
               "etag": rec["etag"], "last_modified": rec["last_modified"],
               "fetched_utc": rec["fetched_utc"], "url": rec["url"], "error": rec["error"],
               "declared_checksum": ((rec.get("body") or "").split()[0].lower()
                                     if (rec.get("body") or "").split() else ""),
               "classification": "", "size_diff": "", "recheck_sha256": "", "recheck_classification": ""}
        if s == "central":
            row["classification"] = "BASELINE" if rec["http_status"] == 200 else "BASELINE_FAIL"
        elif cen.get("http_status") != 200:
            row["classification"] = "NO_BASELINE"
        elif rec["http_status"] == 404:
            row["classification"] = "MISSING_404"
        elif rec["http_status"] != 200:
            row["classification"] = "HTTP_ERROR"
        elif rec["sha256"] == cen["sha256"]:
            row["classification"] = "IDENTICAL"
        else:
            row["classification"] = "CONTENT_DIFF"
            row["size_diff"] = "1" if rec["bytes"] != cen["bytes"] else "0"
            recheck = fetch(SOURCES[s], f"{BASE_PATH[s]}/{rel_path(g, a, v, kind)}", keep_body=True)
            cen_recheck = fetch(SOURCES["central"], f"{BASE_PATH['central']}/{rel_path(g, a, v, kind)}", keep_body=True)
            row["recheck_sha256"] = recheck["sha256"]
            confirmed = (recheck["http_status"] == 200 and cen_recheck["http_status"] == 200
                         and recheck["sha256"] != cen_recheck["sha256"])
            row["recheck_classification"] = "CONFIRMED_DIFF" if confirmed else "NOT_CONFIRMED"
            tag = f"{g}__{a}__{v}__{kind}".replace("/", "_")
            if recheck["body"]:
                (diffs_dir / f"{tag}__{s}.bin").write_bytes(recheck["body"])
            if cen_recheck["body"]:
                (diffs_dir / f"{tag}__central.bin").write_bytes(cen_recheck["body"])
        file_rows.append(row)

    with open(data_dir / "file_records.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(file_rows[0].keys())); w.writeheader(); w.writerows(file_rows)
    print(f"file records: {len(file_rows)}", flush=True)
    print("DOWNLOAD_DONE", flush=True)

if __name__ == "__main__":
    main()
