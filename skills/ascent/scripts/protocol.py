"""Strict JSON, schema validation and portable evidence capture for ASCENT."""
import hashlib
import json
import math
import os
import re
import stat
from pathlib import Path


ASSETS = Path(__file__).resolve().parent.parent / "assets"
MAX_FILE = 16 * 1024 * 1024
MAX_TOTAL = 64 * 1024 * 1024


class Invalid(ValueError):
    pass


def pairs(items):
    result = {}
    for key, value in items:
        if key in result:
            raise Invalid(f"duplicate JSON property: {key}")
        result[key] = value
    return result


def parse(raw):
    def finite(value):
        number = float(value)
        if not math.isfinite(number):
            raise Invalid("non-finite JSON number")
        return number
    return json.loads(raw, object_pairs_hook=pairs, parse_float=finite,
                      parse_constant=finite)


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True,
                      allow_nan=False, separators=(",", ":"))


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def fingerprint(value):
    return digest(canonical(value).encode())


def validate_schema(value, rule, loc="$"):
    """Implement the vocabulary used by the two bundled JSON Schemas."""
    def check(ok, message):
        if not ok:
            raise Invalid(f"{loc}: {message}")
    kind = rule.get("type")
    types = {"integer": type(value) is int or
             (type(value) is float and value.is_integer()),
             "number": type(value) in (int, float), "string": isinstance(value, str),
             "object": isinstance(value, dict), "array": isinstance(value, list)}
    if kind:
        check(types[kind], f"expected {kind}")
    if "const" in rule:
        check(value == rule["const"], "unexpected version")
    if "enum" in rule:
        check(value in rule["enum"], f"expected one of {rule['enum']}")
    if "minimum" in rule:
        check(value >= rule["minimum"], "below minimum")
    if "exclusiveMinimum" in rule:
        check(value > rule["exclusiveMinimum"], "must exceed minimum")
    if "minLength" in rule:
        check(len(value) >= rule["minLength"], "string too short")
    if "maxLength" in rule:
        check(len(value) <= rule["maxLength"], "string too long")
    if "pattern" in rule:
        check(re.search(rule["pattern"], value), "pattern mismatch")
    if kind == "object":
        check(set(rule["required"]) <= value.keys(), "missing required properties " +
              str(sorted(set(rule["required"]) - value.keys())))
        check(rule.get("additionalProperties", True) or
              value.keys() <= rule["properties"].keys(), "unexpected properties")
        for key, child in value.items():
            validate_schema(child, rule["properties"][key], f"{loc}.{key}")
    if kind == "array":
        check(len(value) >= rule.get("minItems", 0), "too few items")
        if rule.get("uniqueItems"):
            check(len({canonical(v) for v in value}) == len(value), "duplicate items")
        for i, child in enumerate(value):
            validate_schema(child, rule["items"], f"{loc}[{i}]")


def components(name):
    parts = name.split("/")
    for part in parts:
        if (part in ("", ".", "..") or part.endswith((" ", ".")) or
                not re.fullmatch(r"[a-zA-Z0-9_. -]+", part) or
                re.fullmatch(r"CON|PRN|AUX|NUL|COM[0-9]|LPT[0-9]|CONIN\$|CONOUT\$|CLOCK\$",
                             part.split(".")[0].rstrip(), re.IGNORECASE)):
            raise Invalid(f"unsafe portable path: {name!r}")
    return parts


def validate_document(value, kind):
    schema = parse((ASSETS / f"{kind}.schema.json").read_bytes())
    validate_schema(value, schema)
    if kind == "contract":
        components(value["evaluator"]["path"])
    else:
        paths = ["/".join(components(a["path"])).casefold() for a in value["evidence"]]
        if len(set(paths)) != len(paths):
            raise Invalid("duplicate evidence path")
        all_paths = set(paths)
        for path in paths:
            parts = path.split("/")
            if any("/".join(parts[:i]) in all_paths for i in range(1, len(parts))):
                raise Invalid("file and directory paths conflict")
    return value


def capture(root, item):
    root = root.resolve(strict=True)
    path = root
    for part in components(item["path"]):
        path = path / part
        info = path.lstat()
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 1024:
            raise Invalid(f"linked evidence component: {item['path']}")
    if not path.resolve(strict=True).is_relative_to(root) or not stat.S_ISREG(info.st_mode):
        raise Invalid("artifact must be a regular file inside the evidence root")
    if info.st_size > MAX_FILE:
        raise Invalid("artifact exceeds 16 MiB")
    with path.open("rb") as stream:
        raw = stream.read(MAX_FILE + 1)
        if not os.path.samestat(info, os.fstat(stream.fileno())):
            raise Invalid("artifact changed while opening")
    if len(raw) > MAX_FILE or digest(raw) != item["sha256"]:
        raise Invalid(f"artifact size or SHA-256 mismatch: {item['path']}")
    return raw
