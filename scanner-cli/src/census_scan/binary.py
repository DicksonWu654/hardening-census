from collections import defaultdict
from io import BytesIO
import re
import struct

from elftools.elf.dynamic import DynamicSegment
from elftools.elf.elffile import ELFFile
from elftools.elf.sections import SymbolTableSection
import lief
import pefile


lief.logging.disable()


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
FAT_MAGICS = {
    b"\xca\xfe\xba\xbe": (">", "IIIII"), b"\xbe\xba\xfe\xca": ("<", "IIIII"),
    b"\xca\xfe\xba\xbf": (">", "IIQQII"), b"\xbf\xba\xfe\xca": ("<", "IIQQII"),
}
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
    row.update(
        elf_type=str(elf["e_type"]).removeprefix("ET_"), machine=str(elf["e_machine"]),
        bits=elf.elfclass, endianness="little" if elf.little_endian else "big",
        os_abi=str(elf["e_ident"]["EI_OSABI"]),
    )
    for offset, count, size in ((elf["e_shoff"], elf.num_sections(), elf["e_shentsize"]),
                                (elf["e_phoff"], elf.num_segments(), elf["e_phentsize"])):
        if count and offset + count * size > row["size"]:
            raise ValueError("ELF header table extends past end of file")
    all_sections = list(elf.iter_sections())
    sections = {section.name: section for section in all_sections}
    segments = list(elf.iter_segments())
    for section in all_sections:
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
    function_count = 0
    tables = [section for section in all_sections if isinstance(section, SymbolTableSection)]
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
    sources = [(section["sh_offset"], section["sh_size"]) for section in data_sections]
    if not sources:
        sources = [(segment["p_offset"], segment["p_filesz"]) for segment in segments
                   if segment["p_type"] == "PT_LOAD" and not segment["p_flags"] & 2]
    data = stream.getvalue()
    has_go_buildinfo = any(data.find(b"\xff Go buildinf:", offset, offset + size) != -1
                           for offset, size in sources)
    language, evidence = elf_language(sections, comments, symbols, needed, has_go_buildinfo)
    cet = gnu_properties(elf, sections, segments)
    interpreter = next((segment.get_interp_name() for segment in segments
                        if segment["p_type"] == "PT_INTERP"), None)
    libc = None
    if any("ld-musl" in item or item.startswith("libc.musl-") for item in [*needed, interpreter or ""]):
        libc = "musl"
    elif "libc.so.6" in needed or interpreter and "ld-linux" in interpreter:
        libc = "glibc"
    row.update(
        is_shared_object=row["elf_type"] == "DYN" and not executable, soname=soname, needed=needed,
        interpreter=interpreter, libc_hint=libc, has_dynamic=dynamic is not None,
        has_plt_relocations=bool(tags["DT_JMPREL"] and any(tag["d_val"] for tag in tags["DT_PLTRELSZ"])),
        has_load="PT_LOAD" in types, has_gnu_stack=bool(stacks), has_relro_segment="PT_GNU_RELRO" in types,
        has_symbol_table=bool(tables), has_dynamic_symbols=dynamic_table or dynamic in tables,
        canary_symbols=sorted(symbols & CANARY),
        python_initializers=sorted(name for name in defined if name.startswith(("PyInit_", "PyInitU_"))),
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


def pe_machine(value):
    return pefile.MACHINE_TYPE.get(value, f"0x{value:04x}").removeprefix("IMAGE_FILE_MACHINE_")


def read_pe(stream, row):
    image = pefile.PE(data=stream.read(), fast_load=True)
    machine = image.FILE_HEADER.Machine
    row.update(
        machine=pe_machine(machine), bits=64 if image.PE_TYPE == 0x20B else 32,
        endianness="little", is_dll=image.is_dll(), is_executable_image=bool(image.FILE_HEADER.Characteristics & 2),
    )
    image.parse_data_directories(directories=[
        pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_LOAD_CONFIG"],
        pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_DEBUG"],
    ])
    flags = image.OPTIONAL_HEADER.DllCharacteristics
    config = getattr(getattr(image, "DIRECTORY_ENTRY_LOAD_CONFIG", None), "struct", None)
    extended = [entry.struct for entry in getattr(image, "DIRECTORY_ENTRY_DEBUG", []) if entry.struct.Type == 20]
    if any(entry.SizeOfData < 2 or entry.PointerToRawData + 2 > row["size"] for entry in extended):
        raise ValueError("PE extended DLL characteristics extend past the debug entry or file")
    cet = any(int.from_bytes(image.__data__[entry.PointerToRawData:entry.PointerToRawData + 2], "little") & 1
              for entry in extended)
    row.update(
        dll_characteristics=flags, guard_flags=getattr(config, "GuardFlags", None),
        dynamic_base=bool(flags & 0x40), high_entropy_va=bool(flags & 0x20),
        nx_compat=bool(flags & 0x100), guard_cf=bool(getattr(config, "GuardFlags", 0) & 0x100),
        gs_cookie=bool(getattr(config, "SecurityCookie", 0)),
        safeseh=(bool(getattr(config, "SEHandlerTable", 0) and getattr(config, "SEHandlerCount", 0))
                 if machine == 0x14c else None),
        seh=not bool(flags & 0x400), no_seh=bool(flags & 0x400), cet_compat=cet,
    )


def mach_slices(stream, size):
    magic = stream.read(4)
    if magic not in FAT_MAGICS:
        return [(0, size)]
    endian, layout = FAT_MAGICS[magic]
    count = int.from_bytes(stream.read(4), "big" if endian == ">" else "little")
    entry = struct.Struct(endian + layout)
    table_end = 8 + count * entry.size
    if not 1 <= count <= 64 or table_end > size:
        raise ValueError("invalid universal Mach-O slice table")
    ranges = []
    architectures = set()
    for _ in range(count):
        cpu, subtype, offset, length, *_ = entry.unpack(stream.read(entry.size))
        if (cpu, subtype & 0xffffff) in architectures or length < 28 or offset < table_end or offset + length > size:
            raise ValueError("invalid or duplicate universal Mach-O slice")
        architectures.add((cpu, subtype & 0xffffff))
        ranges.append((offset, length))
    end = table_end
    for offset, length in sorted(ranges):
        if offset < end:
            raise ValueError("overlapping universal Mach-O slices")
        end = offset + length
    return ranges


def read_mach(stream, row, offset, length):
    stream.seek(offset)
    data = stream.read(length)
    magic = data[:4]
    if magic not in MACH_MAGICS - FAT_MAGICS.keys():
        raise ValueError("invalid thin Mach-O magic")
    image = lief.MachO.parse(BytesIO(data))
    if image is None or len(image) != 1:
        raise ValueError("cannot parse Mach-O slice")
    binary = image.at(0)
    header = binary.header
    imports = {symbol.name for symbol in binary.imported_symbols}
    subtype = header.cpu_subtype & 0xffffff
    row.update(
        machine=header.cpu_type.name, cpu_subtype=subtype, raw_cpu_subtype=header.cpu_subtype,
        bits=64 if magic in {b"\xfe\xed\xfa\xcf", b"\xcf\xfa\xed\xfe"} else 32,
        endianness="big" if magic[0] == 0xfe else "little", file_type=header.file_type.name,
        slice_offset=offset, slice_size=length, header_flags=header.flags,
        canary="___stack_chk_fail" in imports, fortify_chk_imports=fortified_imports(imports),
        pie=header.has(lief.MachO.Header.FLAGS.PIE), arm64e=header.cpu_type.name == "ARM64" and subtype == 2,
        code_signature=binary.has_code_signature,
    )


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
        if magic == b"\xca\xfe\xba\xbe" and int.from_bytes(stream.read(4), "big") > 64:
            return None
        return "mach_o"
    return None
