from contextlib import contextmanager
from concurrent.futures import ThreadPoolExecutor
import ctypes
import gzip
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import tarfile
from urllib.parse import urlsplit
import zipfile
import zlib

from fetchlib import CHUNK_SIZE, MAX_DATA, MIN_FREE, download, member_path, native_magic, request


NATIVE_LIMIT = 3_000_000_000
TAR_LIMIT = 9_000_000_000
ARCHIVE_LIMIT = 5_000_000_000


def check_space(data):
    if shutil.disk_usage(data).free < MIN_FREE:
        raise RuntimeError('Stopping because the data filesystem has less than 50 GB free')
    result = subprocess.run(['du', '-sb', data], capture_output=True, env={**os.environ, 'LC_ALL': 'C'})
    if result.returncode and (not result.stdout or any(b'No such file or directory' not in line
                                                      for line in result.stderr.splitlines())):
        result.check_returncode()
    size = int(result.stdout.split()[0])
    if size >= MAX_DATA:
        raise RuntimeError('Stopping because data/ has reached 40 GB')
    return size


def download_artifact(row, path):
    size = row['size']
    if size > ARCHIVE_LIMIT:
        raise ValueError(f'compressed artifact exceeds {ARCHIVE_LIMIT:,} bytes')
    host = urlsplit(row['url']).netloc
    if checksum := row['integrity'].get('sha256'):
        @contextmanager
        def sink():
            with path.open('wb') as stream:
                yield stream.write

        download(row['url'], host, size, checksum, sink)
        return checksum

    def save(response):
        with path.open('wb') as stream:
            remaining = size
            while chunk := response.read(min(remaining + 1, CHUNK_SIZE)):
                remaining -= len(chunk)
                if remaining < 0:
                    raise ValueError('APK exceeds indexed size')
                stream.write(chunk)
            if remaining:
                raise ConnectionError('APK ended before indexed size')

    request(row['url'], host, save)
    verify_apk(path, row['integrity']['apk_control_sha1'])
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def verify_apk(path, expected):
    with path.open('rb') as stream:
        prefix = stream.read(CHUNK_SIZE)
        decoder = zlib.decompressobj(31)
        decoder.decompress(prefix, CHUNK_SIZE)
        if not decoder.eof:
            raise ValueError('APK signature gzip stream exceeds inspection limit')
        metadata = decoder.unused_data
        decoder = zlib.decompressobj(31)
        control = decoder.decompress(metadata, CHUNK_SIZE)
        if not decoder.eof:
            raise ValueError('APK control gzip stream exceeds inspection limit')
        control_length = len(metadata) - len(decoder.unused_data)
        if hashlib.sha1(metadata[:control_length]).hexdigest() != expected:
            raise ValueError('APK control SHA-1 mismatch')
        marker = b'datahash = '
        digest = next((line[len(marker):].decode() for line in control.splitlines()
                       if line.startswith(marker)), None)
        if digest is None:
            raise ValueError('APK control metadata lacks datahash')
        data_hash = hashlib.sha256(decoder.unused_data)
        while chunk := stream.read(CHUNK_SIZE):
            data_hash.update(chunk)
        if data_hash.hexdigest() != digest:
            raise ValueError('APK data SHA-256 mismatch')


