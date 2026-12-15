"""One command per call. No expansion, pipes or process execution."""
import json
import math
import shlex
from dataclasses import dataclass
from typing import Any


class CommandError(ValueError):
    """A correctable error in the model's input."""


@dataclass(frozen=True)
class Help:
    text: str
    call_id: str | None = None


@dataclass(frozen=True)
class Call:
    name: str
    arguments: dict[str, Any]
    call_id: str | None = None
    server: str | None = None


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise CommandError(f"Repeated JSON field {key!r}. Supply it once.")
        result[key] = value
    return result


def _finite(value):
    number = float(value)
    if not math.isfinite(number):
        raise CommandError("Use finite JSON numbers.")
    return number


def decode(text):
    try:
        return json.loads(text, object_pairs_hook=_unique,
                          parse_float=_finite, parse_constant=_finite)
    except (ValueError, RecursionError) as exc:
        if isinstance(exc, CommandError):
            raise
        raise CommandError("Expected valid JSON. Quote nested JSON with single quotes.") from exc


def unpack(raw):
    if isinstance(raw, str):
        return raw, None
    if not isinstance(raw, dict):
        raise CommandError("Pass a command string or a tool call dictionary.")
    if "command" in raw:
        body, call_id = raw, None
    else:
        fn = raw.get("function", raw)
        if not isinstance(fn, dict) or fn.get("name") != "aru":
            raise CommandError("Expected a call to aru.")
        body = fn.get("arguments")
        if isinstance(body, str):
            body = decode(body)
        call_id = raw.get("call_id", raw.get("id"))
    if not isinstance(body, dict) or set(body) != {"command"} or not isinstance(body["command"], str):
        raise CommandError('Expected {"command":"aru --help"}.')
    return body["command"], call_id


def arguments(tail, schema):
    if tail.startswith("{"):
        return decode(tail)
    try:
        words = shlex.split(tail)
    except ValueError as exc:
        raise CommandError("Unclosed quote. You can also pass a JSON object.") from exc
    if len(words) == 1 and words[0].startswith("{"):
        return decode(words[0])
    props = schema.get("properties", {})
    result = {}
    it = iter(words)
    for flag in it:
        key, sep, value = flag[2:].partition("=")
        if not flag.startswith("--") or key not in props:
            raise CommandError(f"Unknown flag {flag!r}. Available fields: {', '.join(props)}.")
        if key in result:
            raise CommandError(f"Repeated --{key}. Supply it once.")
        if not sep:
            value = next(it, None)
            if value is None or value.startswith("--"):
                raise CommandError(f"Missing --{key} value. Use --{key}=VALUE for leading dashes.")
        field = props[key]
        kind = field.get("type") if isinstance(field, dict) else None
        if kind == "string" or (isinstance(field, dict) and kind is None and
                                field.get("enum") and all(isinstance(v, str) for v in field["enum"])):
            result[key] = value
        else:
            result[key] = decode(value)
    return result
