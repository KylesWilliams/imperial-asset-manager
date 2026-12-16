"""Read-only addon asset inventory and declared dependency checks."""
import argparse
import hashlib
import json
import re
from pathlib import Path, PurePosixPath
from vmt_scan import scan_materials

CATEGORIES = {"models", "materials", "sound", "maps", "particles", "resource", "lua"}
WORKSHOP_ID = re.compile(r"[1-9][0-9]{0,19}\Z")

def inventory(root):
    root = Path(root)
    if not root.is_dir():
        raise ValueError("addon directory does not exist")
    rows = []
    for category in sorted(CATEGORIES):
        base = root / category
        if base.is_symlink() or not base.is_dir():
            continue
        for path in sorted(base.rglob("*")):
            relative = path.relative_to(root)
            if any(p.startswith(".") for p in relative.parts):
                continue
            if any((root / Path(*relative.parts[:i])).is_symlink() for i in range(1,len(relative.parts)+1)):
                continue
            if path.is_file():
                rows.append({"path":relative.as_posix(),"category":category,"bytes":path.stat().st_size})
    return rows


def duplicate_files(root, rows):
    """Hash same-size candidates only; report identical byte streams, never delete."""
    root = Path(root).resolve()
    sizes = {}
    for row in rows:
        sizes.setdefault(row["bytes"], []).append(row["path"])
    groups = {}
    for size, paths in sorted(sizes.items()):
        if len(paths) < 2:
            continue
        for relative in paths:
            path = root / relative
            if not path.resolve().is_relative_to(root) or path.is_symlink():
                raise ValueError("asset path changed during scan")
            digest = hashlib.sha256()
            with path.open("rb") as stream:
                for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                    digest.update(chunk)
            groups.setdefault((size, digest.hexdigest()), []).append(relative)
    return [{"bytes_each": size, "sha256": digest, "paths": sorted(paths),
             "potential_redundant_bytes": size * (len(paths) - 1)}
            for (size, digest), paths in sorted(groups.items()) if len(paths) > 1]


def category_summary(rows):
    result = {}
    for row in rows:
        summary = result.setdefault(row["category"], {"files": 0, "bytes": 0})
        summary["files"] += 1
        summary["bytes"] += row["bytes"]
    return result

def audit(root, manifest, *, duplicates=False, materials=False):
    rows = inventory(root)
    known = {row["path"] for row in rows}
    if not isinstance(manifest, dict):
        raise ValueError("manifest must be an object")
    required = manifest.get("required_files", [])
    dependencies = manifest.get("workshop_dependencies", [])
    if not isinstance(required,list) or not isinstance(dependencies,list):
        raise ValueError("required_files and workshop_dependencies must be arrays")
    for path in required:
        if not isinstance(path,str) or not path or "\\" in path or any(p in ("",".","..") for p in path.split("/")) or PurePosixPath(path).is_absolute():
            raise ValueError("invalid required path")
    for wid in dependencies:
        if not isinstance(wid,str) or not WORKSHOP_ID.fullmatch(wid):
            raise ValueError("workshop IDs must be positive decimal strings")
    by_case = {}
    for row in rows:
        by_case.setdefault(row["path"].casefold(),[]).append(row["path"])
    report = {"files":rows,"total_bytes":sum(row["bytes"] for row in rows),
            "missing_files":sorted(set(required)-known),
            "case_collisions":[v for v in by_case.values() if len(v)>1],
            "declared_workshop_dependencies":sorted(set(dependencies)),
            "categories": category_summary(rows)}
    if duplicates:
        report["duplicate_files"] = duplicate_files(root, rows)
    if materials:
        report["material_scan"] = scan_materials(root, rows)
    return report

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("root",type=Path)
    p.add_argument("--manifest",type=Path)
    p.add_argument("--duplicates", action="store_true", help="Hash same-size assets to find byte-identical files")
    p.add_argument("--materials", action="store_true", help="Scan literal VMT texture references")
    args=p.parse_args(argv)
    try:
        manifest=json.loads(args.manifest.read_text(encoding="utf-8")) if args.manifest else {}
        report=audit(args.root,manifest,duplicates=args.duplicates,materials=args.materials)
        print(json.dumps(report,indent=2))
        return int(bool(report["missing_files"] or report["case_collisions"]))
    except (OSError,ValueError) as e:
        p.exit(2,f"error: {e}\n")

if __name__=="__main__":
    raise SystemExit(main())
