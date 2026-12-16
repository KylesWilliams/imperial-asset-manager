# Imperial Asset Manager

[![CI](https://github.com/KylesWilliams/imperial-asset-manager/actions/workflows/tests.yml/badge.svg)](https://github.com/KylesWilliams/imperial-asset-manager/actions)

**v0.2.0 development preview · MIT · Python 3.10+**

Local, read-only inventory of recognized Garry's Mod content directories. Reports relative file names, sizes, case collisions and missing declared files. Records declared Workshop IDs without contacting Steam.

```sh
python asset_manager.py /path/to/addon
python asset_manager.py /path/to/addon --manifest examples/dependencies.json
python -m unittest discover -s tests -v
```

Exit code 0: no missing required files or case collisions; 1: issues found; 2: invalid input. This tool does not parse binary model dependencies, fetch Workshop items, verify ownership or prove distribution readiness. Review file names before sharing reports. CI configured; real-world asset validation pending.

Independent project, no private Imperial assets included.

## Asset size and duplicate analysis

Every audit includes category-level file counts and total bytes. Run `python asset_manager.py /path/to/addon --duplicates` to hash same-size files with SHA-256 and report byte-identical groups. Hashing is opt-in because large addons can be slow. Potential redundant bytes are informational: duplicate names may be required by the engine or other addons. No files are deleted or changed. Audit a stable directory that is not being edited during the scan.
