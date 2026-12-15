import argparse
from collections import defaultdict
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import struct
import sys

from elftools.elf.dynamic import DynamicSegment
from elftools.elf.elffile import ELFFile
from elftools.elf.sections import SymbolTableSection
import lief
import pefile


FORTIFIABLE = frozenset("""
memcpy memmove mempcpy memset stpcpy stpncpy strcat strcpy strncat strncpy sprintf
snprintf vsprintf vsnprintf printf fprintf vprintf vfprintf dprintf vdprintf asprintf
vasprintf obstack_printf fgets fgets_unlocked fread fread_unlocked read pread pread64
readlink readlinkat getcwd getwd realpath confstr getgroups gethostname getdomainname
ttyname_r getlogin_r wcscpy wcsncpy wcscat wcsncat wmemcpy wmemmove wmemset wcpcpy
wcpncpy swprintf vswprintf wprintf fwprintf vwprintf vfwprintf fgetws fgetws_unlocked
mbstowcs wcstombs wcrtomb wctomb mbsrtowcs wcsrtombs mbsnrtowcs wcsnrtombs recv
recvfrom poll ppoll longjmp explicit_bzero syslog vsyslog fdelt select pselect
gets inet_ntop inet_pton obstack_vprintf ppoll64 ptsname_r strlcat strlcpy wcslcat wcslcpy wmempcpy
""".split())
FORTIFY_OTHER = frozenset({"__open_2", "__open64_2", "__openat_2", "__openat64_2", "__mq_open_2"})
FORTIFIABLE = FORTIFIABLE | {name[2:-2] for name in FORTIFY_OTHER}
CANARY = {"__stack_chk_fail", "__stack_chk_guard", "__stack_chk_fail_local"}
MACH_MAGICS = {
    b"\xfe\xed\xfa\xce", b"\xce\xfa\xed\xfe", b"\xfe\xed\xfa\xcf", b"\xcf\xfa\xed\xfe",
    b"\xca\xfe\xba\xbe", b"\xbe\xba\xfe\xca", b"\xca\xfe\xba\xbf", b"\xbf\xba\xfe\xca",
}
ELF_DEFAULTS = dict(
    elf_type=None, machine=None, is_shared_object=None, soname=None, needed=[],
    language="unknown", language_evidence=[], compiler_comments=[], gcc_switches=[],
    canary=None, fortify_chk_imports=[], fortify_other_imports=[], fortifiable_imports=[], fortify_status=None,
    relro=None, bind_now=None, nx=None, execstack=None, pie=None, rpath=None, runpath=None,
    cet_ibt=None, cet_shstk=None, glibcxx_assertions_hint=None, libcpp_hardening_hint=None,
    stack_clash="not_detectable", auto_var_init="not_detectable", stripped=None,
    function_count=None, text_size=None,
)
PE_DEFAULTS = dict(machine=None, dynamic_base=None, high_entropy_va=None, nx_compat=None,
                   guard_cf=None, gs_cookie=None, safeseh=None, seh=None, no_seh=None,
                   cet_compat=None)
MACH_DEFAULTS = dict(machine=None, canary=None, fortify_chk_imports=[], pie=None,
                     arm64e=None, pointer_auth=None, code_signature=None, slices=[])

