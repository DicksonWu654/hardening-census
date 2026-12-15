import gzip
import hashlib
import http.client
import json
import random
import ssl
import threading
import time
from email.utils import parsedate_to_datetime
from pathlib import PurePosixPath
from urllib.parse import urlsplit


USER_AGENT = "hardening-census/0.1"
CHUNK_SIZE = 1024**2
MIN_FREE = 50_000_000_000
MAX_DATA = 40_000_000_000
SSL_CONTEXT = ssl.create_default_context()
CONNECTIONS = threading.local()
MACHO_MAGICS = {
    bytes.fromhex(value) for value in (
        "feedface", "cefaedfe", "feedfacf", "cffaedfe",
        "cafebabe", "bebafeca", "cafebabf", "bfbafeca",
    )
}


class HTTPStatus(RuntimeError):
    def __init__(self, status, url, retry_after):
        super().__init__(f"HTTP {status} for {url}")
        self.status = status
        self.retry_after = retry_after


def retry_delay(attempt, retry_after):
    delay = 2**attempt + random.uniform(0, 0.5)
    if retry_after:
        try:
            seconds = int(retry_after)
        except ValueError:
            try:
                seconds = parsedate_to_datetime(retry_after).timestamp() - time.time()
            except (ValueError, TypeError, OverflowError):
                seconds = 0
        delay = max(delay, seconds)
    return delay


def request(url, host, consume, accept_encoding="identity"):
    parts = urlsplit(url)
    if (parts.scheme != "https" or parts.netloc != host or parts.fragment
            or any(ord(char) <= 32 for char in url) or "\\" in url):
        raise ValueError(f"invalid HTTPS URL for {host}")
    target = parts.path or "/"
    if parts.query:
        target += "?" + parts.query
    pool = vars(CONNECTIONS)
    for attempt in range(5):
        connection = pool.get(host)
        if connection is None:
            connection = http.client.HTTPSConnection(host, timeout=35, context=SSL_CONTEXT)
            pool[host] = connection
        try:
            connection.request("GET", target, headers={
                "User-Agent": USER_AGENT, "Accept-Encoding": accept_encoding,
            })
            with connection.getresponse() as response:
                if response.status != 200:
                    raise HTTPStatus(response.status, url, response.getheader("Retry-After"))
                return consume(response)
        except (HTTPStatus, OSError, http.client.HTTPException) as error:
            connection.close()
            pool.pop(host, None)
            retry_after = None
            if isinstance(error, HTTPStatus):
                if error.status != 429 and not 500 <= error.status <= 599:
                    raise
                retry_after = error.retry_after
            elif isinstance(error, OSError) and not isinstance(error, (TimeoutError, ConnectionError, ssl.SSLError)):
                raise
            if attempt == 4:
                raise
            time.sleep(retry_delay(attempt, retry_after))
        except BaseException:
            connection.close()
            pool.pop(host, None)
            raise


def read_json(url, host):
    def consume(response):
        payload = response.read()
        if response.getheader("Content-Encoding") == "gzip":
            payload = gzip.decompress(payload)
        return json.loads(payload)

    return request(url, host, consume, accept_encoding="gzip")


def download(url, host, expected_size, expected_sha256, open_output):
    def consume(response):
        content_length = response.getheader("Content-Length")
        if content_length is not None and int(content_length) != expected_size:
            raise ValueError(f"Content-Length {content_length} differs from manifest size {expected_size}")
        digest = hashlib.sha256()
        count = 0
        with open_output() as write:
            while chunk := response.read(CHUNK_SIZE):
                count += len(chunk)
                if count > expected_size:
                    raise ValueError(f"download exceeds manifest size {expected_size}")
                write(chunk)
                digest.update(chunk)
        if count != expected_size:
            raise http.client.IncompleteRead(b"", expected_size - count)
        if digest.hexdigest() != expected_sha256:
            raise ValueError("SHA-256 mismatch")
        return count

    return request(url, host, consume)


def native_magic(prefix):
    if prefix[:4] == b"\x7fELF":
        return "ELF"
    if len(prefix) >= 4 and prefix[:2] == b"MZ":
        return "PE"
    if prefix[:4] in MACHO_MAGICS:
        return "Mach-O"
    return None


def member_path(name):
    if "\\" in name or "\x00" in name:
        raise ValueError(f"invalid archive path {name!r}")
    path = PurePosixPath(name)
    if not path.parts or path.is_absolute() or ".." in path.parts:
        raise ValueError(f"invalid archive path {name!r}")
    return path
