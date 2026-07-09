<div align="center">

# Balance Lab

*A gacha and drop-table balance simulator. Set the rates and pity rules, and see what a banner really costs a player before it ships. Works in a browser or on the command line.*

</div>

<a href="https://songwutmee.github.io/Balance-Lab/">
  <img src="report_preview_to_show.png" alt="Balance Lab report, click to open the live demo" />
</a>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white" />
  <img src="https://img.shields.io/badge/NumPy-013243?style=flat-square&logo=numpy&logoColor=white" />
  <img src="https://img.shields.io/badge/JavaScript-000000?style=flat-square&logo=javascript" />
  <img src="https://img.shields.io/badge/Click-000000?style=flat-square" />
  <img src="https://img.shields.io/badge/Rich-FAE742?style=flat-square&logoColor=black" />
</p>

<p align="center">
  <a href="https://songwutmee.github.io/Balance-Lab/"><img src="https://img.shields.io/badge/Open%20Live%20Demo-F5F5F5?style=for-the-badge&logoColor=black" /></a>
</p>

The average is the wrong number to build a gacha around. "62 pulls on average for a 5-star" hides the player who spent 90, and the one who lost the 50/50 and needed 170 for the character they actually wanted. Balance Lab runs a banner through tens of thousands of pretend players and shows the whole spread, so you can see the median, the unlucky ones, and the worst 1 percent before a rate ever ships.

## The idea

A gacha is a paid random draw. You spend currency, hope for a rare item. A flat draw isn't fair, because luck has a long tail: at a 0.6 percent rate, most people get the item after a reasonable number of pulls, but some spend hundreds. Live games fix this with a **pity** system, and that's what's modeled here, in three parts:

- **Base rate**: the small chance on every pull.
- **Soft pity**: after a certain number of pulls, the rate starts climbing.
- **Hard pity**: a pull where the item is just guaranteed.

On top of that, most banners run a **50/50**: when you finally get the rare item, there's a coin flip on whether it's the one actually featured. Lose that flip and the next rare one is guaranteed to be it. That's why results always split into two groups: people who won the 50/50, and people who lost it and had to go again.

## Open it in a browser

`index.html` is the whole thing on one page, nothing to install. Set the banner at the top and everything below updates instantly, computed live from 100,000 pretend players right there in the browser. Underneath that you can pull the banner yourself and see how your luck stacks up. Just open the file, or double-click `start.bat`.

## Setting the banner

Type a number, or click a preset to fill everything in for you.

| Field | What it does | Why you'd touch it |
| --- | --- | --- |
| 5-star rate % | Base chance per pull, before pity kicks in | Lower for a rarer item, higher to make it common |
| Soft pity from pull | Where the rate starts climbing | Move it earlier if the base rate is really low, so it doesn't feel hopeless |
| Rate climb % / pull | How fast it climbs after that | Bigger steps mean it reaches the guarantee sooner |
| Hard pity (guarantee) | The pull where you're just handed the item | Set it to 50 and nobody ever needs more than 50 pulls |
| Gems per pull | Cost of one pull | This is what turns pull counts into real money |
| Featured 50/50 % | Odds the item you get is the one you wanted | Push it above 50 to make the banner friendlier |
| Free pull every | Buy this many, the counter resets | Set to 10 for a "buy 10 get some free" shop deal, or leave at 0 |
| Free pulls given | How many free ones that deal gives you | Goes with the field above, these don't cost gems |

Want a banner that always guarantees the item by pull 50? Set **Hard pity** to 50 and **Soft pity from pull** a bit lower, like 40, so the climb feels smooth instead of sudden.

A free-pull deal doesn't change how many pulls you need, only what they cost. "10 paid, 1 free" turns every 11 pulls into 10 gem charges, so every cost number on the page quietly gets cheaper without the odds changing at all.

## Reading the report

Before anyone spends a thing, this section predicts what the banner will cost a normal player. The computer plays it out 100,000 times so the answer is steady, not just one lucky or unlucky run.