LIBRARIES = {
    "zlib": r"z|zlib",
    "zlib-ng": r"z-ng|zlib-ng",
    "libpng": r"png\d*",
    "libjpeg": r"jpeg",
    "libjpeg-turbo": r"jpeg-turbo|turbojpeg",
    "libwebp": r"webp(?:demux|mux|decoder)?",
    "libsharpyuv": r"sharpyuv",
    "libtiff": r"tiff(?:xx)?\d*",
    "openssl": r"crypto|ssl|openssl",
    "boringssl": r"boringssl|bssl",
    "expat": r"expat(?:w)?",
    "sqlite": r"sqlite(?:3)?",
    "libxml2": r"xml2",
    "libxslt": r"xslt|exslt",
    "freetype": r"freetype(?:6)?",
    "harfbuzz": r"harfbuzz(?:-subset|-icu|-gobject)?",
    "libcurl": r"curl(?:-gnutls|-nss|-openssl)?",
    "libarchive": r"archive",
    "bzip2": r"bz2|bzip2",
    "xz": r"lzma|xz",
    "zstd": r"zstd",
    "lz4": r"lz4",
    "brotli": r"brotli(?:common|dec|enc)?",
    "libffi": r"ffi",
    "openblas": r"(?:scipy_)?openblas(?:64)?(?:_\w*)?(?:-[mrp]\w*)?",
    "gmp": r"gmp(?:xx)?",
    "libyaml": r"yaml(?:-0)?",
    "pcre": r"pcre(?:16|32|posix|cpp)?",
    "pcre2": r"pcre2(?:-8|-16|-32|-posix)?",
    "libuv": r"uv",
    "icu": r"icu(?:uc|i18n|io|data|dt|in|le|lx|tu|test)?",
}
LIB_NAME = re.compile(
    r"(?:lib)?(?P<alias>" + "|".join(
        f"(?P<lib{index}>{alias})" for index, alias in enumerate(LIBRARIES.values())
    ) + r")(?:-[0-9a-f]{7,64})*"
    r"(?:(?:\.so(?:\.(?P<so>\d+(?:\.\d+)*))?)|"
    r"(?:\.(?P<dylib>\d+(?:\.\d+)*))?\.dylib|"
    r"(?:-?(?P<dll>\d+(?:\.\d+)*))?\.dll)",
    re.IGNORECASE,
)
VERSION_NUMBER = rb"[0-9]+(?:\.[0-9]+){1,4}(?:[-.]?(?:dev|beta|alpha|rc)[0-9]*)?"
VERSION = b"(" + VERSION_NUMBER + b")"
ZLIB_NG_COMPAT = re.compile(rb"[0-9]+(?:\.[0-9]+){1,4}\.zlib-ng\x00")
VERSION_STRINGS = {
    "zlib": rb"(?:deflate|inflate) " + VERSION + rb"(?: Copyright\b|\x00|$)",
    "zlib-ng": rb"zlib-ng(?: version)? " + VERSION + rb"\x00",
    "libpng": rb"libpng version " + VERSION,
    "libjpeg-turbo": rb"libjpeg-turbo version " + VERSION,
    "libwebp": rb"(?:^|\x00)libwebp(?: version |/)" + VERSION,
    "libtiff": rb"LIBTIFF, Version " + VERSION,
    "openssl": rb"OpenSSL (" + VERSION_NUMBER + rb"[a-z]?)(?= +[0-9]{1,2} [A-Z][a-z]{2} [0-9]{4}\b)",
    "boringssl": rb"(?:^|\x00)BoringSSL " + VERSION + rb"\x00",
    "expat": rb"(?:^|\x00)expat_" + VERSION + rb"\x00",
    "sqlite": rb"(?:^|\x00)SQLite(?: version |/)" + VERSION,
    "libxml2": rb"(?:^|\x00)libxml2(?: version |/)" + VERSION,
    "libxslt": rb"(?:^|\x00)libxslt(?: version |/)" + VERSION,
    "freetype": rb"(?:^|\x00)FreeType(?: version |/| )" + VERSION + rb"(?=\x00|\s)",
    "harfbuzz": rb"(?:^|\x00)HarfBuzz(?: version |/| )" + VERSION,
    "libcurl": rb"(?:^|\x00)libcurl/" + VERSION,
    "libarchive": rb"(?:^|\x00)libarchive/" + VERSION,
    "bzip2": rb"(?:^|\x00)" + VERSION + rb", [0-9]{1,2}-[A-Za-z]{3}-[0-9]{4}\x00",
    "xz": rb"(?:^|\x00)(?:XZ Utils |liblzma(?: version |/))" + VERSION,
    "zstd": rb"(?:^|\x00)(?:Zstandard|zstd)(?: version |/)" + VERSION,
    "lz4": rb"(?:^|\x00)LZ4(?: version |/)" + VERSION,
    "brotli": rb"(?:^|\x00)Brotli(?: version |/)" + VERSION,
    "libffi": rb"(?:^|\x00)libffi(?: version |/)" + VERSION,
    "openblas": rb"(?:^|\x00)OpenBLAS " + VERSION + rb"(?=\s|\x00|$)",
    "gmp": rb"(?:^|\x00)GNU MP(?: version |/| )" + VERSION,
    "libyaml": rb"(?:^|\x00)LibYAML(?: version |/| )" + VERSION,
    "pcre": rb"(?:^|\x00)PCRE(?: version |/| )" + VERSION,
    "pcre2": rb"(?:^|\x00)PCRE2(?: version |/| )" + VERSION,
    "libuv": rb"(?:^|\x00)libuv(?: version |/| )" + VERSION,
    "icu": rb"(?:^|\x00)ICU(?: version |/| )" + VERSION,
}
VERSION_PATTERNS = {
    lib: re.compile(pattern.replace(rb"(?:^|\x00)", rb"(?<![^\x00])"), re.IGNORECASE)
    for lib, pattern in VERSION_STRINGS.items()
}
SYMBOL_MARKERS = {
    "zlib": ("deflate", "inflate", "zlibVersion"),
    "zlib-ng": ("zng_deflate", "zng_inflate", "zlibng_version"),
    "libpng": ("png_get_libpng_ver", "png_create_read_struct", "png_read_info"),
    "libjpeg": ("jpeg_std_error", "jpeg_CreateDecompress", "jpeg_read_header"),
    "libjpeg-turbo": ("tjInitDecompress", "tj3Init", "jsimd_can_idct_islow"),
    "libwebp": ("WebPGetDecoderVersion", "WebPDecodeRGBA", "WebPGetEncoderVersion",
                "WebPDemuxInternal", "WebPNewInternal", "WebPGetDemuxVersion", "WebPGetMuxVersion"),
    "libsharpyuv": ("SharpYuvConvert", "SharpYuvGetVersion"),
    "libtiff": ("TIFFGetVersion", "TIFFOpen", "TIFFReadDirectory"),
    "openssl": ("OpenSSL_version", "SSL_CTX_new", "EVP_DigestInit_ex", "OPENSSL_init_crypto"),
    "boringssl": ("ERR_get_error_line_data", "CRYPTO_has_asm", "CRYPTO_is_confidential_build",
                  "SSL_CTX_set_grease_enabled", "SSL_CTX_set_permute_extensions",
                  "BORINGSSL_integrity_test", "SSL_get0_peer_verify_algorithms"),
    "expat": ("XML_ExpatVersion", "XML_ParserCreate", "XML_SetElementHandler"),
    "sqlite": ("sqlite3_libversion", "sqlite3_sourceid", "sqlite3_prepare_v2"),
    "libxml2": ("xmlParserVersion", "xmlReadMemory", "xmlParseDoc", "xmlCtxtReadMemory"),
    "libxslt": ("xsltLibxsltVersion", "xsltEngineVersion", "xsltApplyStylesheet", "exsltRegisterAll"),
    "freetype": ("FT_Library_Version", "FT_Init_FreeType", "FT_New_Face"),
    "harfbuzz": ("hb_version_string", "hb_shape", "hb_buffer_create"),
    "libcurl": ("curl_version_info", "curl_easy_init", "curl_easy_perform"),
    "libarchive": ("archive_version_string", "archive_read_new", "archive_write_new"),
    "bzip2": ("BZ2_bzlibVersion", "BZ2_bzCompress", "BZ2_bzDecompress"),
    "xz": ("lzma_version_string", "lzma_code", "lzma_stream_decoder"),
    "zstd": ("ZSTD_versionString", "ZSTD_compress", "ZSTD_decompress"),
    "lz4": ("LZ4_versionString", "LZ4_compress_default", "LZ4_decompress_safe"),
    "brotli": ("BrotliDecoderVersion", "BrotliDecoderDecompress", "BrotliEncoderVersion",
               "BrotliEncoderCompress", "BrotliGetDictionary"),
    "libffi": ("ffi_prep_cif", "ffi_call", "ffi_closure_alloc"),
    "openblas": ("openblas_get_config", "openblas_get_config64_", "scipy_openblas_get_config64_",
                 "scipy_openblas_get_config", "scipy_cblas_dgemm", "cblas_dgemm"),
    "gmp": ("__gmp_version", "__gmpz_init", "__gmpz_mul"),
    "libyaml": ("yaml_get_version_string", "yaml_parser_initialize", "yaml_emitter_initialize"),
    "pcre": ("pcre_version", "pcre_compile", "pcre_exec"),
    "pcre2": ("pcre2_config_8", "pcre2_compile_8", "pcre2_match_8", "pcre2_compile_16",
              "pcre2_match_16", "pcre2_compile_32", "pcre2_match_32"),
    "libuv": ("uv_version_string", "uv_run", "uv_loop_init"),
    "icu": ("u_getVersion", "u_errorName", "ucnv_open", "udat_open", "u_strToUTF8"),
}
SYMBOLS = {symbol: lib for lib, markers in SYMBOL_MARKERS.items() for symbol in markers}
UNIQUE_MARKERS = {
    "zlib": {"zlibVersion"}, "zlib-ng": {"zlibng_version", "zng_deflate"}, "libpng": {"png_get_libpng_ver"},
    "libjpeg-turbo": {"tj3Init", "jsimd_can_idct_islow"},
    "libwebp": set(SYMBOL_MARKERS["libwebp"]), "libsharpyuv": {"SharpYuvGetVersion"},
    "libtiff": {"TIFFGetVersion"},
    "boringssl": {"SSL_CTX_set_grease_enabled", "SSL_CTX_set_permute_extensions"},
    "expat": {"XML_ExpatVersion"}, "sqlite": {"sqlite3_libversion"},
    "libxml2": {"xmlParserVersion"}, "libxslt": {"xsltLibxsltVersion", "xsltEngineVersion", "exsltRegisterAll"},
    "freetype": {"FT_Library_Version"}, "harfbuzz": {"hb_version_string"},
    "libcurl": {"curl_version_info"}, "libarchive": {"archive_version_string"},
    "bzip2": {"BZ2_bzlibVersion"}, "xz": {"lzma_version_string"}, "zstd": {"ZSTD_versionString"},
    "lz4": {"LZ4_versionString"}, "brotli": {"BrotliDecoderVersion", "BrotliEncoderVersion", "BrotliGetDictionary"},
    "openblas": set(SYMBOL_MARKERS["openblas"][:-1]), "gmp": {"__gmp_version"},
    "libyaml": {"yaml_get_version_string"}, "pcre": {"pcre_version"},
    "pcre2": {"pcre2_config_8"}, "libuv": {"uv_version_string"}, "icu": {"u_getVersion"},
}
ABI_RELEASE_SUFFIX = {"zlib", "xz", "zstd", "lz4", "brotli", "libarchive", "libpng"}
PACKED_VERSIONS = {"libxml2": {"xmlParserVersion"}, "libxslt": {"xsltLibxsltVersion", "xsltEngineVersion"}}
DOTTED_VERSIONS = {"gmp": {"__gmp_version"}, "sqlite": {"sqlite3_version"}}
VERSION_FUNCTIONS = {
    "zlib": ("zlibVersion",),
    "zlib-ng": ("zlibng_version",),
    "expat": ("XML_ExpatVersion",),
    "sqlite": ("sqlite3_libversion",),
    "harfbuzz": ("hb_version_string",),
    "xz": ("lzma_version_string",),
    "zstd": ("ZSTD_versionString",),
    "lz4": ("LZ4_versionString",),
    "libyaml": ("yaml_get_version_string",),
    "pcre": ("pcre_version",),
    "libuv": ("uv_version_string",),
}
WEBP_VERSIONS = ("WebPGetDecoderVersion", "WebPGetEncoderVersion", "WebPGetDemuxVersion", "WebPGetMuxVersion")
PACKED_VERSION_FUNCTIONS = {"libwebp": WEBP_VERSIONS, "libsharpyuv": ("SharpYuvGetVersion",)}
VERSION_SYMBOLS = set().union(*PACKED_VERSIONS.values(), *DOTTED_VERSIONS.values(),
                             *VERSION_FUNCTIONS.values(), *PACKED_VERSION_FUNCTIONS.values(), {"FT_New_Library"})
