"""Compare serialized UTF-8 sizes. This does not predict token usage or cost."""
import json
from aru_shell import ToolCLI


def size(value):
    return len(json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode())


def make_tool(index):
    return {"type": "function", "function": {
        "name": f"item_{index}", "description": f"Read collection {index} by ID.",
        "parameters": {"type": "object", "required": ["id"], "additionalProperties": False,
                       "properties": {"id": {"type": "string"}, "page": {"type": "integer", "minimum": 1}}}}}


print("tools   native   menu   UTF-8 bytes")
for count in (1, 2, 5, 20, 100):
    rows = [make_tool(i) for i in range(count)]
    print(f"{count:5} {size(rows):8} {size(ToolCLI(rows).tools):6}")
