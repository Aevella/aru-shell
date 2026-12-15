"""Run the same first-step study and score each new reply with both parsers."""
import json
import sys
from pathlib import Path

from aru_shell import Call, CommandError, Help
from choices import CASES, NOTES
from diagnose_selection import shape, signals
from selection import evaluate, main


def load_previous(wheel):
    """Import the caller's trusted local wheel in isolation from the current classes."""
    modules = {k: v for k, v in sys.modules.items() if k == "aru_shell" or k.startswith("aru_shell.")}
    for name in modules:
        del sys.modules[name]
    sys.path.insert(0, str(wheel.resolve()))
    try:
        import aru_shell as previous
        assert str(wheel.resolve()) in previous.__file__
        return previous
    finally:
        sys.path.pop(0)
        for k in list(sys.modules):
            if k == "aru_shell" or k.startswith("aru_shell."):
                del sys.modules[k]
        sys.modules.update(modules)


class Replay:
    def __init__(self, package, server, mode):
        self.package = package
        tools = json.loads(Path(server + ".json").read_text())
        self.cli = package.ToolCLI(tools, server=server, guidance=NOTES[server] if mode == "guided" else {})

    def parse(self, raw):
        try:
            value = self.cli.parse(raw)
        except self.package.CommandError as e:
            raise CommandError(str(e)) from None
        return Help(**vars(value)) if isinstance(value, self.package.Help) else Call(**vars(value))


def observer(previous):
    def inspect(msg, case, mode, cli, schemas):
        server, _, target, _ = CASES[case]
        calls = msg.get("tool_calls") or []
        legacy = Replay(previous, server, mode)
        old, names = evaluate(case, calls, mode, legacy, schemas)
        evidence = signals(msg, schemas)
        # Keep only vocabulary from the public schema and aggregate indicators.
        result = dict(replay_030=old, replay_names=names, public_signals=evidence,
                      mentioned_target=target in evidence["mentions"])
        if mode != "native":
            result["shapes"] = [shape(call, cli, schemas) for call in calls]
            if old == "invalid":
                result["previous_issues"] = [shape(call, legacy, schemas).get("issue") for call in calls]
        return result
    return inspect


if __name__ == "__main__":
    wheel = Path(__file__).resolve().parents[1] / "dist/aru_shell-0.3.0-py3-none-any.whl"
    previous = load_previous(wheel)
    main(observer(previous))
