from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from html import unescape
import json
import re
from urllib.parse import quote, urlencode
from xml.etree import ElementTree

from jvm_dotnet_archives import DATA, HTTPStatus, metadata, write_rows


MAVEN_SEARCH = "https://central.sonatype.com/solrsearch/select"
MAVEN_REGISTRY = "https://repo.maven.apache.org/maven2"
DEPS = "https://api.deps.dev/v3alpha/systems/maven/packages"
NUGET_SEARCH = "https://azuresearch-usnc.nuget.org/query"
NUGET_GALLERY = "https://www.nuget.org/packages"
NUGET_REGISTRY = "https://api.nuget.org/v3-flatcontainer"
TOKEN = re.compile(r"[A-Za-z0-9_.+\-]+\Z")
PRERELEASE = re.compile(
    r"(?:^|[.\-_])(?:snapshots?|alphas?|betas?|rc|cr|milestones?|m|preview|ea|eap|dev|nightly|incubating)"
    r"(?:\d+|[.\-_]|$)|(?<=\d)(?:alpha|beta|rc)\d*", re.I,
)
QUERIES = (
    ("p:jar AND a:*jni*", 440),
    ("p:jar AND a:*native*", 210),
    ("p:jar AND a:*linux*x86*", 250),
    ("p:jar AND a:*linux*", 200),
    ("g:org.bytedeco OR g:org.bytedeco.javacpp-presets", 250),
    ("g:org.lwjgl OR g:org.openjfx", 100),
    ("g:io.netty AND (a:*native* OR a:*tcnative*)", 100),
    ("g:io.netty.incubator AND (a:*native* OR a:*uring*)", 100),
    ("g:org.scijava AND a:*native*", 60),
    ("g:ai.djl AND (a:*native* OR a:*jni*)", 100),
    ("g:org.tensorflow OR g:com.microsoft.onnxruntime", 100),
    ("g:org.lwjgl.lwjgl OR g:org.jogamp.gluegen OR g:org.jogamp.jogl OR g:org.jogamp.joal", 100),
    ("g:io.github.tudo-aqua OR g:de.hhu.stups", 60),
    ("g:org.apache.arrow AND (a:*jni* OR a:*gandiva* OR a:*dataset*)", 80),
)
MAVEN_SEEDS = """
io.netty:netty-tcnative io.netty:netty-tcnative-boringssl-static
io.netty:netty-transport-native-epoll io.netty:netty-transport-native-kqueue
io.netty:netty-transport-native-io_uring
io.netty.incubator:netty-incubator-transport-native-io_uring
io.netty.incubator:netty-incubator-codec-native-quic
org.xerial:sqlite-jdbc org.rocksdb:rocksdbjni com.github.luben:zstd-jni
org.lz4:lz4-java at.yawk.lz4:lz4-java net.jpountz.lz4:lz4
org.xerial.snappy:snappy-java net.java.dev.jna:jna net.java.dev.jna:jna-platform
org.conscrypt:conscrypt-openjdk org.conscrypt:conscrypt-openjdk-uber
com.aayushatharva.brotli4j:brotli4j com.aayushatharva.brotli4j:native-linux-x86_64
org.lmdbjava:lmdbjava org.lmdbjava:native org.fusesource.leveldbjni:leveldbjni
org.lmdbjava:lmdbjava-native-linux-x86_64 org.lmdbjava:lmdbjava-native-osx-x86_64
org.lmdbjava:lmdbjava-native-windows-x86_64
org.fusesource.leveldbjni:leveldbjni-all org.fusesource.leveldbjni:leveldbjni-linux64
com.github.jnr:jffi com.github.jnr:jnr-ffi com.github.jnr:jnr-posix
org.bytedeco:javacpp com.microsoft.onnxruntime:onnxruntime com.microsoft.onnxruntime:onnxruntime_gpu
org.tensorflow:tensorflow org.tensorflow:libtensorflow_jni org.tensorflow:tensorflow-core-api
ai.djl.pytorch:pytorch-jni ai.djl.pytorch:pytorch-native-cpu ai.djl.mxnet:mxnet-native-mkl
ai.djl.tensorflow:tensorflow-native-cpu ai.djl.sentencepiece:sentencepiece ai.djl.huggingface:tokenizers
org.apache.tika:tika-parser-tesseract-module org.apache.tika:tika-parsers
com.github.oshi:oshi-core org.fusesource.jansi:jansi org.jline:jline-native
org.apache.hadoop:hadoop-common org.opencv:opencv org.openpnp:opencv
org.scijava:native-lib-loader com.github.os72:protoc-jar
com.github.jnr:jnr-unixsocket org.apache.commons:commons-crypto
org.fusesource.hawtjni:hawtjni-runtime io.airlift:aircompressor
com.intel.analytics.bigdl.core.native.mkl:mkl-java-x86_64-linux
com.epam:parso com.github.fommil.netlib:netlib-native_system-linux-x86_64
com.github.fommil.netlib:netlib-native_ref-linux-x86_64
org.deeplearning4j:deeplearning4j-core org.nd4j:nd4j-native org.nd4j:nd4j-native-platform
org.nd4j:nd4j-cuda-12.9 it.unimi.di:jsap org.apache.tomcat:tomcat-jni
org.jogamp.gluegen:gluegen-rt org.jogamp.jogl:jogl-all org.jogamp.joal:joal
com.badlogicgames.gdx:gdx-platform com.badlogicgames.gdx:gdx-box2d-platform
com.badlogicgames.gdx:gdx-freetype-platform com.badlogicgames.gdx:gdx-bullet-platform
com.github.samtools:htsjdk org.broadinstitute:gatk-native-bindings
com.intel.gkl:gkl org.jblas:jblas com.github.wendykierp:JTransforms
org.sosy-lab:javasmt-solver-z3 org.sosy-lab:javasmt-solver-mathsat5
tools.aqua:z3-turnkey org.zeromq:jeromq org.zeromq:jzmq org.usb4java:usb4java
org.jocl:jocl com.fazecast:jSerialComm com.github.javaparser:javaparser-core
org.scream3r:jssc io.github.java-native:jssc org.pcap4j:pcap4j-core
com.github.kwhat:jnativehook com.github.kwhat:jnativehook-platform
io.github.resilience4j:resilience4j-all com.google.ortools:ortools-linux-x86-64
com.google.ortools:ortools-java com.google.mediapipe:tasks-vision
com.salesforce.servicelibs:reactor-grpc-stub io.grpc:grpc-netty-shaded
com.amazonaws:aws-crt-client software.amazon.awssdk.crt:aws-crt
org.apache.parquet:parquet-hadoop com.dynatrace.hash4j:hash4j
com.github.ben-manes.caffeine:caffeine
""".split()


