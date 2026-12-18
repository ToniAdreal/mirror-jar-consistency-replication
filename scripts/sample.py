#!/usr/bin/env python3
"""JSS mirror-consistency sampling: build frozen sample list from Maven Central metadata.

Method (frozen in EXPERIMENT_CONTRACT.md): for each artifact in the frozen universe,
fetch maven-metadata.xml from Central, drop pre-release versions, split the remaining
release versions (metadata order = publication order) into 3 temporal tertiles and pick
1 version per tertile with a fixed seed. Reserve artifacts fill in (in listed order)
when an artifact fails or has <3 usable versions. Failures are logged, never silent.
"""
import csv, hashlib, json, random, re, sys, time, urllib.request, urllib.error
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

SEED = 20261218
CENTRAL = "https://repo.maven.apache.org/maven2"
UA = "JSS-mirror-consistency-study/1.0 (academic measurement; contact: toniadreal11@gmail.com)"
PRERELEASE = re.compile(r"(snapshot|alpha|beta|(?<![a-z])rc(?![a-z])|milestone|preview|dev)", re.I)

# (groupId, artifactId, popularity_tier) -- frozen universe, 120 artifacts
UNIVERSE = [
    ("org.apache.commons","commons-lang3","high"),("commons-io","commons-io","high"),
    ("org.apache.commons","commons-codec","high"),("org.apache.commons","commons-collections4","high"),
    ("org.apache.commons","commons-text","mid"),("org.apache.commons","commons-math3","mid"),
    ("commons-logging","commons-logging","high"),("commons-beanutils","commons-beanutils","mid"),
    ("org.apache.commons","commons-fileupload","mid"),("org.apache.commons","commons-validator","mid"),
    ("org.apache.commons","commons-cli","mid"),("org.apache.commons","commons-pool2","high"),
    ("org.apache.commons","commons-dbcp2","mid"),("org.apache.commons","commons-compress","high"),
    ("org.apache.commons","commons-csv","mid"),("org.apache.commons","commons-configuration2","mid"),
    ("commons-lang","commons-lang","mid"),("org.apache.commons","commons-email","mid"),
    ("com.google.guava","guava","high"),("com.google.code.gson","gson","high"),
    ("com.google.protobuf","protobuf-java","high"),("com.google.inject","guice","mid"),
    ("com.google.code.findbugs","jsr305","high"),("com.google.j2objc","j2objc-annotations","mid"),
    ("org.slf4j","slf4j-api","high"),("org.slf4j","slf4j-simple","mid"),
    ("ch.qos.logback","logback-classic","high"),("org.apache.logging.log4j","log4j-api","high"),
    ("org.apache.logging.log4j","log4j-core","high"),("log4j","log4j","mid"),
    ("junit","junit","high"),("org.junit.jupiter","junit-jupiter-api","high"),
    ("org.junit.jupiter","junit-jupiter-engine","high"),("org.testng","testng","mid"),
    ("org.mockito","mockito-core","high"),("org.assertj","assertj-core","high"),
    ("org.hamcrest","hamcrest","high"),("org.hamcrest","hamcrest-core","mid"),
    ("com.fasterxml.jackson.core","jackson-core","high"),("com.fasterxml.jackson.core","jackson-databind","high"),
    ("com.fasterxml.jackson.core","jackson-annotations","high"),("com.fasterxml.jackson.dataformat","jackson-dataformat-xml","mid"),
    ("com.fasterxml.jackson.dataformat","jackson-dataformat-yaml","mid"),
    ("org.springframework","spring-core","high"),("org.springframework","spring-beans","high"),
    ("org.springframework","spring-context","high"),("org.springframework","spring-web","high"),
    ("org.springframework","spring-webmvc","high"),("org.springframework","spring-jdbc","high"),
    ("org.springframework","spring-test","high"),("org.springframework.boot","spring-boot","high"),
    ("org.springframework.boot","spring-boot-autoconfigure","high"),
    ("org.hibernate","hibernate-core","high"),("org.hibernate.validator","hibernate-validator","high"),
    ("mysql","mysql-connector-java","high"),("com.mysql","mysql-connector-j","high"),
    ("org.postgresql","postgresql","high"),("com.h2database","h2","high"),
    ("org.xerial","sqlite-jdbc","mid"),("com.zaxxer","HikariCP","high"),
    ("org.apache.httpcomponents","httpclient","high"),("org.apache.httpcomponents","httpcore","high"),
    ("org.apache.httpcomponents.client5","httpclient5","mid"),("com.squareup.okhttp3","okhttp","high"),
    ("com.squareup.retrofit2","retrofit","mid"),
    ("io.netty","netty-all","high"),("io.netty","netty-common","high"),
    ("io.netty","netty-buffer","high"),("io.netty","netty-transport","high"),
    ("io.projectreactor","reactor-core","high"),("io.reactivex.rxjava3","rxjava","mid"),
    ("io.reactivex.rxjava2","rxjava","mid"),
    ("org.apache.kafka","kafka-clients","high"),("org.apache.zookeeper","zookeeper","mid"),
    ("org.apache.curator","curator-framework","mid"),("com.rabbitmq","amqp-client","mid"),
    ("org.mongodb","mongo-java-driver","mid"),("org.mongodb","mongodb-driver-sync","high"),
    ("redis.clients","jedis","high"),("io.lettuce","lettuce-core","mid"),
    ("org.apache.lucene","lucene-core","high"),("org.apache.solr","solr-core","mid"),
    ("org.apache.poi","poi","high"),("org.apache.poi","poi-ooxml","high"),
    ("org.apache.pdfbox","pdfbox","mid"),("com.itextpdf","itextpdf","mid"),
    ("org.jsoup","jsoup","high"),("com.opencsv","opencsv","mid"),
    ("org.bouncycastle","bcprov-jdk18on","high"),("org.bouncycastle","bcprov-jdk15on","mid"),
    ("io.jsonwebtoken","jjwt-api","mid"),("com.auth0","java-jwt","mid"),
    ("org.mapstruct","mapstruct","mid"),("org.projectlombok","lombok","high"),
    ("org.codehaus.plexus","plexus-utils","mid"),("com.typesafe","config","mid"),
    ("org.yaml","snakeyaml","high"),("joda-time","joda-time","mid"),
    ("org.threeten","threetenbp","mid"),("org.jetbrains","annotations","high"),
    ("org.jetbrains.kotlin","kotlin-stdlib","high"),
    ("io.grpc","grpc-core","high"),("io.grpc","grpc-netty","mid"),("io.grpc","grpc-protobuf","mid"),
    ("org.apache.thrift","libthrift","mid"),("org.apache.avro","avro","high"),
    ("com.amazonaws","aws-java-sdk-core","high"),("com.amazonaws","aws-java-sdk-s3","mid"),
    ("org.eclipse.jetty","jetty-server","high"),("org.eclipse.jetty","jetty-servlet","mid"),
    ("org.apache.tomcat.embed","tomcat-embed-core","high"),
    ("org.quartz-scheduler","quartz","mid"),("com.github.ben-manes.caffeine","caffeine","high"),
    ("org.flywaydb","flyway-core","high"),("org.liquibase","liquibase-core","mid"),
    ("com.thoughtworks.xstream","xstream","mid"),("org.dom4j","dom4j","mid"),
    ("org.jdom","jdom2","mid"),("org.freemarker","freemarker","mid"),
    ("org.thymeleaf","thymeleaf","high"),("com.googlecode.libphonenumber","libphonenumber","mid"),
    ("org.apache.velocity","velocity-engine-core","mid"),
]
RESERVE = [
    ("org.apache.commons","commons-jxpath","mid"),("org.apache.commons","commons-net","mid"),
    ("org.apache.commons","commons-dbutils","mid"),("org.apache.commons","commons-jexl3","mid"),
    ("com.google.auto.value","auto-value-annotations","mid"),("org.ehcache","ehcache","mid"),
    ("org.apache.maven","maven-core","mid"),("org.hibernate.orm","hibernate-core","high"),
    ("software.amazon.awssdk","s3","mid"),("org.apache.commons","commons-imaging","mid"),
    ("com.google.errorprone","error_prone_annotations","mid"),("org.openjdk.jmh","jmh-core","mid"),
    ("org.apache.groovy","groovy","mid"),("org.scala-lang","scala-library","mid"),
    ("com.fasterxml.jackson.module","jackson-module-kotlin","mid"),("io.micrometer","micrometer-core","high"),
    ("org.springframework.security","spring-security-core","high"),("org.springframework.data","spring-data-commons","high"),
    ("org.apache.commons","commons-rng-core","mid"),("com.google.guava","failureaccess","mid"),
]

