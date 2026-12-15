import json
import re
from copy import deepcopy

from jsonschema import Draft202012Validator, ValidationError
from jsonschema.validators import validator_for
from referencing import Registry
from referencing.exceptions import Unresolvable

from .protocol import Call, CommandError, Help, arguments, unpack

_WORD = re.compile(r"[\w][\w.-]*")
_EMPTY = {"type": "object", "properties": {}, "additionalProperties": False}


def _compact(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def _kind(field):
    if isinstance(field, dict):
        if "enum" in field and len(_compact(field["enum"])) < 48:
            return _compact(field["enum"])
        if isinstance(field.get("type"), str):
            return field["type"]
    return "JSON"


def _key_option(name, field):
    if not isinstance(field, dict):
        return False
    return (field.get("type") == "boolean" or bool(field.get("enum"))
            or re.sub("[-_]", "", name).lower() in {
                "query", "filter", "mode", "scope", "format", "direction", "range", "target"})


def _signature(schema, detail, chosen=None):
    fields = schema.get("properties", {})
    required = schema.get("required", [])
    if any(not _WORD.fullmatch(k) for k in fields) or any(k not in fields for k in required):
        return "{JSON}"
    flags = [f"--{k} {_kind(fields[k])}" for k in required]
    optional = [k for k in fields if k not in required]
    shown = [k for k in optional if (k in chosen if chosen is not None else
             detail == "full" or (detail == "key" and _key_option(k, fields[k])))]
    if optional:
        items = [f"--{k} {_kind(fields[k])}" for k in shown]
        if len(shown) < len(optional):
            items.append("…")
        flags.append("[" + " ".join(items) + "]")
    if not fields and schema.get("additionalProperties") is not False:
        return "{JSON}"
    return " ".join(flags)


def _normalize(raw):
    if "inputSchema" in raw:
        spec, schema = raw, raw["inputSchema"]
    elif raw.get("type") == "function":
        spec = raw.get("function", raw)
        schema = spec.get("parameters", _EMPTY)
    else:
        raise ValueError("Expected an MCP tool or a function tool.")
    name = spec.get("name")
    if not isinstance(name, str) or not name:
        raise ValueError("Each tool needs a name.")
    if not isinstance(schema, dict) or schema.get("type", "object") != "object":
        raise ValueError(f"{name} needs an object schema.")
    cls = validator_for(schema, default=Draft202012Validator if "$schema" not in schema else None)
    if cls is None:
        raise ValueError(f"Unknown schema dialect for {name}.")
    cls.check_schema(schema)
    return name, spec.get("description") or "", cls(schema, registry=Registry())


class ToolCLI:
    """Snapshot one request's tools. Recheck live permissions before execution."""

    def __init__(self, tools, *, aliases=None, hints=None, guidance=None, expanded=(), server=None,
                 detail="compact", visible=None):
        if detail not in ("compact", "full", "key"):
            raise ValueError("Expected detail compact, full or key.")
        visible = dict(visible or {})
        aliases, hints = dict(aliases or {}), dict(hints or {})
        expanded = set(expanded)
        self._routes = {}
        self._server = server
        names = set()
        lines = []
        for raw in tools:
            name, description, validator = _normalize(deepcopy(raw))
            path = aliases.get(name, name)
            if not isinstance(path, str) or not all(_WORD.fullmatch(w) for w in path.split(" ")):
                raise ValueError(f"Set a space-separated command alias for {name!r}.")
            if path.split()[0] == "aru":
                raise ValueError("The aru prefix is reserved. Choose another alias.")
            if name in names or path in self._routes:
                raise ValueError(f"Duplicate tool or command: {name!r}, {path!r}.")
            names.add(name)
            hint = hints.get(name)
            if hint is None:
                summary = " ".join(description.split())
                hint = summary if len(summary) <= 64 else summary[:63] + "…"
            if "\n" in hint or "\r" in hint:
                raise ValueError("Use single-line hints.")
            chosen = visible.get(name)
            if name in visible:
                optional = set(validator.schema.get("properties", {})) - set(validator.schema.get("required", []))
                if (name in expanded or not isinstance(chosen, (list, tuple))
                        or any(not isinstance(k, str) or k not in optional for k in chosen)):
                    raise ValueError(f"Set visible[{name!r}] to optional names only, without expanded.")
            sig = _signature(validator.schema, "full" if name in expanded else detail, chosen)
            line = " ".join(filter(None, [path, sig, "· " + hint if hint else ""]))
            self._routes[path] = (name, description, validator)
            lines.append(line)
        unknown = (aliases.keys() | hints.keys() | visible.keys() | expanded) - names
        if unknown:
            raise ValueError(f"Unknown tool configuration: {sorted(unknown)}")
        self._guidance = {}
        for path, note in (guidance or {}).items():
            if not any(p == path or p.startswith(path + " ") for p in self._routes):
                raise ValueError(f"Unknown guidance path: {path!r}. Use the visible command or group.")
            if not isinstance(note, str) or not note.strip() or len(note.splitlines()) != 1 or "\n" in note or "\r" in note:
                raise ValueError("Guidance must be a nonempty single line.")
            self._guidance[path] = note.strip()
        self.menu = self._with_guidance("", "\n".join(sorted(lines)))

    def _with_guidance(self, path, text):
        notes = [f"@{key} · {value}" for key, value in sorted(self._guidance.items())
                 if not path or key == path or key.startswith(path + " ") or path.startswith(key + " ")]
        return "\n".join([*notes, text])

    @property
    def tools(self):
        """Chat Completions function tools."""
        return [{"type": "function", "function": {k: v for k, v in fn.items() if k != "type"}}
                for fn in self.responses_tools]

    @property
    def responses_tools(self):
        """Flat Responses function tools."""
        if not self.menu:
            return []
        return [{
            "type": "function", "name": "aru",
            "description": (
                "One command: aru <action> --key value or aru <action> {JSON object}. "
                "Text may contain spaces. Quote literal flags. Arrays/objects use JSON. "
                "[…] optional fields. Use aru <group or action> --help if needed.\n" + self.menu
            ),
            "parameters": {"type": "object", "properties": {"command": {"type": "string"}},
                           "required": ["command"], "additionalProperties": False},
        }]

    def _help(self, path):
        if not path:
            return self.menu or "No tools available."
        if path in self._routes:
            _, description, validator = self._routes[path]
            return self._with_guidance(path, f"aru {path}\n{description}\n{_compact(validator.schema)}")
        group = sorted(f"{p} {_signature(v.schema, 'full')}".rstrip()
                       for p, (_, _, v) in self._routes.items() if p.startswith(path + " "))
        if not group:
            raise CommandError("Unknown action. Use aru --help for available commands.")
        return self._with_guidance(path, "\n".join(group))

    def parse(self, raw) -> Call | Help:
        text, call_id = unpack(raw)
        # Split the route only. Separators inside a flag value are user data.
        tail = re.sub(r"^aru(?:\s+|$)", "", text.strip(), count=1)
        words = []
        while tail:
            word = re.match(r"\S+", tail)
            if not word or not _WORD.fullmatch(word[0]):
                break
            words.append(word[0])
            tail = tail[word.end():].lstrip()
        path = " ".join(words)
        if tail == "--help" or (not tail and path not in self._routes):
            return Help(self._help(path), call_id)
        if path not in self._routes:
            raise CommandError("Unknown action. Use aru --help for available commands.")
        name, _, validator = self._routes[path]
        try:
            values = arguments(tail, validator.schema)
            validator.validate(values)
        except ValidationError as exc:
            raise CommandError(f"{exc.json_path}: {exc.message}. See aru {path} --help.") from exc
        except (Unresolvable, RecursionError) as exc:
            raise CommandError(f"Cannot resolve schema for {path}. Supply self-contained schemas.") from exc
        except CommandError as exc:
            raise CommandError(f"{exc} See aru {path} --help.") from exc
        return Call(name, values, call_id, self._server)
