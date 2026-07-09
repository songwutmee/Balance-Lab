# Evaluation Notes

Short writeup of why this tool exists, how it was checked, what it is worth, and its limits.

## Problem

Gacha and reward economy get tuned by feel and by spreadsheet, and both hide the tail. A single expected value like "62 pulls for a 5-star" is an average of two very different groups: people who hit early, and people who ride pity all the way to the guarantee. The number that actually causes refunds and bad reviews is the worst 1 percent, and a mean does not show it. Designers need the shape of the outcome, not one point on it.

The other half of the problem is speed. When someone asks "what if we move the rate from 1 percent to 1.5 percent", the honest answer usually takes a spreadsheet rebuild or a guess. It should take a few seconds.

## What the tool does

One command runs a banner over 100,000 simulated players using a pity model that matches live games: a base rate, a soft pity that ramps the rate, a hard pity guarantee, and a 50/50 on the featured item. It reports the median, the 90th and 99th percentiles, the currency cost, and a histogram, in the terminal and as a self-contained HTML file a non-programmer can open. A compare command runs two configs and shows the difference, which is A/B testing on paper before it costs a live patch. An odds command answers the question a player and a designer both ask, exactly and without simulating: with this many pulls, what is the chance at the featured item, and how many pulls to be 90 percent sure. A drop-table command gives the real per-item odds, the value returned per pull, and how long it takes to collect a set.

Two smaller pieces round it out. A banner can define a shop bonus (say, one free pull for every ten paid), and every cost figure in the tool accounts for it automatically, since the free pulls do not change the odds, only the money. And the raw pull counts behind any simulation can be exported as a CSV, one row per simulated player, so someone can pull the numbers into a spreadsheet the team already uses instead of trusting the summary alone.

The same model also runs as a standalone browser page (`index.html`), with no install and no server. Editing a rate updates the whole analysis on the spot, and a hand-pull mode lets anyone feel the pity curve rather than just read numbers about it. This turns the tool from something only the person who ran the script can see into something a whole team can open and try in a few seconds.

## How it is validated

A simulation is only useful if it is correct, so the tool ships with a way to prove it. The pity curve has an exact closed-form average that can be computed without any simulation, by walking the curve once and tracking the chance of not having hit yet at each pull. The `check` command runs both and compares them. On the standard banner the exact mean is 62.30 pulls and the simulated mean over 200,000 players is 62.26, a gap of 0.06 percent. The featured average lands at 93.5 pulls, which matches the roughly 93 to 94 that live 50/50 banners are known for. The model is not just plausible, it agrees with the math.

## Productivity impact

The slow path is a designer building a Monte Carlo in a spreadsheet, or shipping a rate and watching the data come back a week later. This runs 100,000 players in well under a second and answers the "what if" the moment it is asked. Because a banner is one small JSON file, a balance change is a one-line edit and a rerun, and the HTML report can go straight into a design doc or a review without anyone rerunning anything.

## Limits and risks

- It models the pull mechanics, not player psychology. It says how many pulls a rate costs, not whether a player will spend that much or churn instead.
- It assumes a clean start at zero pity. Carried-over pity from a previous banner would shift the distribution, and that is not modeled yet.
- The featured model is a single 50/50 with a guarantee. Games with capturing systems, sparks, or multi-tier pity would need the model extended.
- The value in a drop table is whatever number you give it. The tool does the math on that value, it does not decide what a reward is worth.

## Where it fits

This is the analysis stage of the same pipeline the other two tools sit in. Texture Lab generates assets, AssetLint validates them, and this measures the economy those assets ship inside. All three are small, single-purpose command-line tools with a readable report, built to be handed to a team and run without a walkthrough.
