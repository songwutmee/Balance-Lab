"""Balance Lab: simulate and analyze gacha and drop-table economy.

    py balancelab.py sim configs/standard_banner.json
    py balancelab.py compare configs/standard_banner.json configs/generous_banner.json
    py balancelab.py drops configs/drop_table.example.json
    py balancelab.py check configs/standard_banner.json

Each command prints a summary and writes a self-contained HTML report.
"""
from __future__ import annotations

import csv as csv_module

import click
from rich.console import Console
from rich.table import Table

import gacha
import droptable
import report

console = Console()


def _economy(banner, chase):
    if banner.income_per_day <= 0:
        return None
    d = banner.income_per_day
    return {
        "days_median": chase["median_cost"] / d,
        "days_p90": chase["p90_cost"] / d,
        "days_p99": chase["p99_cost"] / d,
    }


@click.group()
def cli():
    """Simulate and analyze gacha and drop-table economy."""


@cli.command()
@click.argument("config", type=click.Path(exists=True))
@click.option("--players", default=100_000, help="how many players to simulate")
@click.option("--seed", default=0, help="random seed for a repeatable run")
@click.option("--report", "report_path", default="sim_report.html", help="HTML report output")
@click.option("--csv", "csv_path", type=click.Path(), help="write one row per simulated player to this CSV")
def sim(config, players, seed, report_path, csv_path):
    """Monte Carlo a banner and report the pull distribution."""
    banner = gacha.load_banner(config)
    result = gacha.simulate(banner, players=players, seed=seed)
    cost = gacha.effective_pull_cost(banner)

    target_stats = gacha.summarize(result["to_target"], cost)
    featured_stats = None
    chase = target_stats
    if "to_featured" in result:
        featured_stats = gacha.summarize(result["to_featured"], cost)
        chase = featured_stats

    econ = _economy(banner, chase)

    table = Table(title=f"{banner.name}  ({players:,} players)")
    table.add_column("Outcome", style="cyan")
    for col in ("mean", "median", "p90", "p99", "worst", f"mean {banner.currency}"):
        table.add_column(col, justify="right")
    table.add_row(banner.target.name, f"{target_stats['mean']:.1f}", str(target_stats["median"]),
                  str(target_stats["p90"]), str(target_stats["p99"]), str(target_stats["worst"]),
                  f"{target_stats['mean_cost']:,.0f}")
    if featured_stats:
        table.add_row(f"{banner.featured.name} (50/50)", f"{featured_stats['mean']:.1f}",
                      str(featured_stats["median"]), str(featured_stats["p90"]),
                      str(featured_stats["p99"]), str(featured_stats["worst"]),
                      f"{featured_stats['mean_cost']:,.0f}")
    console.print(table)

    if banner.bonus_every > 0 and banner.bonus_extra > 0:
        console.print(f"Shop bonus: {banner.bonus_extra} free pull(s) every {banner.bonus_every} paid, "
                      f"effective cost {cost:,.1f} {banner.currency}/pull.")

    if econ:
        console.print(f"Free player at {banner.income_per_day:g} {banner.currency}/day: "
                      f"[bold]{econ['days_median']:.0f}[/] days to the median result, "
                      f"[bold]{econ['days_p99']:.0f}[/] days in the worst 1%.")

    report.write_sim_report(report_path, banner, result, target_stats, featured_stats, econ)
    console.print(f"\nReport: [green]{report_path}[/]")

    if csv_path:
        _write_sim_csv(csv_path, result)
        console.print(f"CSV: [green]{csv_path}[/]")


def _write_sim_csv(path, result):
    has_featured = "to_featured" in result
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv_module.writer(f)
        header = ["player", "pulls_to_target"] + (["pulls_to_featured"] if has_featured else [])
        writer.writerow(header)
        for i in range(result["players"]):
            row = [i + 1, int(result["to_target"][i])]
            if has_featured:
                row.append(int(result["to_featured"][i]))
            writer.writerow(row)


