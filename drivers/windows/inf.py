"""Parse bounded INF models and installation dependencies, retaining source sections."""

import csv
import re

PCI = re.compile(r"PCI\\VEN_[0-9A-F]{4}&DEV_[0-9A-F]{4}(?:&[A-Z0-9_]+)*", re.I)


def split(text):
    return [v.strip().strip('"') for v in next(csv.reader([text], skipinitialspace=True))]


def sections(raw):
    if len(raw) > 16 * 1024**2:
        raise ValueError("INF exceeds input limit")
    text = raw.decode("utf-16") if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else raw.decode("utf-8-sig", errors="replace")
    result, current, pending = {}, None, ""
    for number, physical in enumerate(text.splitlines(), 1):
        # Semicolons inside quoted strings are literal.
        quote, line = False, ""
        for char in physical:
            if char == '"':
                quote = not quote
            if char == ";" and not quote:
                break
            line += char
        line = pending + line.strip()
        if line.endswith("\\"):
            pending = line[:-1]
            continue
        pending = ""
        if not line:
            continue
        if line.startswith("[") and line.endswith("]"):
            current = line[1:-1].strip().casefold()
            result.setdefault(current, [])
        elif current:
            key, equal, value = line.partition("=")
            result[current].append({"line": number, "key": key.strip(), "value": value.strip() if equal else None})
    if pending:
        raise ValueError("unterminated INF continuation")
    return result


def inspect(raw):
    groups = sections(raw)
    strings = {}
    for row in groups.get("strings", []):
        strings[row["key"].casefold()] = row["value"].strip('"') if row["value"] else ""
    def expand(value):
        return re.sub(r"%([^%]+)%", lambda m: strings.get(m[1].casefold(), m[0]), value).strip('"')

    version = {r["key"].casefold(): expand(r["value"] or "") for r in groups.get("version", [])}
    allowed = set()
    manufacturers = []
    for row in groups.get("manufacturer", []):
        if row["value"] is None:
            continue
        fields = split(row["value"])
        if not fields or not fields[0]:
            continue
        base, *decorations = fields
        names = [base + "." + d for d in decorations] if decorations else [base]
        allowed.update(n.casefold() for n in names)
        manufacturers.append({"name": expand(row["key"]), "base": base, "decorations": decorations})
    models = []
    for section in sorted(allowed):
        for row in groups.get(section, []):
            if row["value"] is None:
                continue
            fields = split(row["value"])
            ids = [i.upper() for i in fields[1:] if PCI.fullmatch(i)]
            if ids:
                models.append({"section": section, "line": row["line"], "description": expand(row["key"]),
                               "install_section": fields[0], "hardware_ids": ids})
    dependencies = []
    for section, rows in groups.items():
        for row in rows:
            if row["key"].casefold() in ("addservice", "servicebinary", "dependonservice", "include", "needs", "copyfiles"):
                dependencies.append({"section": section, **row})
    return {"version": version, "manufacturers": manufacturers, "models": models, "dependencies": dependencies,
            "catalogs": {k: v for k, v in version.items() if k.startswith("catalogfile")},
            "limitations": ["OS decorations are retained as constraints. Windows SetupAPI must select eligibility.",
                            "Localized Strings sections and decorated install expansion require Windows validation."]}


def match(document, hardware_id):
    value = hardware_id.upper()
    if not PCI.fullmatch(value):
        raise ValueError("provide a complete PCI hardware ID")
    keys = [part.split("_", 1)[0] for part in value.split("&")]
    if len(keys) != len(set(keys)):
        raise ValueError("duplicate PCI hardware ID components")
    matches = []
    for model in document["models"]:
        for candidate in model["hardware_ids"]:
            components = set(value.split("&"))
            needed = set(candidate.split("&"))
            if needed <= components:
                matches.append({**model, "matched_id": candidate, "specificity": candidate.count("&"),
                                "status": "INF_COMPONENT_MATCH", "driver_initialization": "NOT_RUN",
                                "pnp_rank": "NOT_RUN; compare against actual Windows HardwareIds and CompatibleIds"})
    return sorted(matches, key=lambda x: (-x["specificity"], x["section"], x["line"]))
