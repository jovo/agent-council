---
name: paper-summary
description: Write a one-page Markdown summary of one research paper, with its problem and innovation as equations, the innovation tagged in a hierarchical taxonomy, its limitation, its main result as one figure, and its theory last. Use whenever the user asks to explain, summarize, report on, or walk through a paper, or to go through a reading list paper by paper.
---

# Paper summaries

A summary explains one paper to a reader with graduate fluency in the field. It uses math, not only words. It names what the paper changed against what came before, as an explicit swap in an equation. It is about one page of Markdown.

The reader reads the Markdown only. Do not build a PDF unless asked, and do not trim content to fit a page. Show the `.md` in the app's file pane when it is done, or give its full path.

## Before writing

- Get the paper's PDF. Prefer the published version and note its venue. Keep it as `src/KEY.pdf` and extract its text with `pdftotext -layout` to `src/KEY.txt`. Read the whole text, not only the abstract.
- Find what the state of the art was when the paper appeared, from the paper's own related work and experiments. The summary contrasts against that, not against a straw man.
- Pick the leaf or leaves of [taxonomy.md](taxonomy.md) that the innovation touches. Most papers touch one or two branches.
- When summarizing a reading list, go oldest first, unless the user says otherwise.

## Layout

One folder per paper, `NN-key/`, numbered in reading order:

```
NN-key/
  key.md            the summary
  src/key.pdf       the paper
  src/key.txt       its text
  figures/innovation.svg
  figures/fig1.png  the main result
  figures/try.svg   its figure
  try.py            the Try it experiment
```

## Sections

Each section is a paragraph with a bold run-in heading, and each heading after Problem names its point in plain words, as in **Innovation: add training states from where the learner drives.** Keep this order.

1. **Title and citation.** An H1 that states the idea in plain words, such as "DAgger: train on the learner's own mistakes". Then authors, venue and year, with links to the published version and the preprint. End that line with `\` and put the badge row right under it, `![](figures/innovation.svg)`.
2. **Problem.** The general problem first, not an application. State it as an objective equation, define every symbol before it, and say why it is hard. End with what the standard approach does and where it falls short in general terms. Keep bounds and proofs out of this section. Keep game or benchmark examples out too, since they belong in Result.
3. **Innovation.** One swap, shown as an equation contrast. Put the prior method's step and the new step in one `array`, one row each, and colour the swapped term red with a scoped group, `{\color{red}...}`. Add a shared row for what both then do, such as the fit. Say in words what changed and what stayed the same: model, loss, optimizer, data. Define every term the reader might not share, such as "label". The swap names its place in a step of the pipeline: experience, model, training, inference or evaluation.
4. **Limitation.** The price of the innovation: a requirement the prior method did not have, such as an expert that must be queryable every round, extra compute, or a stronger assumption. Keep every section about the paper alone. Do not mention the user's projects, goals or reading list.
5. **Result.** What the new method did in practice against the prior methods the paper compared, on each benchmark that matters. Quote the paper's own numbers where it gives them. Then the one figure that shows the main result.
6. **Try it.** One paragraph on `try.py`: the command that runs it, what it compares, the one knob worth turning, and what the reader should see when they turn it. Report the number the script printed when you ran it. Say where the toy's result differs from the paper's, and what the toy is too small to show. Then the script's figure, `figures/try.svg`, with a caption.
7. **Theory.** Bounds, reductions and guarantees go last, kept apart from practice. Show how the swap in the Innovation equation changes the bound, as a `before → after` equation. Close with a table of the state of the art at the time: method, what it returns, its cost, and its guarantee.

## Try it script

`try.py` lets the reader feel the swap. It runs the prior step and the new step from the Innovation equation, with everything else held fixed: the same task, model, loss, optimizer, data budget and seeds. It is not a reproduction of the paper.

- Write it from the paper, not from the paper's code or any other repository.
- Keep it to one file under about 150 lines, using only `numpy` and `matplotlib`, or `torch` when the swap needs gradients. It runs on a laptop CPU in under two minutes with `uv run --with numpy --with matplotlib python try.py`.
- Build the smallest task in which the swap matters. Pick one where the prior method fails for the reason the paper names, not for an unrelated one.
- Run several seeds. Print one comparison number with its seed count, and save one SVG figure of both methods to `figures/try.svg`, with the prior method dashed.
- Expose the knob that moves the gap as a command-line flag, such as noise, horizon or data size.
- Run it before writing the Try it paragraph. If the gap does not appear, fix the task or say plainly that the toy does not show it. Never tune the toy until it shows the paper's headline number.
- Some papers resist a toy: benchmarks, datasets and results that appear only at scale. For those, the script shows the mechanism and the paragraph says what it leaves out.

## Badge row

The badge row shows the eight top-level branches of [taxonomy.md](taxonomy.md) as pills, with the paper's branches filled red. Draw it with

```bash
uv run --with matplotlib python SKILL_DIR/scripts/taxonomy_badge.py figures/innovation.svg 6.5 2.3.1 8.1
```

`SKILL_DIR` is the directory of this skill. Each argument after the width is a taxonomy id, and its first number picks the branch to fill. The leaf itself is named in the Innovation text.

## Main result figure

- Use the paper's own figure for its main result, cited in the caption as "Authors Year, Figure N, fair use." Prefer an openly licensed source when one exists, as the `figures` skill says.
- Crop it from the PDF page: render the page with `pdftoppm -r 300 -f P -l P -png`, then crop the figure's box with Pillow. Check the crop by reading the image before using it.
- If the paper's figure does not show the main result clearly, redraw it from the paper's reported numbers under the `figures` skill, and say so in the caption.
- The caption opens with the take-home, names each line by its colour or style, and cites the source. It does not restate the Result paragraph.
- Markdown ignores pandoc's `{width=…}`. Leave images at their own size. Use `<img src="…" width="N">` only if one renders too big.

## Math

- Follow the `documents` skill for equations: `$$\begin{array}…\end{array}\tag{N}$$`, numbered in order, with every symbol defined in prose before its first use.
- The Claude app pane guesses which `$...$` spans are math. Follow the rules in the `pseudocode` skill under "Math that renders in Markdown". Write `\ast` for a star and brace every subscript and superscript, as in `\pi^{\ast}` and `T^{2}`. Keep each inline formula under 60 characters.
- Run `python3 SKILL_DIR/../pseudocode/scripts/math_lint.py FILE.md` before showing the file, where `SKILL_DIR` is the directory of this skill, and fix every line it reports.

## Prose

- Follow the writing rules in the global instructions: short sentences, no semicolons or em dashes, no claims that a paper was first or novel. Write "only DAgger returns one fixed policy with a linear bound", not "DAgger was the first".
- Mark a comparison with its metric and baseline, as the paper measured them.

## Example

[example.md](example.md) is the DAgger summary written to this layout, and [example_try.py](example_try.py) is its `try.py`. Its badge row and Try it figure are in `figures/`. Its Figure 1, cropped from the paper, is not included.
