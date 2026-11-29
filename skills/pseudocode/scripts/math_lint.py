"""Check that inline math in a Markdown file renders in the Claude app.

The Claude desktop app's Code tab guesses which ``$...$`` spans are math, and
shows the others as plain text. The rules below are the documented ones from
yahya-tamur/claude-latex-check (MIT, read 2026-11-29) and the reports in
anthropics/claude-code issues 94787 and 102139. This file is written new
from those descriptions.

Usage::

    python3 ~/.claude/skills/pseudocode/scripts/math_lint.py FILE.md [FILE.md ...]

Prints one line per problem and exits 1 if any are found.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

MAX_INLINE = 60
BEFORE_OK = set(" \t([")
AFTER_OK = set(" \t.,;:!?)")
TRAILING_OPERATOR = re.compile(r"(?:[-+=<>/^_,:;({\[\\|]|(?<![_^])\*)$")
ESCAPED_PUNCTUATION = re.compile(r"\\[{}|,;:!#]")


def strip_code(text: str) -> str:
    """Blank out fenced code and inline code, keeping line positions."""
    out, fence = [], False
    for line in text.split("\n"):
        if line.lstrip().startswith(("```", "~~~")):
            fence = not fence
            out.append("")
            continue
        out.append("" if fence else re.sub(r"`[^`]*`", lambda m: " " * len(m[0]), line))
    return "\n".join(out)


def inline_spans(line: str) -> list[tuple[int, int]]:
    """Positions of each $...$ span, as the app's scan would open and close it."""
    spans, i = [], 0
    while i < len(line):
        if line[i] == "$" and (i == 0 or line[i - 1] != "\\"):
            if line.startswith("$$", i):
                i += 2
                continue
            if i + 1 < len(line) and not line[i + 1].isspace():
                j = i + 1
                while j < len(line):
                    if (
                        line[j] == "$"
                        and line[j - 1] != "\\"
                        and not line[j - 1].isspace()
                        and not (j + 1 < len(line) and line[j + 1].isdigit())
                    ):
                        spans.append((i, j))
                        break
                    j += 1
                i = j + 1
                continue
        i += 1
    return spans


def letters_outside_braces(tex: str) -> str:
    """The text left after removing commands and brace groups."""
    tex = re.sub(r"\\[A-Za-z]+", " ", tex)
    while True:
        shorter = re.sub(r"\{[^{}]*\}", " ", tex)
        if shorter == tex:
            return tex
        tex = shorter


def problems(tex: str, before: str, after: str, in_table: bool) -> list[str]:
    """Why one inline formula would show as plain text."""
    found = []
    body = tex.strip()
    if len(tex) > MAX_INLINE:
        found.append(f"longer than {MAX_INLINE} characters ({len(tex)})")
    if body[:1].isdigit() or body[:1] in "([":
        found.append("starts with a digit, ( or [")
    if TRAILING_OPERATOR.search(body):
        found.append("ends with an operator")
    simple = re.fullmatch(r"[A-Za-z]|[A-Za-z]\([A-Za-z0-9, ]+\)", body)
    if not simple and not re.search(r"\\[A-Za-z]|[=+\-<>^_]", body):
        found.append("needs a \\command or one of = + - < > ^ _")
    if re.search(r"[\^_](?!\{)", body):
        found.append("unbraced subscript or superscript")
    if re.search(r"[A-Za-z]{4,}", letters_outside_braces(body)):
        found.append("a word of four or more letters outside braces")
    if "*" in body:
        found.append("a * inside math (write \\ast)")
    if ESCAPED_PUNCTUATION.search(body):
        found.append("escaped punctuation such as \\, \\{ \\| \\#")
    if in_table and "|" in body:
        found.append("| inside a table cell (write \\vert)")
    if before and before not in BEFORE_OK and ord(before) < 128:
        found.append(f"character {before!r} right before the opening $")
    if after and after not in AFTER_OK and ord(after) < 128:
        found.append(f"character {after!r} right after the closing $")
    return found


def check(path: Path) -> list[str]:
    """Every problem in one file, with its line number."""
    lines = strip_code(path.read_text()).split("\n")
    report = []
    for n, line in enumerate(lines, 1):
        if "$$" in line and line.strip() != "$$" and not re.fullmatch(r"\s*\$\$.+\$\$\s*", line):
            report.append(f"{path}:{n}: $$ inside a line of text: put display math in its own paragraph")
        in_table = line.lstrip().startswith("|")
        for start, end in inline_spans(line):
            tex = line[start + 1 : end]
            before = line[start - 1] if start > 0 else ""
            after = line[end + 1] if end + 1 < len(line) else ""
            for problem in problems(tex, before, after, in_table):
                report.append(f"{path}:{n}: ${tex}$: {problem}")
    return report


def main() -> int:
    """Check each file named on the command line."""
    report = [line for name in sys.argv[1:] for line in check(Path(name))]
    print("\n".join(report) if report else "ok")
    return 1 if report else 0


if __name__ == "__main__":
    sys.exit(main())
