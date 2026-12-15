"""A per-trial deferred catalog. Preparing actions has no business effect."""
from jsonschema import validate


class Discovery:
    def __init__(self, native):
        self.native = {t["function"]["name"]: t for t in native}
        self.loaded = set()
        summaries = []
        for name, row in sorted(self.native.items()):
            text = " ".join(row["function"]["description"].split())
            summaries.append(name + " · " + (text if len(text) <= 64 else text[:63] + "…"))
        self.prepare = {
            "type": "function", "function": {
                "name": "prepare_tools",
                "description": ("Load one or more named tools for use starting with your next request. "
                                "Loaded tools remain available during this task.\n" + "\n".join(summaries)),
                "parameters": {"type": "object", "required": ["names"], "additionalProperties": False,
                               "properties": {"names": {"type": "array", "items": {"type": "string"},
                                                        "minItems": 1}}},
            },
        }

    def tools(self):
        return [self.prepare] + [self.native[name] for name in self.native if name in self.loaded]

    def load(self, args):
        validate(args, self.prepare["function"]["parameters"])
        names = set(args["names"])
        if not names.issubset(self.native):
            raise ValueError("Select exact tool names from the directory.")
        self.loaded.update(names)
        return {"available": sorted(self.loaded)}


def order(model_index, task_index):
    modes = ["native", "deferred", "shell"]
    if model_index % 2:
        modes.reverse()
    offset = task_index % 3
    return modes[offset:] + modes[:offset]
