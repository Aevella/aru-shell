"""Cross-language offline workflow replay over downloaded MCP catalogs."""
import json
from pathlib import Path
from aru_shell import ToolCLI, Call, CommandError, Help
from scenarios import World


def wire(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


def size(obj):
    return len(wire(obj).encode())


bundle = {}
for service in ["git", "filesystem", "memory"]:
    tools = json.loads(Path(service + ".json").read_text())["tools"]
    cli = ToolCLI(tools, server=service)
    bundle[service] = {"tools": tools, "menu": cli.menu, "cases": []}
    for t in tools:
        line = "aru " + t["name"] + " --help"
        bundle[service]["cases"].append([line, {"schema": t["inputSchema"]}])


def step(service, text, invalid=False):
    cli = ToolCLI(bundle[service]["tools"], server=service)
    try:
        result = cli.parse(text)
    except CommandError:
        if not invalid:
            raise
        expected = {"error": True}
        result = None
    else:
        assert not invalid
        expected = ({"help": result.text} if isinstance(result, Help)
                    else {"name": result.name, "args": result.arguments})
    bundle[service]["cases"].append([text, expected])
    return result


# Inspect, then select the correct revision. A wrong revision must fail grading.
git = World("git")
for line in ["git_log --repo_path /demo --max_count 2",
             "git_show --repo_path /demo --revision ad083b1"]:
    call = step("git", line)
    git.run(call.name, call.arguments)
assert git.passed("18:20 到 19:45")

# A stale menu can parse an action but cannot grant live permissions.
fs = World("filesystem")
read = step("filesystem", "aru read_text_file --path /in/夜航.txt")
fs.run(read.name, read.arguments)
move = step("filesystem", 'move_file {"source":"/in/夜航.txt","destination":"/done/夜航.txt"}')
read_only = ToolCLI([t for t in bundle["filesystem"]["tools"] if t["name"] == read.name])
assert "move_file" not in read_only.menu
allowed = {read.name}
if move.name in allowed:
    fs.run(move.name, move.arguments)
assert "/in/夜航.txt" in fs.files and not fs.passed("海盐907")
allowed.add(move.name)
if move.name in allowed:
    fs.run(move.name, move.arguments)
assert fs.passed("海盐907")

# Compare result sizes on the same synthetic graph. Never send it to a provider.
world = World("memory")
for i in range(1000):
    world.graph[f"背景人物{i:04d}"] = [f"样例记录 {i:04d}"]
broad = step("memory", "read_graph")
specific = step("memory", """open_nodes --names '["小禾"]'""")
all_rows = world.run(broad.name, broad.arguments)
world.steps.clear()
one = world.run(specific.name, specific.arguments)
assert len(all_rows["entities"]) == 1002 and len(one["entities"]) == 1
print("memory result bytes, broad vs targeted:", size(all_rows), size(one))
step("memory", "add_observations --help")
step("memory", """add_observations --observations '[{"entityName":"小禾","contents":42}]'""", invalid=True)
write = step("memory", """add_observations --observations '[{"entityName":"小禾","contents":["周五去看海"]}]'""")
assert isinstance(write, Call)
world.run(write.name, write.arguments)
assert world.graph["小禾"] == ["喜欢铃兰", "周五去看海"] and world.graph["小荷"] == ["喜欢绣球"]
assert len(world.graph) == 1002
Path("replay.json").write_text(wire(bundle))