SQLITE_ID = re.compile(rb"(?:^|\x00)[12][0-9]{3}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2} [0-9a-f]{40,64}\x00")
BORING_SOURCE = re.compile(rb"(?:^|\x00)(?:[^\x00\r\n]{0,160}/)?boringssl(?:-with-bazel)?/(?:src/)?crypto/[^\x00\r\n]+\.(?:c|cc)\x00")
BARE_VERSION = re.compile(rb"(?:^|\x00)" + VERSION + rb"(?=\x00|$)")
PYTHON_API = re.compile(r"^_?Py(?:Init_|Module_|Object_|Err_|Long_|Unicode_|Tuple_|Type_|Capsule_)")
RUST_SYMBOL = re.compile(r"rust_begin_unwind|__rust_(?:alloc|dealloc|start_panic|drop_panic)|rust_eh_personality|"
                         r"core::panicking|(?:4core\d+panicking|3std\d+panicking|panic_fmt)|"
                         r"_R[NC]v.*(?:4core|3std|5alloc)")
HAS_GLIBCXX = re.compile(r"__glibcxx_assert_fail|__replacement_assert")
HAS_LIBCPP = re.compile(r"__libcpp_verbose_abort|__libcpp_assertion_handler|__libcpp_hardening")


def elf_strings(section):
    return [s.decode("utf-8", "replace") for s in section.data().split(b"\0") if s] if section else []


