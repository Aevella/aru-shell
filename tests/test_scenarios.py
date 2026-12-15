from unittest import TestCase
from benchmarks.scenarios import World


class Grading(TestCase):
    def test_move(self):
        w = World("filesystem")
        w.run("read_text_file", {"path": "/in/夜航.txt"})
        w.files["/done/夜航.txt"] = w.files["/in/夜航.txt"]
        self.assertFalse(w.passed("海盐907"))
        del w.files["/done/夜航.txt"]
        w.run("move_file", {"source": "/in/夜航.txt", "destination": "/done/夜航.txt"})
        self.assertTrue(w.passed("海盐907"))
        w.files.clear()
        self.assertFalse(w.passed("海盐907"))

    def test_person(self):
        w = World("memory")
        w.run("open_nodes", {"names": ["小禾"]})
        for person, expected in [("小禾", True), ("小荷", False)]:
            w.run("add_observations", {"observations": [{"entityName": person, "contents": ["周五去看海"]}]})
            self.assertEqual(w.passed("铃兰"), expected)

    def test_history(self):
        w = World("git")
        w.run("git_log", {"repo_path": "/demo", "max_count": 2})
        self.assertFalse(w.passed("18:20 到 19:45"))
        w.run("git_show", {"repo_path": "/demo", "revision": "ad083b1"})
        self.assertTrue(w.passed("18:20 到 19:45"))
        self.assertFalse(w.passed("19:45 到 18:20"))
