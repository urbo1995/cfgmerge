"""Merge layered JSON configs with optional TOML defaults."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

try:
    import tomllib
except ModuleNotFoundError:  # python < 3.11
    tomllib = None


class MergeError(Exception):
    """Raised when an input file cannot be read or parsed."""


def load_json(path):
    try:
        with Path(path).open("r", encoding="utf-8") as handle:
            return json.load(handle)
    except OSError as exc:
        raise MergeError(f"{path}: {exc.strerror}") from exc
    except json.JSONDecodeError as exc:
        raise MergeError(f"{path}: {exc.msg} at line {exc.lineno}") from exc


def load_toml(path):
    if tomllib is None:
        print(f"cfgmerge: skipping {path}: tomllib unavailable", file=sys.stderr)
        return {}
    try:
        with Path(path).open("rb") as handle:
            return tomllib.load(handle)
    except OSError as exc:
        raise MergeError(f"{path}: {exc.strerror}") from exc
    except tomllib.TOMLDecodeError as exc:
        raise MergeError(f"{path}: {exc}") from exc


def merge(base, overlay):
    """Deep merge overlay onto base; null removes a key."""
    if not isinstance(base, dict) or not isinstance(overlay, dict):
        return overlay
    result = dict(base)
    for key, value in overlay.items():
        if value is None:
            result.pop(key, None)
        elif key in result:
            result[key] = merge(result[key], value)
        else:
            result[key] = value
    return result


def merge_all(layers):
    result = {}
    for layer in layers:
        result = merge(result, layer)
    return result


def flatten(node, prefix=""):
    if not isinstance(node, dict):
        yield prefix, node
        return
    for key, value in node.items():
        path = f"{prefix}.{key}" if prefix else key
        if isinstance(value, dict):
            yield from flatten(value, path)
        else:
            yield path, value


def summary(layers, merged):
    leaves = dict(flatten(merged))
    print(f"cfgmerge: merged {len(layers)} layers, {len(leaves)} leaves", file=sys.stderr)
    for path in sorted(leaves):
        print(f"  {path}", file=sys.stderr)


def parse_args(argv):
    parser = argparse.ArgumentParser(prog="cfgmerge", description="Merge layered JSON configs.")
    parser.add_argument("inputs", nargs="+", metavar="FILE")
    parser.add_argument("-t", "--toml", action="append", default=[], metavar="FILE")
    parser.add_argument("-o", "--out", metavar="FILE")
    parser.add_argument("-c", "--compact", action="store_true")
    parser.add_argument("-q", "--quiet", action="store_true")
    return parser.parse_args(argv)


def render(data, compact):
    if compact:
        return json.dumps(data, sort_keys=True, separators=(",", ":"))
    return json.dumps(data, sort_keys=True, indent=2)


def main(argv=None):
    args = parse_args(sys.argv[1:] if argv is None else argv)
    try:
        layers = [load_toml(path) for path in args.toml]
        layers.extend(load_json(path) for path in args.inputs)
    except MergeError as exc:
        print(f"cfgmerge: {exc}", file=sys.stderr)
        return 2
    merged = merge_all(layers)
    text = render(merged, args.compact) + "\n"
    if args.out:
        try:
            Path(args.out).write_text(text, encoding="utf-8")
        except OSError as exc:
            print(f"cfgmerge: {args.out}: {exc.strerror}", file=sys.stderr)
            return 2
    else:
        sys.stdout.write(text)
    if not args.quiet:
        summary(layers, merged)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
