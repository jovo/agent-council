---
name: pseudocode
description: Rules for writing pseudocode and algorithm descriptions in any document (papers, design pages, docs sites, slides), including notation, Input and Output lines, numbered steps, notation tables, and comments. Use whenever the task writes, edits, or reviews pseudocode or an algorithm box, or writes code for an algorithm that is described in pseudocode.
---

# Pseudocode

For pseudocode on a slide, also load the `slides` skill. Its "Pseudocode" section covers slides.

## Before code

- The author confirms an algorithm's pseudocode before its code is written.

## Page

- Give each algorithm **Input** and **Output** lines.
- Number the steps.
- Write the steps for the default case, such as one sample per time step. Cover other cases in a short note under the algorithm, and keep them out of the steps.
- Keep each page self-contained: state its inputs and each step in full, even where that repeats another page. The notation table on a docs site is the exception.
- Use one term per notion, and match the code's function names. For a function named `evaluate_...`, write "evaluate", not "score".
- Name a class of models by example, such as "for example an MLP", not as a closed list.
- Refer to a step by its English name, as in learn ($g$), never by its letter alone.
- Show the reader each step's name once. Put an id that tests use in the page source as a comment, such as `<!-- step: kmeans.assign -->`.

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

**for** $t = 1, \ldots, T$ **do**

> 1. **assign:** $z_n \leftarrow \arg\min_k \lVert x_n - \mu_k \rVert^2$ for $n = 1, \ldots, N$
> 2. **update:** $\mu_k \leftarrow \sum_{n : z_n = k} w_n x_n \big/ \sum_{n : z_n = k} w_n$ for $k = 1, \ldots, K$ `# textbook: unweighted mean`

**end for**

A cluster with no samples keeps its center.
