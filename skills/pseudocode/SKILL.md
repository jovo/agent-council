---
name: pseudocode
description: Rules for writing pseudocode and algorithm descriptions in any document (papers, design pages, docs sites, slides), including notation, Input and Output lines, numbered steps, notation tables, and comments. Use whenever the task writes, edits, or reviews pseudocode or an algorithm box, or writes code for an algorithm that is described in pseudocode.
---

# Pseudocode

## Checks

- The author confirms an algorithm's pseudocode before its code is written.
- Check each line against the paper's algorithm and its code. Examples are whether the method updates online or retrains from scratch, how the loss is weighted, and any warm-up phase.

## Page

- Give each algorithm **Input** and **Output** lines.
- Write the steps for the default case, such as one sample per time step. Cover other cases in a short note under the algorithm, and keep them out of the steps.
- Keep each page self-contained: state its inputs and each step in full, even where that repeats another page. The notation table on a docs site is the exception.
- Use one term per notion, and match the code's function names. For a function named `evaluate_...`, write "evaluate", not "score".
- Name a class of models by example, such as "for example an MLP", not as a closed list.
- Refer to a step by its English name, as in learn ($g$), never by its letter alone.
- Show the reader each step's name once. Put an id that tests use in the page source as a comment, such as `<!-- step: kmeans.assign -->`.

## Layout

- Write an algorithm as Markdown with inline LaTeX, not as a LaTeX figure, so it takes the document's fonts and can be edited in place.
- Write the steps as a numbered list (`1.`, `2.`).
- Indent a loop's body as a numbered list under the loop step, also written `1.`, `2.`.
- Write a loop step as `**for** $t = 1, 2, \ldots$ **do**` and close it with `**end for**`.
- Start every other step with its role in bold, such as `**learn:**`, `**infer:**`, `**act:**`, or `**warm up:**`.
- Keep phases as steps in one list, not as separate blocks.

## Steps

- Write the equation each step solves, not a verb for it: `$g = \arg\min_h \sum_{s \le t} (h(s, x_s) - c_s)^2$`, not "regress".
- Define a quantity on the line that first uses it, as in "with $c_s = -y_s$".
- Give different quantities different symbols.
- Use only notation that the document has already introduced.
- Leave out the algorithm's name, optimizer details (learning rates, minibatches, epochs), and symbols the document never uses.

## Notation table

- Define the notation in a table with two columns, Symbol and Meaning.
- On a docs site, put one notation table on the parent algorithms page and none on the pages under it.
- Group the rows so that symbols used by only one part, such as evaluation, are apart from shared ones.
- State in each symbol cell the space the symbol lives in, as in $t \in \{1, \ldots, T\}$. For a function, state its domain and codomain, as in $\phi : \mathbb Z_{>0} \to \Phi$. A set carries neither.

## Notation

- Write a count as a capital letter and its index as the same letter in lower case: $K$ items with index $k$, never $j$.
- Write data with an explicit start and stop, such as $\mathcal D_{s:t}$.
- Give a structure that is not a range, such as a sample buffer, its own symbol.
- Do not coin word-like symbols, such as $\mathrm{new}_t$.
- Write sets in script letters, such as $\mathcal A$. A conventional Greek capital, such as $\Theta$ or $\Phi$, is an accepted exception.
- Write number sets in blackboard letters and define them. Use only $\mathbb Z$ and $\mathbb R$: write $\mathbb Z_{>0}$ and $\mathbb Z_{\ge 0}$, not $\mathbb N$.
- Give a function the tightest domain. For a function of a feature map's output, use the map's image set, not all of $\mathbb R^d$.
- Name a function for what it is. A function $f$ that returns a distribution over labels is the predictive distribution, not "the model family".

## Comments

- Use comments to contrast a step with the textbook version.
- Write a comment as inline code, as in `` `# SL: same step, without the time stamp` ``. Code cannot hold rendered math, so write comments in words.

## Differences