def fetch_metadata(g, a):
    url = f"{CENTRAL}/{g.replace('.','/')}/{a}/maven-metadata.xml"
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()

def parse_versions(xml_bytes):
    root = ET.fromstring(xml_bytes)
    versions = [v.text.strip() for v in root.findall(".//versioning/versions/version") if v.text]
    latest = root.findtext(".//versioning/latest")
    release = root.findtext(".//versioning/release")
    last_updated = root.findtext(".//versioning/lastUpdated")
    return versions, latest, release, last_updated

def tertile_pick(versions, rng):
    n = len(versions)
    bounds = [(0, n//3), (n//3, 2*n//3), (2*n//3, n)]
    picks = []
    for i, (lo, hi) in enumerate(bounds):
        seg = versions[lo:hi] or versions
        picks.append((i, seg[rng.randrange(len(seg))]))
    return picks

def main():
    out_dir = Path(sys.argv[1] if len(sys.argv) > 1 else "data")
    out_dir.mkdir(parents=True, exist_ok=True)
    rng = random.Random(SEED)
    rows, log = [], []
    queue = list(UNIVERSE)
    reserve_idx = 0
    used = 0
    while queue:
        g, a, tier = queue.pop(0)
        try:
            versions, latest, release, lu = parse_versions(fetch_metadata(g, a))
            usable = [v for v in versions if not PRERELEASE.search(v)]
            if len(usable) < 3:
                raise ValueError(f"only {len(usable)} usable versions")
            for tertile, v in tertile_pick(usable, rng):
                rows.append({"groupId": g, "artifactId": a, "version": v,
                             "popularity_tier": tier, "tertile": tertile,
                             "n_versions_total": len(versions), "n_versions_usable": len(usable)})
            used += 1
            log.append({"artifact": f"{g}:{a}", "status": "ok", "n_usable": len(usable)})
        except Exception as e:
            log.append({"artifact": f"{g}:{a}", "status": "failed", "error": repr(e)})
            if reserve_idx < len(RESERVE):
                queue.append(RESERVE[reserve_idx]); reserve_idx += 1
        time.sleep(0.15)
    # dedupe identical coordinates (can occur if tertiles overlap on tiny lists)
    seen, dedup = set(), []
    for r in rows:
        k = (r["groupId"], r["artifactId"], r["version"])
        if k not in seen:
            seen.add(k); dedup.append(r)
    rows = dedup
    csv_path = out_dir / "sample_list.csv"
    with open(csv_path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    digest = hashlib.sha256(csv_path.read_bytes()).hexdigest()
    manifest = {"seed": SEED, "generated_utc": datetime.now(timezone.utc).isoformat(),
                "universe_size": len(UNIVERSE), "reserve_size": len(RESERVE),
                "artifacts_used": used, "sample_versions": len(rows),
                "sample_list_sha256": digest, "sampling_log": log}
    (out_dir / "sample_manifest.json").write_text(json.dumps(manifest, indent=2))
    print(f"artifacts_used={used} sample_versions={len(rows)} sha256={digest}")

if __name__ == "__main__":
    main()