@cli.command()
@click.argument("config_a", type=click.Path(exists=True))
@click.argument("config_b", type=click.Path(exists=True))
@click.option("--players", default=100_000)
@click.option("--seed", default=0)
@click.option("--report", "report_path", default="compare_report.html")
def compare(config_a, config_b, players, seed, report_path):
    """Run two banners and report the difference side by side."""
    a = gacha.load_banner(config_a)
    b = gacha.load_banner(config_b)
    sim_a = gacha.simulate(a, players=players, seed=seed)
    sim_b = gacha.simulate(b, players=players, seed=seed)
    stats_a = gacha.summarize(sim_a.get("to_featured", sim_a["to_target"]), gacha.effective_pull_cost(a))
    stats_b = gacha.summarize(sim_b.get("to_featured", sim_b["to_target"]), gacha.effective_pull_cost(b))

    table = Table(title="A/B compare (pulls to featured)")
    table.add_column("Metric", style="cyan")
    table.add_column(a.name, justify="right")
    table.add_column(b.name, justify="right")
    table.add_column("change", justify="right")
    for label, key in (("median", "median"), ("p90", "p90"), ("p99", "p99"),
                       ("mean", "mean"), (f"mean {a.currency}", "mean_cost")):
        va, vb = stats_a[key], stats_b[key]
        delta = vb - va
        color = "red" if delta > 0 else "green"
        table.add_row(label, f"{va:,.1f}", f"{vb:,.1f}", f"[{color}]{delta:+,.1f}[/]")
    console.print(table)

    report.write_compare_report(report_path, a, sim_a, stats_a, b, sim_b, stats_b)
    console.print(f"\nReport: [green]{report_path}[/]")


@cli.command()
@click.argument("table_path", type=click.Path(exists=True))
@click.option("--pull-cost", type=float, help="cost per pull (needed for CSV, or to override)")
@click.option("--report", "report_path", default="drops_report.html")
def drops(table_path, pull_cost, report_path):
    """Analyze a weighted drop table (JSON or CSV)."""
    tbl = droptable.load_table(table_path)
    if pull_cost is not None:
        tbl.pull_cost = pull_cost
    analysis = droptable.analyze(tbl)

    view = Table(title=tbl.name)
    view.add_column("Item", style="cyan")
    view.add_column("drop rate", justify="right")
    view.add_column("value", justify="right")
    view.add_column("pulls for one", justify="right")
    for r in analysis["rows"]:
        view.add_row(r["name"], f"{r['prob'] * 100:.2f}%", f"{r['value']:g}",
                     f"{r['pulls_for_one']:.1f}")
    console.print(view)
    console.print(f"Value per pull: [bold]{analysis['ev_per_pull']:.1f}[/] {tbl.currency}   "
                  f"Return ratio: [bold]{analysis['roi']:.2f}x[/]")
    if analysis["pulls_for_all"]:
        console.print(f"Pulls to collect one of every item: [bold]{analysis['pulls_for_all']:.1f}[/]")

    report.write_drops_report(report_path, tbl, analysis)
    console.print(f"\nReport: [green]{report_path}[/]")


@cli.command()
@click.argument("config", type=click.Path(exists=True))
@click.option("--pulls", type=int, help="a pull budget to evaluate")
def odds(config, pulls):
    """Exact odds of getting the item within a pull budget."""
    banner = gacha.load_banner(config)
    if banner.featured.enabled:
        pmf = gacha.featured_pmf(banner)
        label = banner.featured.name
    else:
        _, pmf = gacha.analytic_mean(banner.target)
        label = banner.target.name

    if pulls:
        pct = gacha.chance_within(pmf, pulls) * 100
        console.print(f"With [bold]{pulls}[/] pulls, chance at the {label}: [bold]{pct:.1f}%[/]")

    table = Table(title=f"Odds for the {label}")
    table.add_column("Save up", justify="right")
    table.add_column("to be this sure")
    for c in (0.5, 0.75, 0.9, 0.99):
        table.add_row(f"{gacha.pulls_for_chance(pmf, c)} pulls", f"{int(c * 100)}% chance")
    console.print(table)


@cli.command()
@click.argument("config", type=click.Path(exists=True))
@click.option("--players", default=200_000)
def check(config, players):
    """Cross-check the simulator against the exact closed-form result."""
    banner = gacha.load_banner(config)
    exact, _ = gacha.analytic_mean(banner.target)
    result = gacha.simulate(banner, players=players, seed=0)
    sim_mean = float(result["to_target"].mean())
    error = abs(sim_mean - exact) / exact * 100

    console.print(f"Exact mean pulls to {banner.target.name}: [bold]{exact:.3f}[/]")
    console.print(f"Simulated mean ({players:,} players): [bold]{sim_mean:.3f}[/]")
    if error < 0.5:
        console.print(f"[green]Match within {error:.2f}%.[/] The simulator agrees with the math.")
    else:
        console.print(f"[red]Off by {error:.2f}%.[/] Check the model.")


if __name__ == "__main__":
    cli()
