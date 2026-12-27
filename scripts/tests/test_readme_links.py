import os
import re
import tempfile
import unittest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
INLINE_LINK = re.compile(r"\[[^\]]+\]\(([^)\s]+)\)")
EXTERNAL_SCHEME = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*:")


def broken_relative_links(doc_path):
    """Return list of (doc_path, target) for missing local inline links outside fenced code."""
    base = os.path.dirname(os.path.abspath(doc_path))
    broken = []
    in_fence = False
    with open(doc_path, encoding="utf-8") as handle:
        for line in handle:
            stripped = line.lstrip()
            if stripped.startswith("```"):
                in_fence = not in_fence
                continue
            if in_fence:
                continue
            for raw_target in INLINE_LINK.findall(line):
                target = raw_target.strip("<>")
                if not target or target.startswith("#") or EXTERNAL_SCHEME.match(target):
                    continue
                path_part = target.split("#", 1)[0]
                if not path_part:
                    continue
                resolved = os.path.normpath(os.path.join(base, path_part))
                if not os.path.exists(resolved):
                    broken.append((doc_path, raw_target))
    return broken


class ReadmeLinks(unittest.TestCase):
    def test_root_readme_relative_links_exist(self):
        readme = os.path.join(REPO_ROOT, "README.md")
        broken = broken_relative_links(readme)
        self.assertEqual(
            broken,
            [],
            "\n".join(f"{doc}: missing target {target}" for doc, target in broken),
        )

    def test_fixture_allows_valid_links_and_reports_missing_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            os.mkdir(os.path.join(tmp, "docs"))
            with open(os.path.join(tmp, "LICENSE"), "w", encoding="utf-8") as handle:
                handle.write("MIT\n")
            readme = os.path.join(tmp, "README.md")
            with open(readme, "w", encoding="utf-8") as handle:
                handle.write(
                    "# Demo\n\n"
                    "[License](LICENSE)\n"
                    "[Section](LICENSE#top)\n"
                    "[Docs](docs/)\n"
                    "[Anchor](#demo)\n"
                    "[External](https://example.com/missing)\n"
                    "```\n[Ignored](does-not-exist.md)\n```\n"
                    "[Missing](missing-file.md)\n"
                )
            broken = broken_relative_links(readme)
            self.assertEqual(broken, [(readme, "missing-file.md")])


if __name__ == "__main__":
    unittest.main()
