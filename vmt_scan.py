"""Conservative scan of common top-level VMT texture references."""
import re
from pathlib import Path

TEXTURE_KEYS = {"$basetexture", "$basetexture2", "$bumpmap", "$bumpmap2",
                "$detail", "$envmapmask", "$phongexponenttexture"}
TOKEN = re.compile(r'//[^\r\n]*|"(?:[^"\r\n])*"|[{}]|[^\s{}"]+')
SAFE = re.compile(r"[A-Za-z0-9_./ -]+\Z")


def texture_references(text):
    """Extract literal top-level texture paths; not a full KeyValues parser."""
    tokens = [m.group() for m in TOKEN.finditer(text) if not m.group().startswith("//")]
    refs = set()
    depth = 0
    for index, token in enumerate(tokens):
        if token == "{":
            depth += 1
            continue
        if token == "}":
            depth -= 1
            continue
        if depth != 1 or token.strip('"').lower() not in TEXTURE_KEYS or index + 1 == len(tokens):
            continue
        value = tokens[index + 1].strip('"').replace("\\", "/")
        if not SAFE.fullmatch(value) or any(part in ("", ".", "..") for part in value.split("/")):
            continue
        if value.casefold().startswith("materials/"):
            value = value[10:]
        if not value:
            continue
        if not value.lower().endswith(".vtf"):
            value += ".vtf"
        refs.add("materials/" + value)
    return sorted(refs)


def scan_materials(root, rows):
    """Read only inventory-listed VMT files; unresolved may be mounted content."""
    root = Path(root).resolve()
    known = {row["path"] for row in rows}
    by_case = {path.casefold() for path in known}
    report = []
    skipped = []
    for row in rows:
        relative = row["path"]
        if row["category"] != "materials" or not relative.lower().endswith(".vmt"):
            continue
        path = root / relative
        if not path.resolve().is_relative_to(root) or path.is_symlink():
            skipped.append({"path": relative, "reason": "path changed"})
            continue
        try:
            with path.open("rb") as stream:
                data = stream.read(1024 * 1024 + 1)
            if len(data) > 1024 * 1024:
                skipped.append({"path": relative, "reason": "exceeds 1 MiB scan limit"})
                continue
            refs = texture_references(data.decode("utf-8-sig"))
        except (OSError, UnicodeError):
            skipped.append({"path": relative, "reason": "cannot read UTF-8 material"})
            continue
        report.append({"path": relative, "references": refs,
                       "not_in_addon": [ref for ref in refs if ref.casefold() not in by_case],
                       "case_mismatches": [ref for ref in refs if ref not in known and ref.casefold() in by_case]})
    return {"materials": report, "skipped": skipped}
