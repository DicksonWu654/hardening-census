import hashlib
import http.client
import json
import os
import shutil
import ssl
import sys
import threading
import time
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import unquote, urlencode, urljoin, urlsplit

PIPELINE = Path(__file__).resolve().parents[1]
sys.path.append(str(PIPELINE))
from fetchlib import CHUNK_SIZE, HTTPStatus, MAX_DATA, MIN_FREE, SSL_CONTEXT, USER_AGENT, download, read_json, retry_delay

DATA = PIPELINE.parent / "data"
SCRATCH = DATA / "tmp"
REGISTRY = "ghcr.io"
RUBY = "rubygems.org"
SESSIONS = threading.local()
TOKEN_LOCK = threading.Lock()
TOKENS = {}


def paths(ecosystem):
    results = DATA / "results" / "eco" / ecosystem
    manifest = DATA / "manifests" / "eco" / f"{ecosystem}.jsonl"
    results.mkdir(parents=True, exist_ok=True)
    manifest.parent.mkdir(parents=True, exist_ok=True)
    SCRATCH.mkdir(parents=True, exist_ok=True)
    return results, manifest


def read_rows(path):
    if path.exists():
        with path.open(encoding="utf-8") as stream:
            for line in stream:
                yield json.loads(line)


def write_rows(path, rows):
    temporary = path.with_name(path.name + ".tmp")
    with temporary.open("w", encoding="utf-8") as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=True) + "\n")
        stream.flush()
        os.fsync(stream.fileno())
    temporary.replace(path)


def get(url, hosts, consume, headers=None, statuses=(200,)):
    pool = vars(SESSIONS)
    for attempt in range(5):
        target = url
        host = None
        try:
            for _ in range(5):
                parts = urlsplit(target)
                host = parts.netloc
                if parts.scheme != "https" or host not in hosts or parts.fragment:
                    raise ValueError(f"unexpected HTTPS host {host!r}")
                forwarded = headers if host == urlsplit(url).netloc else None
                connection = pool.get(host)
                if connection is None:
                    connection = http.client.HTTPSConnection(host, timeout=45, context=SSL_CONTEXT)
                    pool[host] = connection
                path = parts.path or "/"
                if parts.query:
                    path += "?" + parts.query
                connection.request("GET", path, headers={
                    "User-Agent": USER_AGENT, "Accept-Encoding": "identity", **(forwarded or {}),
                })
                with connection.getresponse() as response:
                    if response.status in (301, 302, 303, 307, 308):
                        target = urljoin(target, response.headers["Location"])
                        connection.close()
                        continue
                    if response.status not in statuses:
                        raise HTTPStatus(response.status, url, response.headers.get("Retry-After"))
                    result = consume(response)
                    if not response.isclosed():
                        connection.close()
                    return result
            raise ValueError("too many HTTPS redirects")
        except BaseException as error:
            if host in pool:
                pool.pop(host).close()
            if isinstance(error, HTTPStatus):
                if error.status != 429 and not 500 <= error.status <= 599:
                    raise
            elif not isinstance(error, (http.client.HTTPException, TimeoutError, ConnectionError, ssl.SSLError)):
                raise
            if attempt == 4:
                raise
            time.sleep(retry_delay(attempt, getattr(error, "retry_after", None)))


def token(repo, refresh=False):
    with TOKEN_LOCK:
        saved = TOKENS.get(repo)
    if not refresh and saved and time.monotonic() - saved[0] < 240:
        return saved[1]
    scope = urlencode({"scope": f"repository:{repo}:pull"})
    value = read_json(f"https://{REGISTRY}/token?{scope}", REGISTRY)["token"]
    with TOKEN_LOCK:
        TOKENS[repo] = time.monotonic(), value
    return value


def download_artifact(row, output, budget):
    digest = row["sha256"]
    if len(digest) != 64 or any(char not in "0123456789abcdef" for char in digest):
        raise ValueError("invalid expected SHA-256")
    size = row["size"]
    url = row["url"]

    def consume(response):
        expected = size
        content_length = response.headers.get("content-length")
        if content_length is not None:
            content_length = int(content_length)
            if expected is not None and content_length != expected:
                raise ValueError("Content-Length differs from manifest")
            expected = content_length
        if expected is not None and expected >= MAX_DATA:
            raise ValueError("artifact exceeds data budget")
        sha = hashlib.sha256()
        received = 0
        with budget.writer(output) as write:
            while chunk := response.read(CHUNK_SIZE):
                received += len(chunk)
                if expected is not None and received > expected:
                    raise ValueError("response exceeds recorded size")
                write(chunk)
                sha.update(chunk)
        if expected is not None and received != expected:
            raise http.client.IncompleteRead(b"", expected - received)
        if sha.hexdigest() != digest:
            raise ValueError("artifact SHA-256 mismatch")
        return received

    if row["ecosystem"] == "rubygems":
        if size is not None:
            return download(url, RUBY, size, digest, lambda: budget.writer(output))
        return get(url, {RUBY}, consume)
    parts = urlsplit(url)
    path = unquote(parts.path)
    repo, separator, blob = path.removeprefix("/v2/").partition("/blobs/")
    if (parts.netloc != REGISTRY or not path.startswith("/v2/homebrew/core/") or not separator
            or blob != f"sha256:{digest}" or any(part in {"", ".", ".."} for part in repo.split("/"))):
        raise ValueError("unexpected Homebrew OCI URL")
    hosts = {REGISTRY, "pkg-containers.githubusercontent.com"}
    for refresh in (False, True):
        try:
            return get(url, hosts, consume, headers={"Authorization": "Bearer " + token(repo, refresh)})
        except HTTPStatus as error:
            if error.status != 401 or refresh:
                raise


def data_bytes():
    total = 0
    for directory, _, files in os.walk(DATA):
        for name in files:
            try:
                total += Path(directory, name).lstat().st_size
            except FileNotFoundError:
                pass
    return total


class Budget:
    def __init__(self):
        self.lock = threading.Lock()
        self.measured_at = 0
        self.used = 0
        self.reserved = 0
        self.peak = 0

    def check(self, size=0):
        if shutil.disk_usage(DATA.parent).free < MIN_FREE + size + 64 * CHUNK_SIZE:
            raise OSError("stopped at the checkout filesystem free-space floor")
        now = time.monotonic()
        if now - self.measured_at >= 1:
            self.used = data_bytes()
            self.measured_at = now
        if self.used + self.reserved + size >= MAX_DATA - 64 * CHUNK_SIZE:
            raise OSError("stopped at the data size ceiling")
        self.peak = max(self.peak, self.used + self.reserved + size)

    @contextmanager
    def writer(self, path):
        with path.open("wb", buffering=0) as file:
            def write(chunk):
                with self.lock:
                    self.check(len(chunk))
                    self.reserved += len(chunk)
                try:
                    file.write(chunk)
                finally:
                    with self.lock:
                        self.reserved -= len(chunk)
                        self.used += len(chunk)
            yield write
