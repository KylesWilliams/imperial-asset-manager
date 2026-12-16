"""Read-only addon asset inventory and declared dependency checks."""
import argparse
import json
import re
from pathlib import Path, PurePosixPath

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

def audit(root, manifest):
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
    return {"files":rows,"total_bytes":sum(row["bytes"] for row in rows),
            "missing_files":sorted(set(required)-known),
            "case_collisions":[v for v in by_case.values() if len(v)>1],
            "declared_workshop_dependencies":sorted(set(dependencies))}

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("root",type=Path)
    p.add_argument("--manifest",type=Path)
    args=p.parse_args(argv)
    try:
        manifest=json.loads(args.manifest.read_text(encoding="utf-8")) if args.manifest else {}
        report=audit(args.root,manifest)
        print(json.dumps(report,indent=2))
        return int(bool(report["missing_files"] or report["case_collisions"]))
    except (OSError,ValueError) as e:
        p.exit(2,f"error: {e}\n")

if __name__=="__main__":
    raise SystemExit(main())
