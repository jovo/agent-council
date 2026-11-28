---
name: pseudocode
description: Rules for writing pseudocode and algorithm descriptions in any document (papers, design pages, docs sites, slides), including notation, Input and Output lines, numbered steps, symbol tables, and comments. Use whenever the task writes, edits, or reviews pseudocode or an algorithm box, or writes code for an algorithm that is described in pseudocode.
---

# Pseudocode

For pseudocode on a slide, also load the `slides` skill. Its "Pseudocode" section covers slides.

## Before code

- The author confirms an algorithm's pseudocode before its code is written.

## Page

- Give each algorithm **Input** and **Output** lines.
- Number the steps.
- Define the notation in a symbol table.
- Keep each page self-contained. State the inputs and each step in full, even where that repeats another page.
- Use one term per notion.
- Refer to a step by its English name, as in learn ($g$), never by its letter alone.

## Notation

- Write a count as a capital letter and its index as the same letter in lower case: $K$ items with index $k$, never $j$.
- Write data with an explicit start and stop, such as $\mathcal D_{s:t}$.
- Give a structure that is not a range, such as a sample buffer, its own symbol.
- Do not coin word-like symbols, such as $\mathrm{new}_t$.

## Comments

- Use comments to contrast a step with the textbook version.

## Example

| Symbol | Meaning |
| --- | --- |
| $\mathcal D_{1:N}$ | samples $1$ through $N$ |
| $(x_n, w_n)$ | sample $n$ of $N$, with weight $w_n > 0$ |
| $\mu_k$ | center $k$ of $K$ |
| $z_n$ | the cluster of sample $n$ |
| $T$ | the number of iterations, with index $t$ |

**Input:** data $\mathcal D_{1:N}$, initial centers $\mu_1, \ldots, \mu_K$, a number of iterations $T$

**Output:** centers $\mu_1, \ldots, \mu_K$

**for** $t = 1, \ldots, T$ **do**

> 1. **assign:** $z_n \leftarrow \arg\min_k \lVert x_n - \mu_k \rVert^2$ for $n = 1, \ldots, N$
> 2. **update:** for $k = 1, \ldots, K$ with at least one sample in cluster $k$, $\mu_k \leftarrow \sum_{n : z_n = k} w_n x_n \big/ \sum_{n : z_n = k} w_n$ `# textbook: unweighted mean`

**end for**
