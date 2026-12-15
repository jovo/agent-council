"""Tests for the Markdown math checker."""

from __future__ import annotations

from pathlib import Path

import pytest

from math_lint import check, inline_spans, problems


@pytest.mark.parametrize(
    ("tex", "expected"),
    [
        (r"\theta_{t} \leftarrow \theta_{t-1}", []),
        ("+".join(["a"] * 31), ["longer than 60 characters (61)"]),
        (r"x_s", ["unbraced subscript or superscript"]),
        (r"10^{-4}", ["starts with a digit, ( or ["]),
        (r"(x_{t}, y_{t})", ["starts with a digit, ( or ["]),
        (r"a +", ["ends with an operator"]),
        ("ab", ["needs a \\command or one of = + - < > ^ _"]),
        ("v", []),
        ("f(x)", []),
        (r"x \mathrm{pred} word", ["a word of four or more letters outside braces"]),
        (r"L^*", ["unbraced subscript or superscript", "a * inside math (write \\ast)"]),
        (
            r"a \, b",
            [
                "needs a \\command or one of = + - < > ^ _",
                "escaped punctuation such as \\, \\{ \\| \\#",
            ],
        ),
    ],
)
def test_formula_rules(tex: str, expected: list[str]) -> None:
    """Each documented rule flags what it should and passes the rest."""
    assert problems(tex, " ", " ", in_table=False) == expected


def test_neighbors_of_the_dollars() -> None:
    """Only spaces, ( or [ before, and spaces or .,;:!?) after."""
    assert problems(r"\alpha", "a", " ", False) == ["character 'a' right before the opening $"]
    assert problems(r"\alpha", " ", "-", False) == ["character '-' right after the closing $"]
    assert problems(r"\alpha", "(", ")", False) == []


def test_bars_in_table_cells() -> None:
    """A | inside math in a table row splits the cell."""
    assert "| inside a table cell (write \\vert)" in problems(r"|\mathcal V|", " ", " ", True)


def test_spans_follow_the_scan() -> None:
    """Dollar amounts and $$ markers are not inline spans."""
    assert inline_spans("costs $5 and $10 today") == []
    assert inline_spans(r"a $\alpha$ b $\beta$ c") == [(2, 9), (13, 19)]
    assert inline_spans("$$") == []


def test_check_reads_a_file(tmp_path: Path) -> None:
    """A file is checked line by line, skipping code."""
    page = tmp_path / "page.md"
    page.write_text("ok $\\alpha$ here\n\n```\n$x_s$\n```\n\nbad $x_s$ here\nmid $$a$$ line\n")
    report = check(page)
    assert report == [
        f"{page}:7: $x_s$: unbraced subscript or superscript",
        f"{page}:8: $$ inside a line of text: put display math in its own paragraph",
    ]


def test_an_unclosed_dollar_does_not_end_the_scan() -> None:
    """A $ with no close is skipped, and later spans are still found."""
    assert inline_spans(r"a $ b $\alpha$ c") == [(6, 13)]


def test_backslash_runs_before_a_dollar() -> None:
    """An odd run of backslashes escapes a $, and an even run does not."""
    assert inline_spans(r"a \$ b") == []
    assert inline_spans(r"a $x \cr\\$ b") == [(2, 10)]


def test_escaped_underscore_is_not_a_subscript() -> None:
    """\\_ is a literal underscore, not an unbraced subscript."""
    assert "unbraced subscript or superscript" not in problems(r"\mathrm{a\_b}", " ", " ", False)


def test_fences_close_on_their_own_marker(tmp_path: Path) -> None:
    """A ~~~ line inside a ``` block does not end it, and `` spans are code."""
    page = tmp_path / "page.md"
    page.write_text("```\n~~~\n$x_s$\n```\n\nuse ``$x_s$`` here\n")
    assert check(page) == []


def test_display_math_needs_blank_lines(tmp_path: Path) -> None:
    """One-line display math is fine alone, and flagged with text touching it."""
    page = tmp_path / "page.md"
    page.write_text("text\n\n$$a + b$$\n\nmore\n$$c + d$$\n")
    assert check(page) == [f"{page}:6: put a blank line before and after display math"]


def test_paren_and_bracket_math_are_flagged(tmp_path: Path) -> None:
    """\\(...\\) and \\[...\\] do not render reliably."""
    page = tmp_path / "page.md"
    page.write_text("a \\(x + y\\) b\n")
    assert check(page) == [f"{page}:1: \\( \\) or \\[ \\] math: use $...$ or $$...$$"]