def fortified_imports(imports):
    return sorted(name for name in imports if name.endswith("_chk"))


def elf_language(section_names, comments, symbols, needed, has_go_buildinfo):
    evidence = defaultdict(list)
    if ".rustc" in section_names:
        evidence["rust"].append(".rustc")
    for name in (".go.buildinfo", ".gopclntab", ".note.go.buildid"):
        if name in section_names:
            evidence["go"].append(name)
    if has_go_buildinfo and ".go.buildinfo" not in section_names:
        evidence["go"].append("Go buildinfo magic")
    for language, match in (
        ("rust", RUST_SYMBOL.search),
        ("go", lambda name: name.startswith(("runtime.goexit", "runtime.main", "runtime.buildVersion"))),
        ("zig", lambda name: name.startswith(("std.start.", "std.debug.panic", "zig_panic", "__zig_panic"))),
        ("fortran", lambda name: name.startswith(("_gfortran_", "_FortranA"))),
        ("c_cpp", lambda name: name.startswith(("__gxx_personality_v0", "__cxa_throw"))),
    ):
        if symbol := min((name for name in symbols if match(name)), default=None):
            evidence[language].append(f"symbol {symbol}")
    for dependency in needed:
        if dependency.startswith(("libgfortran", "libflang")):
            evidence["fortran"].append(f"NEEDED {dependency}")
        if dependency.startswith(("libstdc++", "libc++.")):
            evidence["c_cpp"].append(f"NEEDED {dependency}")
    for comment in comments:
        for language, pattern in (("rust", r"\brustc\b"), ("zig", r"\bzig\b"),
                                  ("fortran", r"\b(?:gfortran|flang)\b")):
            if re.search(pattern, comment, re.IGNORECASE):
                evidence[language].append(f".comment {comment}")
    if not evidence:
        for comment in comments:
            if re.search(r"\b(?:GCC|clang|GNU C(?:\+\+)?|Intel\(R\) C)\b", comment, re.IGNORECASE):
                evidence["c_cpp"].append(f".comment {comment}")
        if symbol := min((name for name in symbols if PYTHON_API.match(name)), default=None):
            evidence["c_cpp"].append(f"Python C API symbol {symbol}")
    if not evidence:
        return "unknown", []
    language = next(iter(evidence)) if len(evidence) == 1 else "mixed"
    return language, [{"language": key, "evidence": value} for key, value in sorted(evidence.items())]


def gnu_properties(elf, sections, segments):
    if elf["e_machine"] not in {"EM_X86_64", "EM_386"}:
        return 0
    note_section = sections.get(".note.gnu.property")
    if note_section is not None:
        sources = [note_section]
    else:
        sources = [segment for segment in segments if segment["p_type"] == "PT_NOTE"]
    flags = None
    for source in sources:
        for note in source.iter_notes():
            if note["n_name"] != "GNU" or note["n_type"] != "NT_GNU_PROPERTY_TYPE_0":
                continue
            for prop in note["n_desc"]:
                if prop["pr_type"] in ("GNU_PROPERTY_X86_FEATURE_1_AND", 0xc0000002) and prop["pr_datasz"] == 4:
                    flags = prop["pr_data"] if flags is None else flags & prop["pr_data"]
    return flags or 0