@contextmanager
def pipe(command, stream=None):
    with subprocess.Popen(command, stdin=stream, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as process:
        try:
            yield process.stdout
        except BaseException:
            process.kill()
            raise
        else:
            while process.stdout.read(CHUNK_SIZE):
                pass
            if process.wait():
                raise ValueError(f'{command[0]} could not read archive')


class NativeFiles:
    def __init__(self, root, ecosystem, data):
        self.root = root
        self.ecosystem = ecosystem
        self.data = data
        self.total = 0
        self.native = 0
        self.about = {}

    def read(self, name, size, stream):
        self.total += size
        if self.total > TAR_LIMIT:
            raise ValueError('unpacked archive exceeds inspection limit')
        prefix = stream.read(4)
        magic = native_magic(prefix)
        if not magic or (self.ecosystem != 'conda-forge' and magic != 'ELF'):
            self.read_recipe(name.removeprefix('./'), size, prefix, stream)
            return
        relative = member_path(name)
        if self.native + size > NATIVE_LIMIT:
            raise ValueError('native payload exceeds inspection limit')
        if shutil.disk_usage(self.data).free < MIN_FREE:
            raise RuntimeError('Stopping because the data filesystem has less than 50 GB free')
        output = self.root / relative
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open('xb') as handle:
            handle.write(prefix)
            shutil.copyfileobj(stream, handle, CHUNK_SIZE)
        if output.stat().st_size != size:
            raise ValueError(f'truncated archive member {name}')
        self.native += size

    def read_recipe(self, name, size, prefix, stream):
        if self.ecosystem != 'conda-forge' or size >= 1_000_000 or len(self.about) >= 48:
            return
        if name == 'info/about.json' or (name.startswith('info/recipe/') and
                Path(name).suffix in {'.yaml', '.yml', '.sh', '.patch'}):
            self.about[name.removeprefix('info/')] = (prefix + stream.read()).decode(errors='replace')


def untar(stream, consumer):
    with tarfile.open(fileobj=stream, mode='r|*', ignore_zeros=True, bufsize=256 * 1024) as archive:
        for item in archive:
            if item.isfile():
                with archive.extractfile(item) as contents:
                    consumer.read(item.name, item.size, contents)


def conda_zip(path, consumer):
    with zipfile.ZipFile(path) as archive:
        parts = [entry for entry in archive.infolist() if entry.filename.endswith('.tar.zst')]
        prefixes = sorted(entry.filename.split('-', 1)[0] for entry in parts)
        if prefixes != ['info', 'pkg']:
            raise ValueError('invalid .conda archive member list')
        for info in parts:
            if info.file_size > ARCHIVE_LIMIT:
                raise ValueError('oversize .conda tarball')
            with archive.open(info) as contents, subprocess.Popen(
                    ['zstd', '-dc'], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                    stderr=subprocess.DEVNULL) as decoder, ThreadPoolExecutor(1) as feeder:
                def feed():
                    with decoder.stdin:
                        shutil.copyfileobj(contents, decoder.stdin, CHUNK_SIZE)

                writing = feeder.submit(feed)
                try:
                    untar(decoder.stdout, consumer)
                    while decoder.stdout.read(CHUNK_SIZE):
                        pass
                    writing.result()
                    if decoder.wait():
                        raise ValueError('zstd could not read .conda tarball')
                except BaseException:
                    decoder.kill()
                    raise


class RpmContents:
    def __init__(self):
        lib = ctypes.CDLL('libarchive.so.13')
        signatures = {
            'archive_read_new': ([], ctypes.c_void_p),
            'archive_read_support_filter_all': ([ctypes.c_void_p], ctypes.c_int),
            'archive_read_support_format_cpio': ([ctypes.c_void_p], ctypes.c_int),
            'archive_read_open_filename': ([ctypes.c_void_p, ctypes.c_char_p, ctypes.c_size_t], ctypes.c_int),
            'archive_read_next_header': ([ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p)], ctypes.c_int),
            'archive_entry_filetype': ([ctypes.c_void_p], ctypes.c_uint),
            'archive_entry_pathname': ([ctypes.c_void_p], ctypes.c_char_p),
            'archive_entry_size': ([ctypes.c_void_p], ctypes.c_longlong),
            'archive_read_data': ([ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t], ctypes.c_ssize_t),
            'archive_read_free': ([ctypes.c_void_p], ctypes.c_int),
            'archive_error_string': ([ctypes.c_void_p], ctypes.c_char_p),
        }
        for name, (arguments, result) in signatures.items():
            method = getattr(lib, name)
            method.argtypes = arguments
            method.restype = result
        self.lib = lib
        self.archive = lib.archive_read_new()
        self.buffer = ctypes.create_string_buffer(CHUNK_SIZE)

    def check(self, status):
        if status < 0:
            raise ValueError(f'RPM archive: {self.lib.archive_error_string(self.archive)!r}')
        return status

    def read(self, size):
        count = self.check(self.lib.archive_read_data(self.archive, self.buffer, min(size, CHUNK_SIZE)))
        return ctypes.string_at(self.buffer, count)

    def extract(self, path, consumer):
        entry = ctypes.c_void_p()
        lib, archive = self.lib, self.archive
        try:
            self.check(lib.archive_read_support_filter_all(archive))
            self.check(lib.archive_read_support_format_cpio(archive))
            self.check(lib.archive_read_open_filename(archive, os.fsencode(path), 256 * 1024))
            while self.check(lib.archive_read_next_header(archive, ctypes.byref(entry))) == 0:
                if lib.archive_entry_filetype(entry) == 0o100000:
                    consumer.read(os.fsdecode(lib.archive_entry_pathname(entry)), lib.archive_entry_size(entry), self)
        finally:
            lib.archive_read_free(archive)


def extract(row, package, root, data):
    root.mkdir()
    consumer = NativeFiles(root, row['ecosystem'], data)
    suffix = Path(row['artifact']).suffix
    if suffix == '.deb':
        with pipe(['dpkg-deb', '--fsys-tarfile', str(package)]) as stream:
            untar(stream, consumer)
    elif suffix == '.rpm':
        RpmContents().extract(package, consumer)
    elif suffix == '.conda':
        conda_zip(package, consumer)
    elif suffix == '.apk':
        with gzip.open(package, 'rb') as stream:
            untar(stream, consumer)
    elif suffix == '.bz2':
        with package.open('rb') as stream:
            untar(stream, consumer)
    else:
        raise ValueError(f'unsupported artifact extension {suffix}')
    return consumer.about