def get_json(base, **params):
    return json.loads(metadata(f"{base}?{urlencode(params)}" if params else base))


def maven_parts(name):
    group, artifact = name.split(":")
    if not TOKEN.fullmatch(group) or not TOKEN.fullmatch(artifact):
        raise ValueError(f"invalid Maven coordinate {name!r}")
    segments = [*group.split("."), artifact]
    if all(segment and segment not in {".", ".."} for segment in segments):
        return group, artifact, "/".join(map(quote, segments))
    raise ValueError(f"invalid Maven coordinate {name!r}")


def maven_query(job):
    query, count = job
    result = get_json(MAVEN_SEARCH, q=query, rows=count, wt="json")["response"]["docs"]
    return query, [f"{doc['g']}:{doc['a']}" for doc in result if doc["p"] in {"jar", "bundle"}
                   and TOKEN.fullmatch(doc["g"]) and TOKEN.fullmatch(doc["a"])]


def dep_count(url):
    try:
        return get_json(url)["directDependentCount"], True
    except HTTPStatus as error:
        if error.status != 404:
            raise
        return 0, False


def maven_rank(job):
    name, origins, date = job
    group, artifact, path = maven_parts(name)
    base = f"{MAVEN_REGISTRY}/{path}"
    try:
        release = ElementTree.fromstring(metadata(f"{base}/maven-metadata.xml")).find("versioning")
    except HTTPStatus as error:
        if error.status != 404:
            raise
        return None
    versions = [item.text for item in release.findall("versions/version")
                if item.text and TOKEN.fullmatch(item.text) and not PRERELEASE.search(item.text)]
    if not versions:
        return None
    stable_release = release.findtext("release")
    version = stable_release if stable_release in versions else versions[-1]
    deps_base = f"{DEPS}/{quote(name, safe='')}"
    windows = []
    try:
        payload = get_json(deps_base)
    except HTTPStatus as error:
        if error.status != 404:
            raise
    else:
        dated = sorted((item["publishedAt"], item["versionKey"]["version"])
                       for item in payload["versions"] if item.get("publishedAt")
                       and not PRERELEASE.search(item["versionKey"]["version"]))
        cutoff = (datetime.fromisoformat(date) - timedelta(days=180)).date().isoformat()
        eligible = [item for item in dated if item[0][:10] <= cutoff] or dated
        for _, reference in eligible[-3:]:
            source = f"{deps_base}/versions/{quote(reference, safe='')}:dependents"
            count, available = dep_count(source)
            windows.append(dict(version=reference, count=count, available=available, source=source))
    popularity = max((item["count"] for item in windows), default=0)
    return dict(ecosystem="maven", name=name, version=version, group=group, artifact_id=artifact,
                registry_url=f"{base}/{quote(version)}/", candidate_sources=origins,
                popularity=popularity, popularity_metric="max_direct_dependents_three_reference_versions",
                popularity_source=deps_base, popularity_date=date, popularity_evidence=windows)


def discover_maven(date, pool):
    sources = {name: ["named seed"] for name in MAVEN_SEEDS}
    for query, names in pool.map(maven_query, QUERIES):
        for name in names:
            sources.setdefault(name, []).append(query)
    print(f"Maven coordinate leads: {len(sources)}", flush=True)
    ranked = [row for row in pool.map(maven_rank, ((name, origins, date) for name, origins in sources.items()))
              if row]
    return rank_maven_rows(ranked)


