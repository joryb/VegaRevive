"""Build a deterministic evidence graph from checked-in firmware analyses."""

import csv
from hashlib import sha256
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
ANALYSIS = ROOT / "analysis"
ARCHIVE = ANALYSIS / "rea-wx9100"
DATA = ANALYSIS / "phase3"
EDK = "https://github.com/tianocore/edk2/blob/46548b1adac82211d8d11da12dd914f41e7aa775/MdePkg/Include/"
ATOM = "https://github.com/torvalds/linux/blob/adc218676eef25575469234709c2d87185ca223a/drivers/gpu/drm/amd/amdgpu/atom.c"
ROM = "2008f3ee301577348e030fe1d746b22a8a40cba35cc0439580aa64ea9de5837a"
MI = "9d00a3517f5dc998684237dca314df52bee1d0f1d04d082b2bf928351c2b8f26"
CALL = re.compile(r"\b(FUN_[a-fA-F0-9_]+)\s*\(")
LINE = re.compile(r"^\s*([a-f0-9]{4}):\s+([a-f0-9]+)\s+(.*)$", re.M)
PROTOCOLS = {
    "0xc18": ("GraphicsOutput", "9042a9de-23dc-4a38-96fb-7aded080516a"),
    "0xc28": ("EdidDiscovered", "1c0c34f6-d380-41fa-a049-8ad06c1a66aa"),
    "0xc38": ("EdidActive", "bd8c1056-9f36-44ec-92a8-a6337f817986"),
    "0xc48": ("DevicePath", "09576e91-6d3f-11d2-8e39-00a0c969723b"),
    "0xc58": ("PciIo", "4cf5b200-68b8-4ca5-9eec-b23e3f50029a"),
}
ANNOTATIONS = {
    "0x14e4": ("efi_entry_setup", "PE entry point; caches system/boot service pointers and issues indirect protocol installation calls.", "Boot-services ABI correlation", ["EFI image handle", "EFI system table"], None),
    "0x22ac": ("install_or_update_child_display_protocols", "Registers device path and EDID Discovered; conditionally installs GOP and opens PCI I/O. Error branches clear output state.", "REA references, instruction and ABI correlation", ["driver context (inferred)", "device path context (inferred)", "display state (inferred)"], "status flag"),
    "0x2050": ("remove_or_update_child_display_protocols", "References GOP and EDID Discovered at the indirect uninstall service. Walks child states and clears flags after successful retirement.", "REA references and ABI correlation", None, None),
    "0x273c": ("publish_active_edid", "Selects an EDID pointer and buffer length and installs the Active EDID protocol. Selection and copy semantics are data-flow candidates.", "Saved pseudocode, GUID and ABI correlation", ["child display state (inferred)"], None),
    "0x26dc": ("remove_active_edid", "Uninstalls the Active EDID protocol and clears state on successful status.", "REA reference and ABI correlation", None, "EFI status candidate"),
    "0x5298": ("select_display_record_for_data_helper", "Chooses a display record directly or by enumeration, then invokes 0x530c.", "REA callees and saved pseudocode", ["record selector", "buffer pointer", "mode byte"], None),
}


def project_path(path):
    return path.relative_to(ROOT.parent).as_posix()


def read_json(path):
    return json.loads(path.read_text())


def node(artifact, address, architecture, symbol, payload, evidence):
    return {
        "id": f"{artifact}:{address}", "address": address, "architecture": architecture,
        "source_rom_sha256": MI if artifact == "mi25-atom" else ROM,
        "payload_sha256": payload, "original_identifier": symbol, "proposed_name": None,
        "inputs": None, "outputs": None, "referenced_registers": [], "referenced_tables": [],
        "called_functions": [], "known_callers": [], "evidence": [project_path(evidence)],
        "confidence": "inventory", "unknown_behavior": ["hardware behavior and unobserved indirect flow"],
    }


def file_checked(base, entry):
    relative = entry["relative_path"]
    path = (base / relative).resolve()
    if not path.is_relative_to(base.resolve()) or sha256(path.read_bytes()).hexdigest() != entry["sha256"]:
        raise ValueError(f"decompilation export identity mismatch: {relative}")
    return path


