"""Offline round trip. Run from the project root with python -m examples.demo."""
import json
from aru_shell import ToolCLI, Help

tools = [{
    "name": "writeMemory",
    "description": "Save a note for future conversations.",
    "inputSchema": {
        "type": "object",
        "properties": {
            "text": {"type": "string", "minLength": 1},
            "tags": {"type": "array", "items": {"type": "string"}},
        },
        "required": ["text"], "additionalProperties": False,
    },
}]
cli = ToolCLI(tools, aliases={"writeMemory": "memory write"},
              hints={"writeMemory": "记下以后想翻看的事"}, server="notebook")
print(cli.menu)
for cmd in ["aru memory --help", "aru memory write --help",
            """aru memory write --text '窗台的栀子开花了' --tags '["春天","植物"]'"""]:
    # Simulate the function call the model would return.
    raw = {"id": "demo", "function": {"name": "aru", "arguments": json.dumps({"command": cmd})}}
    result = cli.parse(raw)
    print(result.text if isinstance(result, Help) else result)
