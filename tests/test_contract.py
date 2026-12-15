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

    def test_guidance_follows_the_visible_path(self):
        fixture = json.loads(Path(__file__).with_name("contract.json").read_text())
        options = fixture["options"]
        notes = {"note": "Visible in this room.", "note save": "Use for durable facts."}
        cli = ToolCLI(fixture["tools"], guidance=notes, **options)
        self.assertEqual(cli.menu.count("Visible in this room."), 1)
        self.assertIn("Use for durable facts.", cli.parse("note --help").text)
        self.assertIn("Visible in this room.", cli.parse("note find --help").text)
        self.assertNotIn("durable", cli.parse("note find --help").text)
        self.assertNotIn("Visible", cli.parse("ping --help").text)
        self.assertEqual(cli.parse("note save --id 001").arguments, {"id": "001"})
        with self.assertRaises(ValueError):
            ToolCLI(fixture["tools"], guidance={"saveNote": "hidden"}, **options)