def native_inventory(nodes, edges):
    for scope, arch in (("uefi", "x86_64"), ("psp-arm-zero", "ARM32"), ("psp-arm", "ARM32")):
        base = ARCHIVE / scope
        index = base / "decompile-index.json"
        source = read_json(index)
        names = {item["name"]: f"{scope}:{item['address']}" for item in source["functions"]}
        for item in source["functions"]:
            path = file_checked(base, item) if item["status"] == "written" else index
            rec = node(scope, item["address"], arch, item["name"], source["target_sha256"], path)
            nodes[rec["id"]] = rec
            if item["status"] != "written":
                rec["unknown_behavior"].append("no written pseudocode")
                continue
            body = re.sub(r"(?m)^//.*$", "", path.read_text())
            # Before the opening brace is the function declaration.
            for symbol in sorted(set(CALL.findall(body.partition("{")[2]))):
                if symbol in names:
                    edges.append({"from": rec["id"], "to": names[symbol], "kind": "decompiler_call_candidate",
                                  "evidence": project_path(path)})
    base = ARCHIVE / "legacy"
    index = base / "functions.tsv"
    with index.open() as handle:
        rows = list(csv.DictReader(handle, delimiter="\t"))
    names = {row["name"]: f"legacy:{row['address']}" for row in rows}
    for row in rows:
        path = base / f"rom_{int(row['rom_offset'], 16):04x}.c"
        if not path.exists():
            path = index
        rec = node("legacy", row["address"], "x86_16", row["name"], None, path)
        rec["address_domain"] = "Ghidra segmented x86 address"
        rec["rom_offset"] = int(row["rom_offset"], 16)
        nodes[rec["id"]] = rec
        if path != index:
            body = re.sub(r"(?m)^//.*$", "", path.read_text())
            for symbol in sorted(set(CALL.findall(body.partition("{")[2]))):
                if symbol in names:
                    edges.append({"from": rec["id"], "to": names[symbol], "kind": "decompiler_call_candidate",
                                  "evidence": project_path(path)})


def atom_inventory(nodes, edges):
    for label, prefix in (("wx9100", "wx-atom"), ("mi25-community", "mi25-atom")):
        index = ANALYSIS / "phase2" / f"{label}.json"
        atom = read_json(index)["atom"]
        by_index = {}
        for row in atom["command_tables"]:
            address = hex(row["offset"])
            path = (ARCHIVE / "atombios" / f"command-{row['index']:02x}-{row['offset']:04x}.txt"
                    if prefix == "wx-atom" else ANALYSIS / "phase2" / f"{label}-asic-init.txt"
                    if row["index"] == 0 else index)
            if not path.exists():
                path = index
            rec = node(prefix, address, "ATOM-bytecode", f"table[{row['index']:02x}]", None, path)
            rec.update(address_domain="ROM file offset", revision=row["revision"],
                       table_index=row["index"], proposed_name=None if row["name"].startswith("table_") else row["name"])
            by_index[row["index"]] = (rec, path)
            nodes[rec["id"]] = rec
        for rec, path in by_index.values():
            if path == index:
                rec["unknown_behavior"].append("command body inventory only")
                continue
            registers = set()
            for row in LINE.finditer(path.read_text()):
                relative, encoded, disassembly = row.groups()
                loc = rec["address"] + "+" + relative
                if disassembly.startswith("CALL_TABLE") and len(encoded) == 4 and encoded[:2] == "52":
                    target = int(encoded[2:], 16)
                    if target in by_index:
                        edges.append({"from": rec["id"], "to": by_index[target][0]["id"],
                                      "kind": "atom_call_table", "site": loc, "evidence": project_path(path)})
                    else:
                        rec["unknown_behavior"].append(f"missing CALL_TABLE slot {target:#x} at +{relative}")
                elif disassembly.startswith("SET_DATA_BLOCK") and len(encoded) == 4 and encoded[:2] == "66":
                    rec["referenced_tables"].append({"kind": "ATOM data selector", "index": int(encoded[2:], 16),
                                                     "site": loc, "label_status": "unresolved by instruction alone"})
                registers.update(int(value, 16) for value in re.findall(r"\breg\[([a-f0-9]+)\]", disassembly))
            rec["referenced_registers"] = [{"encoding": hex(r), "meaning": None,
                                             "space": "ATOM register operand; effective port unresolved"}
                                            for r in sorted(registers)]
    phy = nodes["wx-atom:0xa890"]
    phy["referenced_tables"].append({"kind": "ATOM data table member", "index": 0x1c,
                                    "member_offset": 0x0a, "name": "VRAM_Info.mc_phyinit",
                                    "site": "0xa890+0039..0043", "confidence": "layout_correlated"})
    indirect = nodes["wx-atom:0xbea6"]
    indirect["referenced_registers"] += [
        {"encoding": "0x15c88", "observed_role": "indirect selector", "meaning": None,
         "site": "0xbea6+00b8..00d5"},
        {"encoding": "0x15c89", "observed_role": "indirect value", "meaning": None,
         "site": "0xbea6+00b8..00d5"},
    ]
    indirect["unknown_behavior"].append("selector zero's physical destination and meaning of toggled value bit 15")


