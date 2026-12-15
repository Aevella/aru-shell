"""Measure only tool declarations; no model or tool execution."""
import json
from pathlib import Path
import tiktoken
from aru_shell import ToolCLI, Call, CommandError, Help

cases = {
    "git": [
        ("git_status --repo_path '/demo repo'", {"repo_path": "/demo repo"}),
        ("git_add --repo_path /demo --files '[\"notes/a b.txt\",\"001\"]'",
         {"repo_path": "/demo", "files": ["notes/a b.txt", "001"]}),
        ('git_log {"repo_path":"/demo","max_count":3}', {"repo_path": "/demo", "max_count": 3}),
    ],
    "filesystem": [
        ("list_directory --path '/demo repo'", {"path": "/demo repo"}),
        ("read_text_file --path 001 --head 4", {"path": "001", "head": 4}),
        ("search_files --path /demo --pattern '*.md'", {"path": "/demo", "pattern": "*.md"}),
    ],
    "memory": [
        ("read_graph", {}),
        ("search_nodes --query '窗台 栀子'", {"query": "窗台 栀子"}),
        ("open_nodes --names '[\"001\",\"AA\"]'", {"names": ["001", "AA"]}),
    ],
}
enc = tiktoken.get_encoding("o200k_base")


def size(value):
    data = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    return len(data.encode()), len(enc.encode_ordinary(data))


for server, samples in cases.items():
    tools = json.loads(Path(server + ".json").read_text())["tools"]
    native = [{"type": "function", "function": {"name": t["name"], "description": t["description"],
                                               "parameters": t["inputSchema"]}} for t in tools]
    cli = ToolCLI(tools, server=server)
    print(server, len(tools), size(native), size(cli.tools), flush=True)
    for t in tools:
        help_result = cli.parse("aru " + t["name"] + " --help")
        assert isinstance(help_result, Help)
        assert json.loads(help_result.text.splitlines()[-1]) == t["inputSchema"]
    for cmd, expected in samples:
        assert cli.parse("aru " + cmd) == Call(cmd.split()[0], expected, server=server)
    try:
        cli.parse("aru " + samples[1][0].split()[0])
    except CommandError:
        pass
    else:
        raise AssertionError("Missing required input accepted")
