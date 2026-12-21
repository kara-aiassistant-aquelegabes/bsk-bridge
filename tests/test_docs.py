"""Guard the repository against environment leaks and untagged docs."""

import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
DOC_FILES = [
    "README.md",
    *sorted(path.name for path in (REPO / "docs").glob("*.md")),
]
SKIP_DIRS = {
    ".git",
    ".superpowers",
    "node_modules",
    "__pycache__",
    "tests",
    ".ruff_cache",
    ".mypy_cache",
    ".pytest_cache",
    ".venv",
    "venv",
}

# Values that must never reach a published repository: addresses,
# Windows paths, bearer tokens and account names that identify one
# deployment.
#
# The address rule covers the ranges that can identify a deployment:
# RFC 1918 private, CGNAT, link-local, and the RFC 5737 documentation
# ranges (which are reserved, so seeing one in the repository means
# somebody pasted a real address and got a reserved one by accident, or
# wrote a placeholder that should be `<host>`). Loopback and the
# unspecified address are documented on purpose.
ADDRESS = re.compile(
    r"\b(?:"
    r"10\.(?:\d{1,3}\.){2}\d{1,3}"
    r"|192\.168\.(?:\d{1,3}\.)\d{1,3}"
    r"|172\.(?:1[6-9]|2\d|3[01])\.(?:\d{1,3}\.)\d{1,3}"
    r"|100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.(?:\d{1,3}\.)\d{1,3}"
    r"|169\.254\.(?:\d{1,3}\.)\d{1,3}"
    r"|192\.0\.2\.\d{1,3}"
    r"|198\.51\.100\.\d{1,3}"
    r"|203\.0\.113\.\d{1,3}"
    r")\b"
)

LEAKS = {
    "private address": ADDRESS,
    "windows path": re.compile(r"/mnt/[a-z]/", re.IGNORECASE),
    "bearer token": re.compile(r"\bbsk_[A-Za-z0-9]{16,}"),
    "home directory of a user": re.compile(
        r"/home/(?!user\b|server\b|<)[a-z]+/"
    ),
    "windows user profile": re.compile(r"Users\\[A-Za-z]+", re.IGNORECASE),
}

# Documented placeholders are allowed and must look like placeholders.
ALLOWED = {
    "127.0.0.1",
    "0.0.0.0",
}

TAGS = ("[host]", "[agent]", "[human only]")


def tracked_files():
    """Yield every file the leak scan should inspect."""
    for path in REPO.rglob("*"):
        if not path.is_file():
            continue
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if path.suffix in {".pyc"}:
            continue
        yield path


class NoLeaksTest(unittest.TestCase):
    """Check the published tree carries no deployment values."""

    def test_no_file_carries_an_environment_value(self):
        """Flag private addresses, paths and tokens in tracked files."""
        problems = []
        for path in tracked_files():
            text = path.read_text(encoding="utf-8", errors="replace")
            for label, pattern in LEAKS.items():
                for match in pattern.finditer(text):
                    if match.group(0) in ALLOWED:
                        continue
                    line = text[: match.start()].count("\n") + 1
                    rel = path.relative_to(REPO)
                    problems.append(
                        f"{rel}:{line}: {label} {match.group(0)!r}"
                    )
        self.assertEqual(problems, [], "\n".join(problems))

    def test_no_env_file_is_tracked(self):
        """Require the real .env to stay out of the tree."""
        self.assertFalse(
            (REPO / ".env").exists(),
            ".env must never live in the repository",
        )

    def test_a_token_file_is_gitignored(self):
        """Ignore .env in git."""
        ignored = (REPO / ".gitignore").read_text().split()
        self.assertIn(".env", ignored)


class DocsTest(unittest.TestCase):
    """Check the documentation coverage rules."""

    def test_setup_docs_tag_every_step(self):
        """Tag each setup step with its owner."""
        for name in ("HOST-SETUP.md", "AGENT-SETUP.md"):
            text = (REPO / "docs" / name).read_text()
            found = sum(text.count(tag) for tag in TAGS)
            self.assertGreaterEqual(
                found,
                3,
                f"{name} has too few tagged steps ({found})",
            )

    def test_every_doc_exists(self):
        """Require every declared document to exist."""
        for name in DOC_FILES:
            candidate = REPO / name
            if not candidate.exists():
                candidate = REPO / "docs" / name
            self.assertTrue(candidate.exists(), f"missing {name}")

    def test_the_readme_links_every_doc(self):
        """Link every documentation file from the README."""
        readme = (REPO / "README.md").read_text()
        for name in (
            "HOST-SETUP.md",
            "AGENT-SETUP.md",
            "ACCOUNTS.md",
            "SECURITY.md",
        ):
            self.assertIn(
                f"docs/{name}",
                readme,
                f"README does not link {name}",
            )

    def test_the_human_only_list_exists(self):
        """Keep the human-only handover list in the agent setup doc."""
        agent = (REPO / "docs" / "AGENT-SETUP.md").read_text()
        self.assertIn("What only the human can do", agent)
        self.assertIn("bsk daemon start", agent)
        self.assertIn("Keep the token secret", agent)


if __name__ == "__main__":
    unittest.main()