- In a slide deck or a PDF, mark what differs from the baseline method in the accent color: `***word***` for words, and `{\color{#f6c343}…}` inside math (`#2189db` on a slide with `class: invert`).
- In Markdown read in an app or on a docs site, mark a step that differs with "(differs)" in its label, as in `**validate (differs):**`. Say once above the steps what the tag means. Do not wrap math in bold or italics, and do not color it.

## Math that renders in Markdown

The Claude app guesses which `$...$` spans are math and shows the rest as plain text, so valid LaTeX often fails to render. The rules below are documented in yahya-tamur/claude-latex-check (MIT) and in anthropics/claude-code issues 94787 and 102139. Before showing a Markdown file with math, run `python3 ~/.claude/skills/pseudocode/scripts/math_lint.py FILE.md`, and fix every line it reports.

- Keep the text between the two `$` of each inline formula to at most 60 characters, on one line. Split a longer formula into short formulas joined by words. For example: "the sum over $\Delta = 1, \ldots, r$ of $\tilde w_{\Delta}$ times $\ell(f(x_{s}), y_{s})$".
- Brace every subscript and superscript: $x_{s}$, $w_{\Delta}$, $\theta^{(e)}$, never $x_s$.
- Put a `\command`, or one of `= + - < > ^ _`, in each formula, unless it is a single letter or a function of letters such as $f(x)$.
- Do not start a formula with a digit, `(` or `[`: write $\delta = 10^{-4}$, $s = 1, \ldots, t$ and $\left(x_{t}, y_{t}\right)$.
- Do not end a formula with an operator.
- Keep words of four or more letters inside braces, as in $\mathrm{fit}$.
- Put no `*` in math (write `\ast`), and no `|` in a table cell (write `\vert`). Put no backslash before punctuation such as `\,`, `\{` or `\|` (write `\lbrace`, `\rbrace`, `\Vert`).
- Before the opening `$` put only a space, `(` or `[`, and after the closing `$` only a space or `.,;:!?)`.
- Put display math, `$$...$$`, in its own paragraph with blank lines around it. Never use `\(...\)` or `\[...\]`.
- For exact typesetting, build a PDF with the `pdf` skill.

## Example

| Symbol | Meaning |
| --- | --- |
| **Shared** | |
| $\mathbb Z$ | the integers, restricted by a subscript as in $\mathbb Z_{>0}$ |
| $\mathbb R$ | the real numbers, restricted in the same way |
| $N \in \mathbb Z_{>0}$ | number of samples |
| $n \in \{1, \ldots, N\}$ | sample index |
| $K \in \mathbb Z_{>0}$ | number of clusters |
| $k \in \{1, \ldots, K\}$ | cluster index |
| $T \in \mathbb Z_{>0}$ | number of iterations |
| $t \in \{1, \ldots, T\}$ | iteration index |
| $P \in \mathbb Z_{>0}$ | number of features |
| $x_n \in \mathbb R^P$ | features of sample $n$ |
| $\mathcal D_{1:N}$ | samples $1$ through $N$, each with its weight |
| $\mu_k \in \mathbb R^P$ | center of cluster $k$ |
| $z_n \in \{1, \ldots, K\}$ | cluster of sample $n$ |
| **Update only** | |
| $w_n \in \mathbb R_{>0}$ | weight of sample $n$ |

**Input:** data $\mathcal D_{1:N}$, initial centers $\mu_1, \ldots, \mu_K$, a number of iterations $T$

**Output:** centers $\mu_1, \ldots, \mu_K$

1. **for** $t = 1, \ldots, T$ **do**
    1. **assign:** $z_n \leftarrow \arg\min_k \lVert x_n - \mu_k \rVert^2$ for $n = 1, \ldots, N$
    2. **update:** $\mu_k \leftarrow \sum_{n : z_n = k} w_n x_n \big/ \sum_{n : z_n = k} w_n$ for $k = 1, \ldots, K$ `# textbook: unweighted mean`
2. **end for**

A cluster with no samples keeps its center.
