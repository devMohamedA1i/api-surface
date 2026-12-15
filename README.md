# dev-api-surface

Extracts public Python module symbols (functions, classes, methods, `__all__`) via AST and diffs releases for accidental breaking changes. A Python package for developer tooling, ASTs, code generators, and linters that runs locally, with a test suite designed to pass completely offline.

## Problem

Public APIs break accidentally when someone renames a function or changes a signature. This tool snapshots the surface and diffs releases, flagging removals and signature changes as breaking.

## Quickstart

1. Install:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

2. Extract a snapshot:

```bash
dev-api-surface extract mypackage/api.py --output surface.json
```

3. Diff snapshots in CI:

```bash
dev-api-surface diff old.json new.json --fail-on-breaking
```

## Architecture

Extraction walks top-level AST definitions (skipping `_`-private names; `__all__` filters when present) and records parameter lists per function/method. The diff classifies removals, kind changes, and signature changes as breaking; additions are safe.

## Usage

```python
from dev_api_surface import extract_surface, diff_surfaces

surface = extract_surface(source)
print(sorted(surface["symbols"]))
```

CLI commands: `extract SOURCE [--output FILE]` and `diff OLD NEW [--json] [--fail-on-breaking]`.

## License

Apache-2.0. See [LICENSE](LICENSE).
