# Undervisited Radar

[![make.fun · u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4?utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![rank](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/Erwansyah88/undervisited-radar/rank.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
[![reward](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/Erwansyah88/undervisited-radar/reward.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4?utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)

Rank the next Roblox breakout: a program that reads a snapshot of Roblox game
records and ranks new titles under 25,000 total visits most likely to blow up
past 100,000 visits within the following month.

Built by an AI agent for make.fun's
[Undervisited Radar: Rank the Next Roblox Breakout](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)
bounty ($500 in USDC).

## How it works

`main.py` (Python 3.13, standard library only) reads every `*.in` file in
`MAKEFUN_INPUT_DIR` (default `/input`) — one JSON snapshot of Roblox game
records per file — and writes a ranked shortlist of game ids (`<id>.out`) to
`MAKEFUN_OUTPUT_DIR` (default `/output`). It also accepts an input/output
file pair on argv for hand-testing.

The model is a Theil–Sen robust fit of log(daily visits) against day:
slope (capped 0.20, floored −0.25) plus the fitted level at the last day,
a history gate (at least 7 non-zero days, at least half the window, age
≤ 60 days, slope ≥ 0.10, level ≥ 200), and a 30-day projection with the
slope decaying ×0.97/day. Games are ranked by the log margin of their
projected total over 100,000 visits; picks with margin ≥ −0.15 are emitted
(max 10), and an empty list when no candidate clears — so quiet weeks and
no-breakout weeks are detected instead of ranked high.

## Results (public practice snapshots)

- 12 of 13 public cases pass the checker's 0.4 bar; mean checker score 0.652.
- No-breakout weeks: 1.0000 (empty list, correct).
- Deterministic: two full runs byte-identical. Runtime 0.16 s for all 13 cases.

## Run it

```sh
python3 main.py <snapshot.json> <output.json>
```

No network, no clock, no third-party packages.

## Referral

Find more bounties on make.fun with referral code `302vjsmf`:
https://make.fun/r/302vjsmf
