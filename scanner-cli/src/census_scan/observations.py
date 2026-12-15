from pathlib import PurePosixPath


def observation(value, evidence):
    state = "unknown" if value is None else "present" if value else "absent"
    return {"state": state, "evidence": evidence}


def inapplicable(reason):
    return {"state": "inapplicable", "evidence": reason}


def unknown(reason):
    return {"state": "unknown", "evidence": reason}


FEATURES = {
    "elf": ("relro_segment", "full_relro", "bind_now", "nx_stack", "pie", "stack_canary", "fortify_imports",
            "cet_ibt", "cet_shstk", "stack_clash", "auto_var_init"),
    "pe": ("dynamic_base", "high_entropy_va", "nx_compat", "guard_cf", "gs_cookie", "safeseh", "cet_compat"),
    "mach_o": ("pie", "stack_canary", "fortify_imports", "arm64e_abi", "code_signature"),
}


def elf_observations(raw):
    loaded = raw["has_load"] and raw["elf_type"] in {"DYN", "EXEC"}
    dynamic = loaded and raw["has_dynamic"]
    glibc = raw["libc_hint"] == "glibc"
    checked = raw["fortify_chk_imports"] or raw["fortify_other_imports"]
    if not loaded:
        fortify = inapplicable("No loadable executable or shared image")
    elif not raw["has_dynamic_symbols"]:
        fortify = unknown("No dynamic symbol table available")
    elif not glibc:
        fortify = (inapplicable("glibc import heuristic on musl") if raw["libc_hint"] == "musl"
                   else unknown("glibc linkage could not be established"))
    elif checked or raw["fortifiable_imports"]:
        fortify = observation(bool(checked), "glibc checked and candidate imports recorded in raw")
    else:
        fortify = inapplicable("No checked or candidate imports observed")
    canary = observation(
        raw["canary"] if raw["canary"] or raw["has_symbol_table"] else None,
        "Stack-check symbol markers in available symbol tables",
    )
    return {
        "relro_segment": observation(raw["has_relro_segment"], "PT_GNU_RELRO program header")
        if loaded else inapplicable("No loadable executable or shared image"),
        "full_relro": observation(raw["relro"] == "full", "PT_GNU_RELRO and immediate binding")
        if dynamic else inapplicable("No loadable dynamic image"),
        "bind_now": observation(raw["bind_now"], "DT_BIND_NOW, DF_BIND_NOW or DF_1_NOW")
        if dynamic and (raw["bind_now"] or raw["has_plt_relocations"])
        else inapplicable("No PLT relocations or immediate-binding marker"),
        "nx_stack": observation(raw["nx"] if raw["has_gnu_stack"] else None, "PT_GNU_STACK flags")
        if loaded else inapplicable("No loadable executable or shared image"),
        "pie": observation(raw["pie"], "Executable type, interpreter and dynamic tags")
        if loaded and raw["pie"] is not None else inapplicable("No executable image identified"),
        "stack_canary": canary if loaded else inapplicable("No loadable executable or shared image"),
        "fortify_imports": fortify,
        **{feature: (observation(raw[feature], "GNU_PROPERTY_X86_FEATURE_1_AND")
                    if loaded and raw["machine"] in {"EM_386", "EM_X86_64"}
                    else inapplicable("No loadable x86 image"))
           for feature in ("cet_ibt", "cet_shstk")},
        "stack_clash": unknown("No stack-probe instruction analysis"),
        "auto_var_init": unknown("No automatic variable initialization analysis"),
    }


def pe_observations(raw):
    checks = {
        key: observation(raw[key], evidence)
        for key, evidence in {
            "dynamic_base": "DllCharacteristics DYNAMIC_BASE",
            "high_entropy_va": "DllCharacteristics HIGH_ENTROPY_VA",
            "nx_compat": "DllCharacteristics NX_COMPAT",
            "guard_cf": "Load-config GuardFlags CF_INSTRUMENTED",
            "gs_cookie": "Load-config SecurityCookie",
            "safeseh": "Load-config SEHandlerTable and SEHandlerCount",
            "cet_compat": "Extended DLL characteristics debug entry",
        }.items()
    }
    if not raw["is_executable_image"]:
        return {key: inapplicable("No executable image") for key in checks}
    if raw["safeseh"] is None:
        checks["safeseh"] = inapplicable("SafeSEH checks apply to x86-32")
    if raw["bits"] != 64:
        checks["high_entropy_va"] = inapplicable("High-entropy VA applies to 64-bit images")
    if raw["machine"] not in {"I386", "AMD64"}:
        checks["cet_compat"] = inapplicable("CET compatibility applies to x86")
    return checks


def mach_observations(raw):
    linked = raw["file_type"] in {"EXECUTE", "DYLIB", "BUNDLE", "DYLINKER"}
    return {
        "pie": observation(raw["pie"], "MH_PIE flag")
        if raw["file_type"] == "EXECUTE" else inapplicable("Mach-O slice is not an executable"),
        "stack_canary": observation(raw["canary"], "Imported ___stack_chk_fail marker")
        if linked else inapplicable("No linked executable or shared image"),
        "fortify_imports": (observation(True, "Imported *_chk markers") if raw["fortify_chk_imports"]
                            else unknown("No checked imports observed and no Mach-O candidate-call analysis"))
        if linked else inapplicable("No linked executable or shared image"),
        "arm64e_abi": observation(raw["arm64e"], "ARM64 CPU subtype")
        if raw["machine"] == "ARM64" else inapplicable("No ARM64 slice"),
        "code_signature": observation(raw["code_signature"], "LC_CODE_SIGNATURE load command"),
    }


def producer_role(path, kind, raw):
    parts = PurePosixPath(path).parts
    filename = parts[-1]
    if raw.get("python_initializers"):
        return {"role": "python-extension", "evidence": raw["python_initializers"]}
    if filename.endswith(".node"):
        return {"role": "node-addon", "evidence": ["Member path ends in .node"]}
    if any(part.endswith(".libs") or part in {".libs", ".dylibs"} for part in parts[:-1]):
        return {"role": "bundled-library-candidate", "evidence": ["Member path uses a wheel library directory"]}
    if (kind == "elf" and raw.get("pie") is not None) or raw.get("file_type") == "EXECUTE":
        return {"role": "executable", "evidence": ["Executable image headers"]}
    if kind == "pe" and raw.get("is_executable_image") and not raw.get("is_dll"):
        return {"role": "executable", "evidence": ["PE executable image without IMAGE_FILE_DLL"]}
    if raw.get("is_shared_object") or raw.get("is_dll") or raw.get("file_type") == "DYLIB":
        return {"role": "shared-library", "evidence": ["Shared image headers"]}
    return {"role": "unknown", "evidence": []}
