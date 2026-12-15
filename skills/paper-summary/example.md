# DAgger: train on the learner's own mistakes

Ross, Gordon and Bagnell, AISTATS 2011. [PMLR](https://proceedings.mlr.press/v15/ross11a.html), [arXiv 1011.0686](https://arxiv.org/abs/1011.0686).\
![](figures/innovation.svg)

**Problem: imitate an expert when your own actions shape your data.** A policy acts over many steps, and each action sets the next state. The goal is a policy that acts like an expert $\pi^{\ast}$ in the states the policy itself reaches. Let $d(\pi)$ be the distribution of states policy $\pi$ visits, and $\ell(s,\pi)$ its disagreement with the expert at state $s$. The problem is

$$\begin{array}{l} \hat\pi = \arg\min_{\pi\in\Pi} \mathbb{E}_{s\sim d(\pi)}\left[\ell(s,\pi)\right] \end{array}\tag{1}$$

The test states depend on the policy being learned, so supervised learning's fixed training distribution does not exist. Behavior cloning ignores this and trains on the expert's states.

**Innovation: add training states from where the learner drives.** Each training pair is a state $s$ and the action $\pi^{\ast}(s)$ the expert would take there. Let $\mathcal{D}$ be the set of pairs. Only the source of states changes, in red:

$$\begin{array}{ll} \text{Behavior cloning:} & \mathcal{D} = \{(s, \pi^{\ast}(s)) : s \sim d({\color{red}\pi^{\ast}})\} \\ \text{DAgger, round } i\text{:} & \mathcal{D} \leftarrow \mathcal{D} \cup \{(s, \pi^{\ast}(s)) : s \sim d({\color{red}\hat\pi_{i}})\} \\ \text{Both, then fit:} & \hat\pi_{i+1} = \arg\min_{\pi\in\Pi} \sum_{(s,a)\in\mathcal{D}} \ell(s,\pi) \end{array}\tag{2}$$

In DAgger the learner drives, and at each state it reaches the expert says what it would do. $\mathcal{D}$ keeps every pair: the expert's states from round 1, the learner's from later rounds.

**Limitation: an expert on call.** Cloning needs only recorded demonstrations. DAgger needs an expert it can query every round, at states the expert never chose to visit.

**Result: the learner stops falling.** In Super Tux Kart, DAgger almost never fell after 5 rounds and never fell after 15 (Figure 1). SMILe, the 2010 fix that mixes policies at random, still fell about twice per lap after 20 rounds. Cloning fell three to four times per lap and did not improve with more expert laps, since none shows recovery from a small error. In Super Mario Bros., DAgger went farther per stage than SMILe, SEARN and cloning.

![](figures/fig1.png)

*__Figure 1.__ DAgger (blue) drove falls per lap to zero, while SMILe (dashed) and behavior cloning (dotted) kept falling. Ross et al. 2011, Figure 2, fair use.*

**Try it: watch cloning keep falling.** `example_try.py` drives a car in a lane, where noise jostles its velocity and leaving the lane is a fall. The learner is a lookup table that drives straight in any state it never saw. Both methods add 2000 expert-labelled states per round. Cloning takes them from the expert's drives, and DAgger from its own. Run `uv run --with numpy --with matplotlib python example_try.py`. After 10 rounds over 5 seeds, cloning fell 0.57 times per 1000 steps and DAgger 0.14. Raise `--noise` to 0.02 to start more small errors, and both fall more often, 1.31 against 0.50. Raise `--cell` to 0.1 to let the table generalize, and cloning falls 0.18 times while DAgger never falls. Unlike in the paper, cloning here keeps improving, since the expert's own noisy drives slowly cover more states.

![](figures/try.svg)

*__Figure 2.__ DAgger (blue) fell less often than cloning (red, dashed) after every round past the first. Bands span one standard deviation over 5 seeds. The expert (dotted) never fell. Drawn by `example_try.py` at its defaults.*

**Theory.** Refitting on all of $\mathcal{D}$ is Follow-The-Leader, a no-regret online learner for strongly convex $\ell$. The paper reduces imitation to it. With task cost $J$, let $T$ be the horizon, $\epsilon$ the per-step error, and $u$ the most one mistake adds to future cost. The swap in Eq. (2) changes the bound, and only DAgger pairs a linear bound with one fixed policy:

$$\begin{array}{l} J(\hat\pi) \le J(\pi^{\ast}) + T^{2}\epsilon \quad\longrightarrow\quad J(\hat\pi) \le J(\pi^{\ast}) + uT\epsilon + O(1) \end{array}\tag{3}$$

| Method | Policy returned | Rounds | Cost bound |
|---|---|---|---|
| Behavior cloning | one deterministic policy | one | $J(\pi^{\ast}) + T^{2}\epsilon$, tight |
| Forward training (2010) | one per time step | $T$ | $J(\pi^{\ast}) + uT\epsilon$ |
| SMILe, SEARN (2009–10) | stochastic mixture | $O(T^{2}\log T)$ | near-linear in $T$ |
| DAgger | one deterministic policy | $\tilde O(uT)$ | $J(\pi^{\ast}) + uT\epsilon + O(1)$ |