def read_elf(stream, row):
    elf = ELFFile(stream)
    row.update(elf_type=str(elf["e_type"]).removeprefix("ET_"), machine=elf["e_machine"])
    for offset, count, size in ((elf["e_shoff"], elf.num_sections(), elf["e_shentsize"]),
                                (elf["e_phoff"], elf.num_segments(), elf["e_phentsize"])):
        if count and offset + count * size > row["size"]:
            raise ValueError("ELF header table extends past end of file")
    sections = {section.name: section for section in elf.iter_sections()}
    segments = list(elf.iter_segments())
    for section in sections.values():
        if section["sh_type"] != "SHT_NOBITS" and section["sh_offset"] + section["sh_size"] > row["size"]:
            raise ValueError(f"ELF section {section.name!r} extends past end of file")
    for segment in segments:
        if segment["p_offset"] + segment["p_filesz"] > row["size"]:
            raise ValueError(f"ELF segment {segment['p_type']} extends past end of file")
    types = {segment["p_type"] for segment in segments}
    dynamic = next((segment for segment in segments if isinstance(segment, DynamicSegment)), None)
    tags = defaultdict(list)
    if dynamic is not None:
        for entry in dynamic.iter_tags():
            tags[entry["d_tag"]].append(entry)
    bind_now = bool("DT_BIND_NOW" in tags or any(tag["d_val"] & 8 for tag in tags["DT_FLAGS"])
                    or any(tag["d_val"] & 1 for tag in tags["DT_FLAGS_1"]))
    soname = next((tag.soname for tag in tags["DT_SONAME"]), None)
    needed = [tag.needed for tag in tags["DT_NEEDED"]]
    stacks = [segment for segment in segments if segment["p_type"] == "PT_GNU_STACK"]
    execstack = any(segment["p_flags"] & 1 for segment in stacks)
    relro = "none"
    if "PT_GNU_RELRO" in types:
        relro = "full" if bind_now else "partial"
    imports = set()
    symbols = set()
    defined = set()
    locations = {}
    function_count = 0
    tables = [section for section in sections.values() if isinstance(section, SymbolTableSection)]
    dynamic_table = any(table["sh_type"] == "SHT_DYNSYM" for table in tables)
    if not dynamic_table and dynamic is not None and tags["DT_SYMTAB"]:
        tables.append(dynamic)
    for table in tables:
        for symbol in table.iter_symbols():
            function_count += symbol["st_info"]["type"] == "STT_FUNC"
            if not symbol.name:
                continue
            name = symbol.name.split("@", 1)[0]
            symbols.add(name)
            if symbol["st_shndx"] == "SHN_UNDEF":
                if table is dynamic or table["sh_type"] == "SHT_DYNSYM":
                    if symbol["st_info"]["type"] in {"STT_FUNC", "STT_NOTYPE", "STT_LOOS"}:
                        imports.add(name)
            else:
                defined.add(name)
                if name in VERSION_SYMBOLS:
                    locations[name] = symbol.entry
    executable = row["elf_type"] == "EXEC" or (row["elf_type"] == "DYN" and (
        any(tag["d_val"] & 0x08000000 for tag in tags["DT_FLAGS_1"])
        or "DT_DEBUG" in tags or ("PT_INTERP" in types and soname is None and "__so_start" not in defined)
    ))
    checked = fortified_imports(imports)
    other_checked = sorted(imports & FORTIFY_OTHER)
    fortifiable = sorted(imports & FORTIFIABLE)
    present = checked or other_checked
    if present:
        status = "partial" if fortifiable else "fortified"
    else:
        status = "unfortified" if fortifiable else "not_applicable"
    comments = elf_strings(sections.get(".comment"))
    data_sections = [
        section for name, section in sections.items()
        if name.startswith((".rodata", ".srodata", ".data.rel.ro", ".data", ".rdata"))
        and section["sh_type"] == "SHT_PROGBITS"
    ]
    if data_sections:
        data = [section.data() for section in data_sections]
    else:
        data = [segment.data() for segment in segments
                if segment["p_type"] == "PT_LOAD" and not segment["p_flags"] & 2]
    language, evidence = elf_language(sections, comments, symbols, needed, any(
        b"\xff Go buildinf:" in blob for blob in data
    ))
    cet = gnu_properties(elf, sections, segments)
    row.update(
        is_shared_object=row["elf_type"] == "DYN" and not executable, soname=soname, needed=needed,
        language=language, language_evidence=evidence, compiler_comments=comments,
        gcc_switches=elf_strings(sections.get(".GCC.command.line")), canary=bool(symbols & CANARY),
        fortify_chk_imports=checked, fortify_other_imports=other_checked,
        fortifiable_imports=fortifiable, fortify_status=status,
        relro=relro, bind_now=bind_now, nx=bool(stacks) and not execstack, execstack=execstack,
        pie=(row["elf_type"] == "DYN") if executable else None,
        rpath=next((tag.rpath for tag in tags["DT_RPATH"]), None),
        runpath=next((tag.runpath for tag in tags["DT_RUNPATH"]), None),
        cet_ibt=bool(cet & 1), cet_shstk=bool(cet & 2),
        glibcxx_assertions_hint=any(map(HAS_GLIBCXX.search, symbols)),
        libcpp_hardening_hint=any(map(HAS_LIBCPP.search, symbols)),
        stripped=not any(section["sh_type"] == "SHT_SYMTAB" for section in tables if section is not dynamic),
        function_count=function_count, text_size=sections[".text"]["sh_size"] if ".text" in sections else None,
    )
    versions = elf_symbol_versions(elf, locations)
    return detect_libraries(row["path"], soname, data, defined, versions, needed)


