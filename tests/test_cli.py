import json
import unittest
from unittest.mock import patch

from aru_shell import Call, CommandError, Help, ToolCLI


def tool():
    return {"name": "addNote", "description": "Remember a detail.",
            "inputSchema": {"type": "object", "required": ["id"], "additionalProperties": False,
                            "properties": {"id": {"type": "string"}, "count": {"type": "integer", "minimum": 1},
                                           "pin": {"type": "boolean"}, "tags": {"type": "array", "items": {"type": "string"}},
                                           "mode": {"enum": ["a", "b"]}, "meta": {"type": "object"}}}}


class Commands(unittest.TestCase):
    def setUp(self):
        self.raw = tool()
        self.cli = ToolCLI([self.raw], aliases={"addNote": "note add"}, server="local")

    def test_direct(self):
        cmd = """aru note add --id 001 --count 2 --pin false --tags '["日记"]' --meta '{"a":4}'"""
        self.assertEqual(self.cli.parse(cmd), Call("addNote", dict(id="001", count=2, pin=False,
                                                               tags=["日记"], meta={"a": 4}), server="local"))

    def test_json(self):
        self.assertEqual(self.cli.parse('note add {"id":"I\'m AA","tags":["a b"]}').arguments["id"], "I'm AA")

    def test_help(self):
        self.assertEqual(self.cli.parse("aru --help").text, self.cli.menu)
        self.assertIn("--count", self.cli.parse("aru note --help").text)
        self.assertIn("minimum", self.cli.parse("aru note add --help").text)
        self.assertNotIn("--count", self.cli.menu)

    def test_literal(self):
        self.assertEqual(self.cli.parse("note add --id=--help").arguments["id"], "--help")
        self.assertEqual(self.cli.parse("note add --id '$(hello); *'").arguments["id"], "$(hello); *")

    def test_invalid(self):
        for tail in ["--missing x", "--id", "--id 1 --count 0", "--id a --mode c",
                     "--id 1 --id 2", '{"id":"a","id":"b"}', "--id a --pin yes", "--id 'x",
                     "--id a ; note add --id b", "--id x --tags '[1]'", '{"id":"a","count":NaN}',
                     '{"id":"a","extra":1}', "--id 1 --count 1e999"]:
            with self.subTest(tail=tail), self.assertRaises(CommandError):
                self.cli.parse("note add " + tail)

    def test_snapshot(self):
        self.raw["inputSchema"]["required"].clear()
        with self.assertRaises(CommandError):
            self.cli.parse("note add")
        new = ToolCLI([])
        self.assertEqual(new.tools, [])
        with self.assertRaises(CommandError):
            new.parse("note add --id 1")

    def test_collision(self):
        with self.assertRaises(ValueError):
            ToolCLI([tool(), tool()])
        with self.assertRaises(ValueError):
            ToolCLI([tool(), dict(tool(), name="other")], aliases={"other": "addNote"})
        with self.assertRaises(ValueError):
            ToolCLI([dict(tool(), name="aru")])

    def test_envelopes(self):
        for fn in [{"type": "function", "name": "ping"}, {"type": "function", "function": {"name": "ping"}}]:
            cli = ToolCLI([fn])
            self.assertEqual(cli.tools[0]["function"]["name"], "aru")
            self.assertEqual(cli.responses_tools[0]["name"], "aru")
            body = {"name": "aru", "arguments": json.dumps({"command": "aru ping"})}
            self.assertEqual(cli.parse({"id": "a", "function": body}), Call("ping", {}, "a"))
            self.assertEqual(cli.parse(dict(body, call_id="b")), Call("ping", {}, "b"))
            self.assertIsInstance(cli.parse({"command": "aru ping --help"}), Help)
            with self.assertRaises(CommandError):
                cli.parse(dict(body, name="else"))

    def test_stability(self):
        rows = [tool(), dict(tool(), name="other")]
        cli = ToolCLI(rows, expanded=["addNote"])
        self.assertEqual(cli.menu, ToolCLI(reversed(rows), expanded=["addNote"]).menu)
        self.assertIn("--count", cli.menu)

    def test_local_reference(self):
        row = tool()
        row["inputSchema"]["$defs"] = {"id": {"type": "string", "pattern": "^a"}}
        row["inputSchema"]["properties"]["id"] = {"$ref": "#/$defs/id"}
        cli = ToolCLI([row])
        self.assertEqual(cli.parse('addNote {"id":"ab"}').arguments["id"], "ab")
        with self.assertRaises(CommandError):
            cli.parse('addNote {"id":"b"}')

    def test_external_reference(self):
        row = tool()
        row["inputSchema"]["properties"]["id"] = {"$ref": "https://invalid.example/id"}
        with patch("socket.getaddrinfo", side_effect=AssertionError("network access")):
            with self.assertRaises(CommandError):
                ToolCLI([row]).parse('addNote {"id":"ab"}')
