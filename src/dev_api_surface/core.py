"""Public API surface extraction and breaking-change diffing."""

from __future__ import annotations

import ast
import inspect


def _signature(node):
    params = []
    for arg in node.args.posonlyargs + node.args.args:
        params.append(arg.arg)
    if node.args.vararg:
        params.append("*" + node.args.vararg.arg)
    for arg in node.args.kwonlyargs:
        params.append(arg.arg)
    if node.args.kwarg:
        params.append("**" + node.args.kwarg.arg)
    return params


def _public(name):
    return not name.startswith("_") or name == "__all__"


def extract_surface(source, module="<module>"):
    tree = ast.parse(source)
    symbols = {}
    exported = None
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == "__all__":
                    try:
                        exported = [
                            str(x.value) for x in node.value.elts if isinstance(x, ast.Constant)
                        ]
                    except Exception:
                        exported = None
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if _public(node.name):
                symbols[node.name] = {"kind": "function", "params": _signature(node)}
        elif isinstance(node, ast.ClassDef):
            if _public(node.name):
                methods = {}
                for sub in node.body:
                    if isinstance(sub, (ast.FunctionDef, ast.AsyncFunctionDef)) and _public(
                        sub.name
                    ):
                        methods[sub.name] = _signature(sub)
                symbols[node.name] = {"kind": "class", "methods": methods}
        elif (
            isinstance(node, ast.AnnAssign)
            and isinstance(node.target, ast.Name)
            and _public(node.target.id)
        ):
            symbols[node.target.id] = {"kind": "variable"}
    if exported:
        symbols = {k: v for k, v in symbols.items() if k in exported}
    return {"module": module, "symbols": symbols}


def diff_surfaces(old, new):
    old_symbols = old.get("symbols", {})
    new_symbols = new.get("symbols", {})
    changes = []
    for name in sorted(set(old_symbols) - set(new_symbols)):
        changes.append(
            {
                "change": "removed",
                "symbol": name,
                "breaking": True,
                "detail": "public symbol removed",
            }
        )
    for name in sorted(set(new_symbols) - set(old_symbols)):
        changes.append(
            {"change": "added", "symbol": name, "breaking": False, "detail": "public symbol added"}
        )
    for name in sorted(set(old_symbols) & set(new_symbols)):
        before, after = old_symbols[name], new_symbols[name]
        if before.get("kind") != after.get("kind"):
            changes.append(
                {
                    "change": "kind-changed",
                    "symbol": name,
                    "breaking": True,
                    "detail": f"{before.get('kind')} -> {after.get('kind')}",
                }
            )
            continue
        if before.get("kind") == "function":
            if before.get("params") != after.get("params"):
                changes.append(
                    {
                        "change": "signature-changed",
                        "symbol": name,
                        "breaking": True,
                        "detail": f"{before.get('params')} -> {after.get('params')}",
                    }
                )
        elif before.get("kind") == "class":
            for method in sorted(set(before.get("methods", {})) - set(after.get("methods", {}))):
                changes.append(
                    {
                        "change": "method-removed",
                        "symbol": f"{name}.{method}",
                        "breaking": True,
                        "detail": "public method removed",
                    }
                )
            for method in sorted(set(after.get("methods", {})) - set(before.get("methods", {}))):
                changes.append(
                    {
                        "change": "method-added",
                        "symbol": f"{name}.{method}",
                        "breaking": False,
                        "detail": "public method added",
                    }
                )
            for method in sorted(set(before.get("methods", {})) & set(after.get("methods", {}))):
                if before["methods"][method] != after["methods"][method]:
                    changes.append(
                        {
                            "change": "method-signature-changed",
                            "symbol": f"{name}.{method}",
                            "breaking": True,
                            "detail": f"{before['methods'][method]} -> {after['methods'][method]}",
                        }
                    )
    breaking = [c for c in changes if c["breaking"]]
    return {"ok": not breaking, "breaking": len(breaking), "changes": changes}


def extract_module(module):
    source = inspect.getsource(module)
    return extract_surface(source, module=getattr(module, "__name__", "<module>"))
