import json
from pathlib import Path
from unittest import TestCase

from aru_shell import Call, CommandError, Help, ToolCLI


class SharedContract(TestCase):
    def test_contract(self):
        fixture = json.loads(Path(__file__).with_name("contract.json").read_text())
        cli = ToolCLI(fixture["tools"], **fixture["options"])
        self.assertEqual(cli.menu, fixture["menu"])
        for raw, name, args, *ids in fixture["valid"]:
            with self.subTest(raw=raw):
                self.assertEqual(cli.parse(raw), Call(name, args, ids[0] if ids else None, "demo"))
        for raw in fixture["invalid"]:
            with self.subTest(raw=raw), self.assertRaises(CommandError):
                cli.parse(raw)
        for path in ["aru", "aru note", "aru note save"]:
            self.assertIsInstance(cli.parse(path + " --help"), Help)
