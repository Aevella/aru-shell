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

    def test_unique_aliases_preserve_exact_spelling_and_values(self):
        schema = {"type": "object", "properties": {
            name: {"type": "string"} for name in ["libraryId", "pageID", "page_id", "query"]}}
        cli = ToolCLI([{"name": "find", "inputSchema": schema}])
        for key in ["libraryId", "library-id", "library_id", "LIBRARYID"]:
            with self.subTest(key=key):
                self.assertEqual(cli.parse(f"find --query useMemo dependency array --{key} 001").arguments,
                                 {"query": "useMemo dependency array", "libraryId": "001"})
        self.assertEqual(cli.parse("find --pageID 001 --page_id 002").arguments,
                         {"pageID": "001", "page_id": "002"})
        with self.assertRaisesRegex(CommandError, "Ambiguous.*pageID.*page_id"):
            cli.parse("find --page-id 001")
        with self.assertRaisesRegex(CommandError, "Repeated.*libraryId"):
            cli.parse("find --library-id A --libraryId B")
        with self.assertRaisesRegex(CommandError, "Unclosed quote in --query"):
            cli.parse("find --query 'open --libraryId X")

class Menus(TestCase):
    def test_visibility(self):
        f = json.loads(Path(__file__).with_name("contract.json").read_text())
        def build(**opts):
            return ToolCLI(f["tools"], **f["options"], **opts)
        self.assertIn('--pin boolean --mode ["keep","replace"] …', build(detail="key").menu)
        self.assertIn("--rank integer", build(detail="full").menu)
        custom = build(visible={"saveNote":["rank"]})
        self.assertIn("[--rank integer …]", custom.menu)
        self.assertTrue(custom.parse("note save --id a --pin true").arguments["pin"])
        with self.assertRaises(ValueError):
            build(visible={"saveNote":["id"]})
        with self.assertRaisesRegex(CommandError, "Did you mean --rank"):
            custom.parse("note save --id a --rnak 1")
