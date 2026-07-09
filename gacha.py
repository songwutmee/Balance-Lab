"""Gacha pull model and Monte Carlo simulation.

A pull is not a flat coin flip. Real banners use a pity system: a low base
rate, a soft pity where the rate climbs after a set number of pulls, and a
hard pity that guarantees the item. On top of that a featured banner runs a
50/50: the first copy has a chance of being the featured item, and losing that
roll guarantees the next one.

This module builds that model from a config and runs it over many simulated
players. It also computes the exact result in closed form, which is used to
check the simulator (see `analytic_mean`).
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np


@dataclass
class Target:
    name: str
    base_rate: float
    hard_pity: int
    soft_pity_start: int
    soft_pity_step: float


@dataclass
class Featured:
    enabled: bool
    chance: float
    name: str


@dataclass
class Banner:
    name: str
    currency: str
    pull_cost: float
    target: Target
    featured: Featured
    income_per_day: float
    bonus_every: int = 0
    bonus_extra: int = 0


def load_banner(path) -> Banner:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    t = data["target"]
    target = Target(
        name=t.get("name", "target"),
        base_rate=float(t["base_rate"]),
        hard_pity=int(t["hard_pity"]),
        soft_pity_start=int(t.get("soft_pity_start", t["hard_pity"])),
        soft_pity_step=float(t.get("soft_pity_step", 0.0)),
    )
    f = data.get("featured", {})
    featured = Featured(
        enabled=bool(f.get("enabled", False)),
        chance=float(f.get("chance", 0.5)),
        name=f.get("name", "featured"),
    )
    bonus = data.get("bonus", {})
    return Banner(
        name=data.get("name", Path(path).stem),
        currency=data.get("currency", "pulls"),
        pull_cost=float(data.get("pull_cost", 1)),
        target=target,
        featured=featured,
        income_per_day=float(data.get("income_per_day", 0)),
        bonus_every=int(bonus.get("every", 0)),
        bonus_extra=int(bonus.get("extra", 0)),
    )


def effective_pull_cost(banner: "Banner") -> float:
    """Average cost per pull once free bonus pulls are counted in.

    If a shop rule gives `bonus_extra` free pulls for every `bonus_every` paid
    ones, a long run of N pulls only costs N * every / (every + extra), since
    a fraction of the pulls made are free. With no bonus configured this is
    just `pull_cost`.
    """
    if banner.bonus_every <= 0 or banner.bonus_extra <= 0:
        return banner.pull_cost
    cycle = banner.bonus_every + banner.bonus_extra
    return banner.pull_cost * banner.bonus_every / cycle


def pull_prob(pity: int, t: Target) -> float:
    """Chance of hitting the target on a single pull, given the pity counter.

    `pity` is how many pulls have gone by since the last target (1 on the first
    pull after a reset). At hard pity the item is guaranteed.
    """
    if pity >= t.hard_pity:
        return 1.0
    if pity >= t.soft_pity_start:
        ramp = (pity - t.soft_pity_start + 1) * t.soft_pity_step
        return min(t.base_rate + ramp, 1.0)
    return t.base_rate


def prob_table(t: Target) -> np.ndarray:
    """Per-pull probability for pity 1..hard_pity, as an array."""
    return np.array([pull_prob(n, t) for n in range(1, t.hard_pity + 1)])


def analytic_mean(t: Target) -> tuple[float, np.ndarray]:
    """Exact average pulls to one target, and the full distribution.

    No simulation. Walks the pity curve once and tracks the chance of surviving
    (not hitting) up to each pull. Used to verify the Monte Carlo run.
    """
    survive = 1.0
    mean = 0.0
    pmf = np.zeros(t.hard_pity + 1)
    for n in range(1, t.hard_pity + 1):
        p = pull_prob(n, t)
        mass = survive * p
        pmf[n] = mass
        mean += n * mass
        survive *= 1.0 - p
    return mean, pmf


def featured_pmf(banner: Banner) -> np.ndarray:
    """Exact distribution of pulls to the featured item.

    Winning the 50/50 takes one pity cycle. Losing it takes two (the second is
    guaranteed featured), which is the first cycle convolved with itself. The
    result is the weighted mix of those two paths. No simulation.
    """
    _, cycle = analytic_mean(banner.target)
    if not banner.featured.enabled:
        return cycle
    lost = np.convolve(cycle, cycle)
    won = np.zeros_like(lost)
    won[: cycle.size] = cycle
    c = banner.featured.chance
    return c * won + (1.0 - c) * lost


def chance_within(pmf: np.ndarray, pulls: int) -> float:
    """Probability of hitting within a pull budget."""
    if pulls >= pmf.size - 1:
        return float(pmf.sum())
    return float(pmf[: pulls + 1].sum())


def pulls_for_chance(pmf: np.ndarray, confidence: float) -> int:
    """Smallest pull budget that reaches the given confidence."""
    cdf = np.cumsum(pmf)
    return int(np.searchsorted(cdf, confidence))


def _sim_cycle(rng, probs: np.ndarray, n: int) -> np.ndarray:
    """Pulls to one target for n players, given the per-pity probabilities."""
    rolls = rng.random((n, probs.size))
    hits = rolls < probs
    return np.argmax(hits, axis=1) + 1


def simulate(banner: Banner, players: int = 100_000, seed: int = 0) -> dict:
    """Run the banner for many players and return their pull counts.

    Returns pulls to the first target for every player, and if the banner has a
    featured item, pulls to the first featured copy (accounting for the 50/50).
    """
    rng = np.random.default_rng(seed)
    probs = prob_table(banner.target)

    to_target = _sim_cycle(rng, probs, players)
    out = {"players": players, "to_target": to_target}

    f = banner.featured
    if f.enabled:
        won = rng.random(players) < f.chance
        second = _sim_cycle(rng, probs, players)
        to_featured = to_target + np.where(won, 0, second)
        out["to_featured"] = to_featured
        out["won_5050"] = won
    return out


def summarize(pulls: np.ndarray, pull_cost: float) -> dict:
    """Headline numbers for a set of pull counts."""
    return {
        "mean": float(np.mean(pulls)),
        "median": int(np.median(pulls)),
        "p90": int(np.percentile(pulls, 90)),
        "p99": int(np.percentile(pulls, 99)),
        "worst": int(pulls.max()),
        "mean_cost": float(np.mean(pulls) * pull_cost),
        "median_cost": float(np.median(pulls) * pull_cost),
        "p90_cost": float(np.percentile(pulls, 90) * pull_cost),
        "p99_cost": float(np.percentile(pulls, 99) * pull_cost),
    }


def histogram(pulls: np.ndarray, bins: int = 40) -> tuple[np.ndarray, np.ndarray]:
    """Counts and bin edges, for the report charts."""
    counts, edges = np.histogram(pulls, bins=bins)
    return counts, edges