def elf_symbol_versions(elf, locations):
    def read_value(address, size):
        offset = next(elf.address_offsets(address, size), None)
        if offset is None:
            return b""
        elf.stream.seek(offset)
        return elf.stream.read(size)

    versions = {}
    order = "little" if elf.little_endian else "big"
    for lib, markers in PACKED_VERSIONS.items():
        for name in sorted(markers & locations.keys()):
            symbol = locations[name]
            if symbol["st_size"] == 4:
                value = read_value(symbol["st_value"], 4)
                number = int.from_bytes(value, order)
            else:
                pointer_size = elf.elfclass // 8
                pointer = read_value(symbol["st_value"], pointer_size)
                raw = read_value(int.from_bytes(pointer, order), 16).split(b"\0", 1)[0]
                number = int(raw) if raw.isdigit() else 0
            if 10000 <= number < 1000000:
                versions[lib] = f"{number // 10000}.{number // 100 % 100}.{number % 100}"
                break
    for lib, markers in DOTTED_VERSIONS.items():
        for name in sorted(markers & locations.keys()):
            symbol = locations[name]
            address = symbol["st_value"]
            if name == "__gmp_version":
                address = int.from_bytes(read_value(address, elf.elfclass // 8), order)
            value = read_value(address, 32).split(b"\0", 1)[0]
            if re.fullmatch(VERSION, value):
                versions[lib] = value.decode("ascii")
                break
    if elf["e_machine"] == "EM_X86_64":
        for lib, markers in VERSION_FUNCTIONS.items():
            for name in markers:
                symbol = locations.get(name)
                if symbol is None or symbol["st_info"]["type"] != "STT_FUNC":
                    continue
                address = symbol["st_value"]
                instructions = read_value(address, min(symbol["st_size"], 12))
                body = instructions.removeprefix(b"\xf3\x0f\x1e\xfa")
                if body.startswith(b"\x48\x8d\x05") and body[7:8] == b"\xc3":
                    displacement = struct.unpack_from("<i", body, 3)[0]
                    target = address + len(instructions) - len(body) + 7 + displacement
                    value = read_value(target, 64).split(b"\0", 1)[0]
                    if lib == "expat":
                        value = value.removeprefix(b"expat_")
                    if lib == "pcre":
                        value = value.split(b" ", 1)[0]
                    if re.fullmatch(VERSION, value):
                        versions[lib] = value.decode("ascii")
                        break
        for lib, markers in PACKED_VERSION_FUNCTIONS.items():
            for name in markers:
                symbol = locations.get(name)
                if symbol is None or symbol["st_info"]["type"] != "STT_FUNC":
                    continue
                instructions = read_value(symbol["st_value"], min(symbol["st_size"], 10))
                body = instructions.removeprefix(b"\xf3\x0f\x1e\xfa")
                if body.startswith(b"\xb8") and body[5:6] == b"\xc3":
                    value = int.from_bytes(body[1:5], "little")
                    if lib == "libsharpyuv":
                        major, minor, patch = value >> 24, (value >> 16) & 255, value & 65535
                    else:
                        if value >> 24:
                            continue
                        major, minor, patch = value >> 16, (value >> 8) & 255, value & 255
                    versions[lib] = f"{major}.{minor}.{patch}"
                    break
        freetype = locations.get("FT_New_Library")
        if freetype is not None and freetype["st_info"]["type"] == "STT_FUNC":
            address = freetype["st_value"]
            body = read_value(address, min(freetype["st_size"], 512))
            write = re.search(rb"\x48\x8b\x05(.{4})\x48\x89[\x18-\x1f]"
                              rb"\xc7[\x40-\x47]\x10(.{4})\x48\x89[\x40-\x47]\x08", body, re.DOTALL)
            if write:
                target = address + write.start() + 7 + int.from_bytes(write[1], "little", signed=True)
                value = read_value(target, 8)
                if len(value) == 8:
                    major, minor, patch = struct.unpack("<III", value + write[2])
                    if major in (2, 3) and minor < 100 and patch < 100:
                        versions["freetype"] = f"{major}.{minor}.{patch}"
    return versions


def pe_machine(value):
    return pefile.MACHINE_TYPE.get(value, f"0x{value:04x}").removeprefix("IMAGE_FILE_MACHINE_")


def read_pe(stream, row):
    image = pefile.PE(data=stream.read(), fast_load=True)
    image.parse_data_directories(directories=[
        pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_LOAD_CONFIG"],
        pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_DEBUG"],
        pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_EXPORT"],
    ])
    flags = image.OPTIONAL_HEADER.DllCharacteristics
    machine = image.FILE_HEADER.Machine
    config = getattr(getattr(image, "DIRECTORY_ENTRY_LOAD_CONFIG", None), "struct", None)
    cet = any(
        entry.struct.Type == 20 and entry.struct.SizeOfData >= 2 and
        (int.from_bytes(image.__data__[entry.struct.PointerToRawData:entry.struct.PointerToRawData + 2], "little") & 1)
        for entry in getattr(image, "DIRECTORY_ENTRY_DEBUG", [])
    )
    row.update(
        machine=pe_machine(machine), dynamic_base=bool(flags & 0x40), high_entropy_va=bool(flags & 0x20),
        nx_compat=bool(flags & 0x100), guard_cf=bool(getattr(config, "GuardFlags", 0) & 0x100),
        gs_cookie=bool(getattr(config, "SecurityCookie", 0)),
        safeseh=(bool(getattr(config, "SEHandlerTable", 0) and getattr(config, "SEHandlerCount", 0))
                 if machine == 0x14c else None),
        seh=not bool(flags & 0x400), no_seh=bool(flags & 0x400), cet_compat=cet,
    )
    exports = getattr(image, "DIRECTORY_ENTRY_EXPORT", None)
    name = exports.name.decode("utf-8", "replace") if exports and exports.name else None
    defined = {entry.name.decode("utf-8", "replace") for entry in exports.symbols
               if entry.name and not entry.forwarder} if exports else set()
    data = [section.get_data() for section in image.sections
            if section.Name.rstrip(b"\0").startswith((b".rdata", b".data"))]
    return detect_libraries(row["path"], name, data, defined, {})


def read_mach(stream, row):
    image = lief.MachO.parse(stream)
    if image is None or not len(image):
        raise ValueError("cannot parse Mach-O")
    slices = []
    libraries = {}
    for binary in image:
        header = binary.header
        imports = {symbol.name for symbol in binary.imported_symbols}
        arm64e = header.cpu_type.name == "ARM64" and (header.cpu_subtype & 0xffffff) == 2
        slices.append(dict(
            machine=header.cpu_type.name, canary="___stack_chk_fail" in imports,
            fortify_chk_imports=fortified_imports(imports), pie=header.has(lief.MachO.Header.FLAGS.PIE),
            arm64e=arm64e, pointer_auth=arm64e, code_signature=binary.has_code_signature,
        ))
        install_name = next((command.name for command in binary.libraries
                             if command.command.name == "ID_DYLIB"), None)
        defined = {symbol.name.removeprefix("_") for symbol in binary.symbols
                   if symbol.type == lief.MachO.Symbol.TYPE.SECTION}
        data = [bytes(section.content) for section in binary.sections
                if section.name in {"__const", "__cstring", "__data", "__rodata"}]
        for hit in detect_libraries(row["path"], install_name, data, defined, {}):
            key = hit["lib"], hit["lib_version"]
            if key not in libraries or detection_rank(hit) > detection_rank(libraries[key]):
                libraries[key] = hit
    row.update(
        machine=slices[0]["machine"] if len(slices) == 1 else "universal",
        fortify_chk_imports=sorted({name for item in slices for name in item["fortify_chk_imports"]}),
        slices=slices,
    )
    for field in ("canary", "pie", "arm64e", "pointer_auth", "code_signature"):
        row[field] = all(item[field] for item in slices)
    return list(libraries.values())


def library_name(name):
    if not name:
        return None, None
    match = LIB_NAME.fullmatch(Path(name).name)
    if match is None:
        return None, None
    lib = next(lib for index, lib in enumerate(LIBRARIES) if match[f"lib{index}"] is not None)
    suffix = match["so"] or match["dylib"] or match["dll"]
    if lib not in ABI_RELEASE_SUFFIX or (suffix and suffix.count(".") < 2):
        suffix = None
    return lib, suffix


def detection_rank(hit):
    return (("low", "medium", "high").index(hit["confidence"]), hit["lib_version"] is not None,
            ("filename", "symbol", "soname", "version_string").index(hit["evidence"]))


def detect_libraries(path, soname, data, defined, known_versions, needed=()):
    named, soname_version = library_name(soname)
    filename, filename_version = library_name(path)
    primary = named or filename
    version_hits = defaultdict(set)
    symbol_hits = defaultdict(set)
    for symbol in defined:
        canonical = symbol if symbol in SYMBOLS else re.sub(r"_[0-9]{2,3}$", "", symbol)
        if lib := SYMBOLS.get(canonical):
            symbol_hits[lib].add(canonical)
    dependencies = {library_name(dependency)[0] for dependency in needed}
    for lib, pattern in VERSION_PATTERNS.items():
        if lib in dependencies and lib != primary and not symbol_hits.get(lib):
            continue
        if lib == "zlib-ng" and "zlib" in dependencies and lib != primary and not symbol_hits.get(lib):
            continue
        for blob in data:
            for match in pattern.finditer(blob):
                version = next(group for group in match.groups() if group is not None).decode("ascii")
                version_hits[lib].add(version)
    if primary == "sqlite" or symbol_hits["sqlite"]:
        for blob in data:
            for match in SQLITE_ID.finditer(blob):
                nearby = blob[max(0, match.start() - 64):match.end() + 64]
                candidates = set(BARE_VERSION.findall(nearby))
                if len(candidates) == 1:
                    version_hits["sqlite"].add(candidates.pop().decode("ascii"))
    boringssl_source = any(BORING_SOURCE.search(blob) for blob in data)
    if boringssl_source or symbol_hits["boringssl"] & UNIQUE_MARKERS["boringssl"]:
        if "openssl" not in version_hits:
            symbol_hits.pop("openssl", None)
    if (primary == "zlib" or symbol_hits["zlib"]) and any(ZLIB_NG_COMPAT.search(blob) for blob in data):
        symbol_hits["zlib-ng"].update(symbol_hits["zlib"])
        if "zlib" in known_versions:
            known_versions["zlib-ng"] = known_versions.pop("zlib")
        if primary == "zlib":
            primary = "zlib-ng"
    if "zlib-ng" in version_hits or primary == "zlib-ng" or symbol_hits["zlib-ng"]:
        if "zlib" not in version_hits:
            symbol_hits.pop("zlib", None)
            if primary == "zlib":
                primary = "zlib-ng"
    if "libjpeg-turbo" in version_hits or primary == "libjpeg-turbo" or symbol_hits["libjpeg-turbo"]:
        symbol_hits.pop("libjpeg", None)
        if primary == "libjpeg":
            primary = "libjpeg-turbo"
    if primary == "boringssl":
        symbol_hits.pop("openssl", None)
    candidates = set(version_hits) | set(known_versions) | set(symbol_hits) | {primary}
    if boringssl_source:
        candidates.add("boringssl")
    for lib in candidates:
        if lib is None:
            continue
        versions = version_hits.get(lib, set())
        markers = symbol_hits.get(lib, set())
        strong_symbol = len(markers) >= 2 or bool(markers & UNIQUE_MARKERS.get(lib, set()))
        version = known_versions.get(lib)
        if version is not None:
            evidence, confidence = "symbol", "high"
        elif len(versions) == 1:
            version = next(iter(versions))
            if lib == "bzip2" and lib != primary and not strong_symbol:
                continue
            evidence = "version_string"
            confidence = "high" if lib == primary or strong_symbol else "medium"
        elif lib == primary:
            version = None
            if lib == named:
                version = soname_version
            if version is None and lib == filename:
                version = filename_version
            if lib == "libpng" and version and version.startswith("16."):
                version = "1.6." + version.split(".")[1]
            evidence, confidence = ("soname", "high") if named else ("filename", "low")
        elif strong_symbol:
            evidence, confidence = "symbol", "medium"
        elif lib == "boringssl" and boringssl_source:
            evidence, confidence = "version_string", "medium"
        else:
            continue
        yield dict(lib=lib, lib_version=version, evidence=evidence, confidence=confidence)


def binary_format(stream, size):
    magic = stream.read(4)
    if magic == b"\x7fELF":
        return "elf"
    if magic[:2] == b"MZ":
        if size < 64:
            return None
        stream.seek(0x3c)
        offset = int.from_bytes(stream.read(4), "little")
        if 64 <= offset <= size - 4:
            stream.seek(offset)
            if stream.read(4) == b"PE\0\0":
                return "pe"
        return None
    if magic in MACH_MAGICS:
        if magic == b"\xca\xfe\xba\xbe":
            count = int.from_bytes(stream.read(4), "big")
            if count > 64:
                return None
        return "mach_o"
    return None


def scan_file(path, root, metadata):
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode):
            return None, []
        kind = binary_format(stream, info.st_size)
        if kind is None:
            return None, []
        stream.seek(0)
        identity = dict(metadata, path=path.relative_to(root).as_posix(),
                        sha256=hashlib.file_digest(stream, "sha256").hexdigest())
        row = dict(identity, size=info.st_size, format=kind, is_elf=kind == "elf",
                   is_pe=kind == "pe", is_macho=kind == "mach_o", parse_error=None)
        readers = {"elf": (read_elf, ELF_DEFAULTS), "pe": (read_pe, PE_DEFAULTS),
                   "mach_o": (read_mach, MACH_DEFAULTS)}
        reader, defaults = readers[kind]
        row.update(defaults)
        stream.seek(0)
        try:
            libs = sorted(reader(stream, row), key=lambda hit: (hit["lib"], hit["lib_version"] or ""))
        except Exception as error:
            row["parse_error"] = f"{type(error).__name__}: {error}"[:500]
            libs = []
        return row, [dict(identity, **hit) for hit in libs]


def append_jsonl(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as output:
        fcntl.flock(output, fcntl.LOCK_EX)
        for row in rows:
            output.write(json.dumps(row, ensure_ascii=True) + "\n")
        output.flush()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--ecosystem", required=True, choices=("pypi", "npm"))
    parser.add_argument("--package", required=True)
    parser.add_argument("--version", required=True)
    parser.add_argument("--artifact", required=True)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--out-elf", type=Path, required=True)
    parser.add_argument("--out-libs", type=Path, required=True)
    args = parser.parse_args()
    if not args.root.is_dir():
        parser.error(f"root is not a directory: {args.root}")
    metadata = {field: getattr(args, field) for field in ("ecosystem", "package", "version", "artifact")}
    lief.logging.disable()
    binaries = []
    libraries = []
    for directory, subdirs, files in os.walk(args.root):
        subdirs.sort()
        for name in sorted(files):
            path = Path(directory, name)
            try:
                if not stat.S_ISREG(path.lstat().st_mode):
                    continue
                row, libs = scan_file(path, args.root, metadata)
            except OSError as error:
                print(f"{path}: {error}", file=sys.stderr)
                continue
            if row is not None:
                binaries.append(row)
                libraries.extend(libs)
    append_jsonl(args.out_elf, binaries)
    append_jsonl(args.out_libs, libraries)


if __name__ == "__main__":
    main()
