"""CLI for dev-api-surface."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .core import diff_surfaces, extract_surface


def build_parser():
    p = argparse.ArgumentParser(
        prog="dev-api-surface", description="Extract and diff public API surfaces."
    )
    sub = p.add_subparsers(dest="command", required=True)
    ext = sub.add_parser("extract", help="extract a surface snapshot to JSON")
    ext.add_argument("source", type=Path)
    ext.add_argument("--output", "-o", type=Path)
    diff = sub.add_parser("diff", help="diff two surface snapshots")
    diff.add_argument("old", type=Path)
    diff.add_argument("new", type=Path)
    diff.add_argument("--json", action="store_true")
    diff.add_argument("--fail-on-breaking", action="store_true")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        if args.command == "extract":
            surface = extract_surface(
                args.source.read_text(encoding="utf-8"), module=args.source.stem
            )
            text = json.dumps(surface, indent=2)
            if args.output:
                args.output.write_text(text, encoding="utf-8")
                print(f"wrote {len(surface['symbols'])} symbols")
            else:
                print(text)
            return 0
        old = json.loads(args.old.read_text(encoding="utf-8"))
        new = json.loads(args.new.read_text(encoding="utf-8"))
        report = diff_surfaces(old, new)
        if args.json:
            print(json.dumps(report, indent=2))
        else:
            for change in report["changes"]:
                tag = "BREAKING" if change["breaking"] else "added"
                print(f"{tag} {change['change']} {change['symbol']}: {change['detail']}")
            print(f"breaking={report['breaking']}")
        return 1 if args.fail_on_breaking and not report["ok"] else 0
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