| Number | Meaning |
| --- | --- |
| Median pulls | The typical player. Half do better, half do worse. |
| 90th pct | An unlucky player. Only 10 percent do worse than this. |
| 99th pct | The worst 1 percent. This is the real pain point. |
| Mean gems | Average currency spent to land the featured item. |

The chart is a histogram: how many pulls it took across the bottom, how many players landed there up the side, dashed lines marking the median, 90th, and 99th percentiles. You'll usually see two humps, one for the people who won the 50/50, one for the people who lost it and had to try again.

Don't just look at the average. A rate can look fine on paper and still wreck the unlucky 1 percent, and those are exactly the players who leave the bad reviews.

## Try it yourself

Play the banner you just built, one pull at a time. Add gems, hit pull, watch the pity bar creep toward the guarantee. Land a 5-star and a bright card pops up telling you if it's featured or not. The line underneath compares your luck to the median above, so you can feel just how far one run can drift from what's "normal." Any free-pull deal you set kicks in automatically as you go, no extra charge.

Next to the chart above, there's a **Download CSV** button. It saves the raw simulated pulls, one row per player, so you can drop it straight into Excel or Sheets if you want to dig further.

## The command-line tool

```bash
py balancelab.py sim configs/standard_banner.json
py balancelab.py sim configs/standard_banner.json --csv sim_pulls.csv
py balancelab.py compare configs/standard_banner.json configs/generous_banner.json
py balancelab.py odds configs/standard_banner.json --pulls 80
py balancelab.py drops configs/drop_table.example.json
py balancelab.py check configs/standard_banner.json
```

- **sim** runs a banner and prints the pull distribution and cost. Add `--csv` to dump one row per simulated player.
- **compare** runs two banners side by side, basically A/B testing without touching a live game.
- **odds** works out, exactly, your odds of the featured item within a given pull budget.
- **drops** analyzes a weighted loot table (JSON or CSV): real drop rate, value per pull, how long to collect the set.
- **check** double-checks the simulator against the exact math, so you know it's not just making numbers up.

Install with `pip install -r requirements.txt`. The browser page needs absolutely nothing.

## Config

A banner is just one JSON file:

```json
{
  "name": "Standard 5-star banner",
  "currency": "gems",
  "pull_cost": 160,
  "income_per_day": 60,
  "target": {
    "base_rate": 0.006,
    "hard_pity": 90,
    "soft_pity_start": 74,
    "soft_pity_step": 0.06
  },
  "featured": { "enabled": true, "chance": 0.5, "name": "Featured character" },
  "bonus": { "every": 10, "extra": 1 }
}
```

`base_rate` is the chance per pull before soft pity kicks in. From `soft_pity_start` it climbs by `soft_pity_step` each pull until `hard_pity`, where the item is just guaranteed. `featured.chance` is the 50/50. `income_per_day` is optional, it drives the free-to-play pace numbers. `bonus` is optional too: `extra` free pulls for every `every` paid ones, which lowers every cost figure without touching the odds. A drop table is just a list of weighted items, JSON or CSV, `name, weight, value`.

## How it works

Given a banner config, `gacha.py` builds the pity curve and runs a vectorized Monte Carlo over 100,000 players with NumPy, then reads off the median, the tails, and the cost. The same file also works out the distribution exactly with closed-form math, and the `check` command compares the two, so you're not just trusting a simulation blindly. `droptable.py` handles the drop-table math the same way. `report.py` turns a result into one self-contained HTML file with hand-drawn inline SVG charts, no chart library needed. `index.html` runs the same pity model over again in plain JavaScript, so the whole set-it-and-see-it loop works right in a browser, nothing to install.

## Tech stack

Python, NumPy, Click, and Rich for the analysis engine and command line. Plain JavaScript, HTML, and inline SVG for the browser page and every chart in it, no framework, no charting library, nothing extra to load.

## Notes

See [NOTES.md](NOTES.md) for the longer writeup: the problem this solves, how it's checked for correctness, what it's actually worth, and where it stops being useful.