def rea_overlay(nodes, edges):
    source = DATA / "rea-gop-evidence.json"
    records = read_json(source)["records"]
    xrefs = {}
    for item in records:
        operation, params, values = item["operation"], item["parameters"], item["normalized_result"]
        if operation in ("procedure_callers", "procedure_callees") and isinstance(values, list):
            selected = f"uefi:{params['procedure']}"
            for addr in values:
                other = f"uefi:{addr}"
                a, b = (selected, other) if operation == "procedure_callees" else (other, selected)
                if a in nodes and b in nodes:
                    edges.append({"from": a, "to": b, "kind": "rea_resolved_call",
                                  "evidence": item["evidence_id"]})
        elif operation == "xrefs" and params.get("address") in PROTOCOLS:
            xrefs[params["address"]] = {"sites": values, "evidence_id": item["evidence_id"]}
    for addr, annotation in ANNOTATIONS.items():
        name, behavior, evidence, inputs, outputs = annotation
        rec = nodes[f"uefi:{addr}"]
        rec.update(proposed_name=name, behavior=behavior, confidence="inferred_semantics",
                   inputs=inputs, outputs=outputs, interpretation_evidence=evidence)
        rec["evidence"] += [project_path(source), EDK + "Uefi/UefiSpec.h"]
    for addr, names in {"0x22ac": ("0xc18","0xc28","0xc48","0xc58"), "0x2050": ("0xc18","0xc28","0xc48","0xc58"),
                         "0x273c": ("0xc38",), "0x26dc": ("0xc38",)}.items():
        nodes[f"uefi:{addr}"]["referenced_tables"] += [
            {"kind": "UEFI protocol GUID", "address": key, "guid": PROTOCOLS[key][1],
             "evidence": EDK + f"Protocol/{PROTOCOLS[key][0]}.h"} for key in names]
    return {addr: {"name": info[0], "guid": info[1], **xrefs.get(addr, {}),
                   "source": EDK + f"Protocol/{info[0]}.h"} for addr, info in PROTOCOLS.items()}


def build():
    nodes, edges = {}, []
    native_inventory(nodes, edges)
    atom_inventory(nodes, edges)
    protocols = rea_overlay(nodes, edges)
    confirmed = {(e["from"], e["to"]) for e in edges if e["kind"] == "rea_resolved_call"}
    edges = [e for e in edges if e["kind"] != "decompiler_call_candidate" or (e["from"], e["to"]) not in confirmed]
    edges.sort(key=lambda e: (e["from"], e["to"], e["kind"], e.get("site", ""), e["evidence"]))
    for entry in edges:
        called = nodes[entry["from"]]["called_functions"]
        callers = nodes[entry["to"]]["known_callers"]
        if entry["to"] not in called:
            called.append(entry["to"])
        if entry["from"] not in callers:
            callers.append(entry["from"])
    return {
        "schema_version": 1, "nodes": list(nodes.values()), "edges": edges,
        "protocol_guid_references": protocols, "atom_interpreter_source": ATOM,
        "unresolved_queue": [
            {"node": "wx-atom:0x9c50", "question": "Which source-level init path runs under each board strap and flags?"},
            {"node": "mi25-atom:0x9f34", "question": "What consumes the board-specific parameters and PHY setting?"},
            {"node": "uefi:0x530c", "question": "Identify exact AUX/I2C transports, register names and device routing."},
            {"node": "uefi:0x1828", "question": "Recover driver binding Supported conditions and PCI ID dependencies."},
            {"node": "psp-arm-zero:0xefc", "question": "Resolve conditional computed jump targets without guessing MMIO semantics."},
        ],
        "limitations": ["The two ARM mappings are alternative views of the same payload.",
                        "Decompiler-text edges are candidates. A partial or empty direct graph does not exclude computed calls.",
                        "ATOM interpreter traces use exact decoded CALL_TABLE indices; AtomDis's legacy labels are not adopted.",
                        "Static protocol registration is neither physical MiniDP routing nor successful target execution."],
    }


if __name__ == "__main__":
    print(json.dumps(build(), indent=2))
