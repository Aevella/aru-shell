"""Exercise the public quickstarts against the installed packages."""
import re
import subprocess
import sys
from pathlib import Path

root = Path(sys.argv[1])
for name in ("README.md", "README.zh-CN.md", "typescript/README.md"):
    doc = (root / name).read_text()
    for kind, code in re.findall(r"```(python|ts)\n(.*?)\n```", doc, re.S):
        if kind == "python":
            subprocess.run([sys.executable, "-c", code], check=True)
        else:
            subprocess.run(["node", "--input-type=module", "-e", code], check=True)
    for link in re.findall(r"\]\(([^)]+)\)", doc):
        if not link.startswith(("https:", "#")):
            path, _, fragment = link.partition("#")
            target = (root / name).parent / path
            assert target.is_file(), link
            if fragment:
                titles = re.findall(r"^#{1,6} (.+)$", target.read_text(), re.M)
                anchors = {re.sub(r"[^\w -]", "", title.lower()).replace(" ", "-") for title in titles}
                assert fragment in anchors, link
