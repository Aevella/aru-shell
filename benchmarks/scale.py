"""Offline catalog scaling. No API or model calls."""
import json
from tiktoken import get_encoding
from aru_shell import ToolCLI
from discovery import Discovery

enc = get_encoding("o200k_base")


def size(rows):
    return len(enc.encode_ordinary(json.dumps(rows, ensure_ascii=False, separators=(",", ":"))))


for count in (1, 5, 20, 50, 100, 200):
    rows = [{"type": "function", "function": {
        "name": f"item_{i}", "description": f"Read collection {i} by ID.",
        "parameters": {"type": "object", "required": ["id"], "additionalProperties": False,
                       "properties": {"id": {"type": "string"}, "page": {"type": "integer", "minimum": 1}}}}}
        for i in range(count)]
    deferred = Discovery(rows)
    before = size(deferred.tools())
    deferred.load({"names": ["item_0"]})
    print(count, size(rows), before, size(deferred.tools()), size(ToolCLI(rows).tools))