def rank_maven_rows(ranked):
    ranked.sort(key=lambda row: (-row["popularity"], row["name"].casefold(), row["name"]))
    selected = {row["name"] for row in ranked[:400]}
    selected.update(row["name"] for row in ranked if "named seed" in row["candidate_sources"])
    selected.update(row["name"] for row in ranked
                    if row["name"].startswith(("org.bytedeco:", "org.lwjgl:", "org.openjfx:"))
                    and not row["artifact_id"].endswith(("-platform", "-bom"))
                    and "archetype" not in row["artifact_id"])
    for rank, row in enumerate(ranked, 1):
        row.update(rank=rank, selected=row["name"] in selected)
    if len(selected) < 300:
        raise RuntimeError(f"Only {len(selected)} Maven candidates selected")
    return ranked


def include_maven_seeds(rows, workers):
    indexed = {row["name"]: row for row in rows}
    missing = []
    for name in MAVEN_SEEDS:
        if name not in indexed:
            missing.append(name)
        elif "named seed" not in indexed[name]["candidate_sources"]:
            indexed[name]["candidate_sources"].append("named seed")
    with ThreadPoolExecutor(workers) as pool:
        jobs = ((name, ["named seed"], rows[0]["popularity_date"]) for name in missing)
        rows.extend(row for row in pool.map(maven_rank, jobs) if row)
    return rank_maven_rows(rows)


def search_nuget(q="", skip=0, take=1000):
    return get_json(NUGET_SEARCH, q=q, skip=skip, take=take,
                    prerelease="false", semVerLevel="2.0.0")["data"]


def gallery_ids(page):
    url = f"{NUGET_GALLERY}?{urlencode(dict(sortby='totalDownloads-desc', page=page))}"
    source = metadata(url).decode()
    pattern = r'<a class="package-title"[^>]*\sdata-package-id="([^"]+)"'
    names = list(dict.fromkeys(unescape(name) for name in re.findall(pattern, source)))
    if len(names) != 20:
        raise ValueError(f"Expected 20 IDs from Gallery page {page}, found {len(names)}")
    return page, names


def exact_nuget(name):
    if not TOKEN.fullmatch(name):
        raise ValueError(f"invalid NuGet ID: {name!r}")
    results = search_nuget(q=f"packageid:{name}", take=2)
    return next((row for row in results if row["id"].lower() == name.lower()), None)


def nuget_artifact(name, version):
    lower_name = name.lower()
    normalized = version.lower().split("+", 1)[0]
    artifact = f"{lower_name}.{normalized}.nupkg"
    return artifact, f"{NUGET_REGISTRY}/{lower_name}/{normalized}/{artifact}"


def discover_nuget(date, pool):
    initial = [row for page in pool.map(search_page, (0, 1000, 2000, 3000)) for row in page]
    if len(initial) < 3900:
        raise RuntimeError(f"NuGet returned only {len(initial)} unfiltered search rows")
    records = {row["id"].lower(): row for row in initial}
    sources = {row["id"].lower(): NUGET_SEARCH for row in initial}
    pages = list(pool.map(gallery_ids, range(191, 266)))
    extra = {name.lower(): name for _, names in pages for name in names if name.lower() not in records}
    missing = []
    for name, row in zip(extra, pool.map(exact_nuget, extra.values())):
        if row:
            records[name] = row
            sources[name] = f"{NUGET_SEARCH}?{urlencode(dict(q=f'packageid:{name}'))}"
        else:
            missing.append(name)
    ranked = sorted(records.values(), key=lambda row: (-row["totalDownloads"], row["id"].lower()))
    print(f"NuGet: {len(initial)} unfiltered rows, {len(extra)} Gallery lookups, "
          f"{len(records)} ranked IDs, {len(missing)} exact searches without a stable result", flush=True)
    if len(ranked) < 5000:
        raise RuntimeError(f"Only {len(ranked)} ranked NuGet IDs")
    result = []
    for rank, row in enumerate(ranked, 1):
        name, version = row["id"], row["version"]
        if not TOKEN.fullmatch(name) or not TOKEN.fullmatch(version):
            raise ValueError(f"invalid NuGet coordinate {name!r} {version!r}")
        artifact, url = nuget_artifact(name, version)
        result.append(dict(ecosystem="nuget", rank=rank, name=name, version=version, artifact=artifact,
                           url=url,
                           popularity=row["totalDownloads"], popularity_metric="total_downloads",
                           popularity_source=sources[name.lower()], popularity_date=date,
                           project_url=row.get("projectUrl"), selected=rank <= 5000))
    return result


def search_page(skip):
    return search_nuget(skip=skip)


def candidate_snapshot(ecosystem, workers):
    target = DATA / "manifests" / "eco" / f"{ecosystem}_candidates.jsonl"
    date = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with ThreadPoolExecutor(workers) as pool:
        rows = (discover_maven if ecosystem == "maven" else discover_nuget)(date, pool)
    write_rows(target, rows)
    print(f"{ecosystem}: {sum(row['selected'] for row in rows)} selected from {len(rows)} ranked", flush=True)
    return rows
