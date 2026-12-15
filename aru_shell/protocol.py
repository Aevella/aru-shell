"""One command per call. No expansion, pipes or process execution."""
import json
import math
import re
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


_SPACE = " \t\r\n"
_FLAG = re.compile(r"--([^=\s]+)(=?)")
_ALIAS = re.compile(r"[A-Za-z0-9]+(?:[-_][A-Za-z0-9]+)*")


def _near(a, b):
    """One edit or adjacent transposition. Suggestions never change a call."""
    if not a or not b or abs(len(a) - len(b)) > 1:
        return False
    if len(a) > len(b):
        a, b = b, a
    i = next((i for i, c in enumerate(a) if c != b[i]), len(a))
    if len(a) != len(b):
        return a[i:] == b[i+1:]
    return a[i+1:] == b[i+1:] or (a[i:i+2] == b[i:i+2][::-1] and a[i+2:] == b[i+2:])


def _resolve(key, props):
    if key in props:
        return key

    def fold(name):
        return re.sub("[-_]", "", name).lower() if _ALIAS.fullmatch(name) else None

    ref = fold(key)
    candidates = [name for name in props if ref and fold(name) == ref]
    if len(candidates) == 1:
        return candidates[0]
    kind = "Ambiguous" if candidates else "Unknown"
    near = [k for k in props if _near(ref, fold(k))] if not candidates else []
    if len(near) == 1:
        raise CommandError(f"Unknown flag --{key}. Did you mean --{near[0]}?")
    options = ", ".join("--" + k for k in candidates or props)
    raise CommandError(f"{kind} flag --{key}. Available: {options or 'use a JSON object'}.")


def _string(field):
    if not isinstance(field, dict):
        return False
    kind = field.get("type")
    return kind == "string" or (kind is None and bool(field.get("enum"))
                                and all(isinstance(v, str) for v in field["enum"]))


def _value(text, start, key, string):
    """Read to the next bare flag, retaining original whitespace and JSON syntax."""
    i = start
    out = []
    quote = ""
    raw_json = not string and text.startswith(("[", "{"), start)
    protected = text.startswith(("'", '"'), start)
    operator = False
    while i < len(text):
        c = text[i]
        if not quote and c in _SPACE:
            gap = i
            while i < len(text) and text[i] in _SPACE:
                i += 1
            if i == len(text) or text.startswith("--", i):
                break
            if not raw_json:
                if not string or protected:
                    raise CommandError(f"Unexpected text after --{key}. Use one value per flag.")
                if operator or "\n" in text[gap:i] or "\r" in text[gap:i] or text[i] in ";|&":
                    raise CommandError(f"Quote --{key} to include separators. Send one command per call.")
                if text[i] == "-" and i + 1 < len(text) and text[i+1].isalpha():
                    raise CommandError(f"Use --name for flags or quote all of --{key}.")
            out.append(text[gap:i])
            continue
        if c == "\\" and quote != "'":
            i += 1
            if i == len(text):
                raise CommandError(f"Dangling escape in --{key}. Use a JSON object.")
            if quote and text[i] not in ('"', "\\"):
                out.append("\\")
            out.append(text[i])
        elif quote:
            if c == quote:
                quote = ""
            else:
                out.append(c)
        elif c == "'" and i > start and text[i-1].isalnum() and text[i+1:i+2].isalnum():
            out.append(c)
        elif c in ("'", '"'):
            quote = c
        else:
            operator = operator or c in ";|&"
            out.append(c)
        i += 1
    if quote:
        # Only a single leading delimiter on a final plain phrase. Never
        # swallow another flag, escape, second quote or command separator.
        body = text[start+1:]
        if (string and protected and key.lower() in {"q","query","text","body","message","title","content"}
                and text[start] == quote and re.search(r"\S[ \t]+\S", body)
                and not re.search(r"""["'\\;|&\r\n]|(?:^|\s)-|[{}\[\]]""", body)):
            return body, i
        raise CommandError(f"Unclosed quote in --{key}. Close it or pass a JSON object.")
    value = text[start:i].rstrip(_SPACE) if raw_json else "".join(out)
    if string:
        return value, i
    try:
        return decode(value), i
    except CommandError as exc:
        raise CommandError(f"--{key}: {exc}") from exc


def arguments(tail, schema):
    if tail.startswith("{"):
        return decode(tail)
    if tail.startswith(("'", '"')):
        value, end = _value(tail, 0, "arguments", True)
        if end == len(tail) and value.startswith("{"):
            return decode(value)
        raise CommandError("Expected flags or a JSON object.")
    props = schema.get("properties", {})
    result = {}
    i = 0
    while i < len(tail):
        flag = _FLAG.match(tail, i)
        if not flag:
            raise CommandError("Expected --name value or a JSON object.")
        key = _resolve(flag[1], props)
        if key in result:
            raise CommandError(f"Repeated --{key}. Supply it once.")
        i = flag.end()
        if not flag[2]:
            while i < len(tail) and tail[i] in _SPACE:
                i += 1
            if i == len(tail) or tail.startswith("--", i):
                raise CommandError(f"Missing --{key} value. Use --{key}=VALUE for leading dashes.")
        elif i < len(tail) and tail[i] in _SPACE:
            # An explicit empty string must not absorb the following word.
            while i < len(tail) and tail[i] in _SPACE:
                i += 1
            if not tail.startswith("--", i) or not _string(props[key]):
                raise CommandError(f"Expected --{key}=VALUE or --{key} VALUE.")
            result[key] = ""
            continue
        result[key], i = _value(tail, i, key, _string(props[key]))
    return result
