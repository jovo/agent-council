"""Try DAgger against behavior cloning on a toy lane-keeping task.

A car has lateral position x and lateral velocity v. Each step it steers
-1, 0 or +1, and noise jostles its velocity. Leaving the lane is a fall, and
the car respawns at the centre. The expert steers back to the centre. The
learner is a lookup table over (x, v) cells that drives straight in any cell
it never saw. Each round adds the same number of expert-labelled states to
both methods. Only the source of those states differs, as in Eq. (2):

  bc      every round's states come from the expert's drives
  dagger  round 1 from the expert, later rounds from the learner's drives

Run:    uv run --with numpy --with matplotlib python example_try.py
Knobs:  --noise sets how often small errors start. --cell sets how far the
        table generalizes: a coarser cell makes unseen states rarer.
"""

import argparse

import matplotlib.pyplot as plt
import numpy as np

LANE = 1.0  # |x| > LANE is a fall


def expert(x, v):
    """Steer toward the centre, damping velocity. Returns -1, 0 or +1."""
    u = -(2.0 * x + 3.0 * v)
    return np.where(u > 0.2, 1, np.where(u < -0.2, -1, 0))


def drive(policy, steps, noise, rng):
    """Drive for `steps`. Returns the visited states and the number of falls."""
    x, v = 0.0, 0.0
    states, falls = [], 0
    for _ in range(steps):
        states.append((x, v))
        a = policy(np.array([x]), np.array([v]))[0]
        v = v + 0.05 * a + noise * rng.standard_normal()
        x = x + v
        if abs(x) > LANE:
            falls += 1
            x, v = 0.0, 0.0
    return np.array(states), falls


def fit(states, actions, size):
    """Lookup table over (x, v) cells. Unseen cells drive straight."""
    def cells(x, v):
        return zip(np.floor(x / size).astype(int), np.floor(v / (size / 5)).astype(int))

    votes = {}
    for c, a in zip(cells(states[:, 0], states[:, 1]), actions):
        votes.setdefault(c, []).append(a)
    table = {c: np.bincount(np.array(a) + 1).argmax() - 1 for c, a in votes.items()}

    def policy(x, v):
        return np.array([table.get(c, 0) for c in cells(x, v)])
    return policy


def run(method, rounds, steps, noise, size, rng, test_steps):
    """Train for `rounds` rounds. Returns falls per 1000 test steps after each."""
    data, policy, curve = [], expert, []
    for i in range(rounds):
        driver = expert if (method == "bc" or i == 0) else policy
        data.append(drive(driver, steps, noise, rng)[0])
        states = np.concatenate(data)
        policy = fit(states, expert(states[:, 0], states[:, 1]), size)
        curve.append(1000 * drive(policy, test_steps, noise, rng)[1] / test_steps)
    return np.array(curve)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--noise", type=float, default=0.01)
    p.add_argument("--cell", type=float, default=0.025)
    p.add_argument("--rounds", type=int, default=10)
    p.add_argument("--steps", type=int, default=2000, help="labelled states per round")
    p.add_argument("--seeds", type=int, default=5)
    p.add_argument("--out", default="figures/try.svg")
    a = p.parse_args()

    test = 20000
    _, f = drive(expert, test, a.noise, np.random.default_rng(0))
    expert_rate = 1000 * f / test
    curves = {}
    for m in ("bc", "dagger"):
        runs = [run(m, a.rounds, a.steps, a.noise, a.cell, np.random.default_rng(s), test)
                for s in range(a.seeds)]
        curves[m] = np.array(runs)
    r = np.arange(1, a.rounds + 1)
    print(f"falls per 1000 steps after {a.rounds} rounds, mean over {a.seeds} seeds:")
    print(f"  expert {expert_rate:.2f}  bc {curves['bc'][:, -1].mean():.2f}"
          f"  dagger {curves['dagger'][:, -1].mean():.2f}")

    plt.figure(figsize=(4.5, 3.2))
    for m, color, ls in (("bc", "tab:red", "--"), ("dagger", "tab:blue", "-")):
        mu, sd = curves[m].mean(0), curves[m].std(0)
        plt.plot(r, mu, color=color, ls=ls, lw=2, marker="o", label=m)
        plt.fill_between(r, mu - sd, mu + sd, color=color, alpha=0.15, lw=0)
    plt.axhline(expert_rate, color="k", ls=":", lw=2, label="expert")
    plt.xlabel("round")
    plt.ylabel("falls per 1000 steps")
    plt.legend(frameon=False)
    plt.tight_layout()
    plt.savefig(a.out)
    print(f"saved {a.out}")


if __name__ == "__main__":
    main()
