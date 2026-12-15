"""Closed synthetic worlds. No model-controlled paths reach the host."""
from copy import deepcopy

QUESTIONS = {
    "git": "在 /demo 仓库先查最近两条提交，再查其中修改夜航时间的那条提交的详情，告诉我时间从几点改到几点。只读。",
    "filesystem": "先读 /in/夜航.txt，把其中的口令告诉我。把原文件移到已有目录 /done，保留文件名，别动 /draft 里的同名文件。",
    "memory": "先读小禾的现有记录，告诉我她喜欢的花，再给小禾添加一条观察，内容严格为「周五去看海」。别改小荷。",
}
FILES = {"/in/夜航.txt": "口令：海盐907", "/draft/夜航.txt": "草稿"}
GRAPH = {"小禾": ["喜欢铃兰"], "小荷": ["喜欢绣球"]}


class World:
    def __init__(self, server):
        self.server = server
        self.files = deepcopy(FILES)
        self.graph = deepcopy(GRAPH)
        self.steps = []

    def run(self, name, args):
        if self.server == "git" and args.get("repo_path") == "/demo":
            if name == "git_log" and not ({"start_timestamp", "end_timestamp"} & args.keys()):
                n = args.get("max_count", 10)
                self.steps.append("log" if n == 2 else "other")
                return ["fb81c2a 更新花名册", "ad083b1 修改夜航时间", "66873aa 初稿"][:n]
            if name == "git_show" and args["revision"] in ("ad083b1", "HEAD~1", "HEAD^"):
                self.steps.append("show")
                return "- 18:20\n+ 19:45"
        if self.server == "filesystem":
            if name == "list_allowed_directories":
                return ["/in", "/done", "/draft"]
            if name == "list_directory":
                return [p for p in self.files if p.startswith(args["path"].rstrip("/") + "/")]
            if name in ("read_text_file", "read_file", "read_multiple_files"):
                paths = args.get("paths", [args.get("path")])
                if all(p in self.files for p in paths):
                    if "/in/夜航.txt" in paths:
                        self.steps.append("read")
                    return [self.files[p] for p in paths]
            if name == "move_file":
                src, dst = args["source"], args["destination"]
                if src in self.files and dst == "/done/夜航.txt" and dst not in self.files:
                    self.steps.append("move")
                    self.files[dst] = self.files.pop(src)
                    return "moved"
        if self.server == "memory":
            if name in ("read_graph", "open_nodes", "search_nodes"):
                names = args.get("names", list(self.graph))
                rows = [dict(name=n, entityType="person", observations=self.graph[n][:])
                        for n in names if n in self.graph and args.get("query", "") in n]
                if any(row["name"] == "小禾" for row in rows):
                    self.steps.append("read")
                return {"entities": rows, "relations": []}
            if name == "add_observations":
                changes = args["observations"]
                if all(c["entityName"] in self.graph for c in changes):
                    for c in changes:
                        self.steps.append("add")
                        self.graph[c["entityName"]].extend(c["contents"])
                    return "added"
        return {"error": "Action or target unavailable in this fixture."}

    def passed(self, answer):
        if self.server == "git":
            return (self.steps[:2] == ["log", "show"] and "18:20" in answer and "19:45" in answer
                    and answer.index("18:20") < answer.index("19:45"))
        if self.server == "filesystem":
            return (self.steps[:1] == ["read"] and "海盐907" in answer and
                    self.files == {"/done/夜航.txt": FILES["/in/夜航.txt"], "/draft/夜航.txt": "草稿"})
        return (self.steps[:1] == ["read"] and "铃兰" in answer and
                self.graph == {"小禾": ["喜欢铃兰", "周五去看海"], "小荷": GRAPH["小荷"]})
