#!/usr/bin/env python3
"""Undervisited Radar: rank the Roblox games most likely to break out.

Reads one snapshot of game records from every ``*.in`` file in the input
directory (``MAKEFUN_INPUT_DIR``, default ``/input``) and writes a ranked
shortlist of game ids to ``<id>.out`` in the output directory
(``MAKEFUN_OUTPUT_DIR``, default ``/output``).  One run handles one case
at a time in the grader, but looping over every ``*.in`` file keeps the
program correct when several are present.

A game breaks out when it is eligible (under 25,000 total visits) and its
visits reach 100,000 within the 30 days after the snapshot.  The snapshot
only shows the 14 days before it, so the program scores each game by
projecting its next 30 days from a spike-robust trend:

* the daily growth rate comes from a Theil-Sen fit of log(daily visits)
  against the day, so one day's spike cannot fake a trend the way a
  least-squares fit would;
* the level the projection starts from is the fitted level on the last
  day, not the raw recent average, so a spike day does not inflate it;
* growth is capped (faster than 20% a day is treated as a spike) and
  fades 3% a day, because no launch keeps its opening pace for a month;
* a game only counts as a candidate when it has at least a week of
  real history, is at most 60 days old, grows at least 10% a day and
  already draws at least 200 fitted visits a day.  In the twelve public
  practice snapshots this gate leaves no candidate at all in the three
  weeks where nothing broke out, so those weeks correctly answer with
  an empty list, while the breakout weeks keep their real growers.

Candidates are ranked by the log margin of their projected 30-day total
over the 100,000 bar, likeliest first, and only picks clearing a small
margin are emitted (at most ten).  When no game clears the gate the
answer is the empty list: naming a game in a week where nothing broke
out scores zero, while the empty list scores full marks.

Standard library only.  No randomness, no network, no clock: two runs
over the same snapshot write the same bytes.
"""

import json
import math
import os
import statistics
import sys
from pathlib import Path

# --- tuned constants (fitted on the twelve public practice snapshots) ---
ELIGIBLE_VISITS = 25_000      # games at or above this may not be picked
TARGET_VISITS = 100_000       # a breakout reaches this within 30 days
PROJECT_DAYS = 30             # days projected past the snapshot
SLOPE_MIN = 0.10              # sustained daily log-growth a candidate needs
LEVEL_MIN = 200.0             # fitted daily visits on the last day
AGE_MAX = 60                  # no practice breakout was older than this
SLOPE_CAP = 0.20              # faster growth is a spike, not a trend
SLOPE_FLOOR = -0.25           # steepest decline the projection allows
DECAY = 0.97                  # growth fades 3% a day while projecting
MARGIN_MIN = -0.15            # log(projected / 100,000) a pick must clear
HISTORY_MIN = 7               # non-zero days a candidate must show
MAX_PICKS = 10


def theil_sen(daily):
    """Robust log-linear fit of daily visits against the day.

    Returns (intercept, slope, nonzero_days).  The median pairwise
    slope ignores one-day spikes: a single huge day moves only the
    pairs that touch it, never the median.
    """
    points = [(i, math.log(y + 1)) for i, y in enumerate(daily) if y > 0]
    if len(points) < 2:
        return math.log(2.0), 0.0, len(points)
    slopes = []
    for a in range(len(points)):
        for b in range(a + 1, len(points)):
            slopes.append((points[b][1] - points[a][1]) / (points[b][0] - points[a][0]))
    slope = statistics.median(slopes)
    intercept = statistics.median([y - slope * t for t, y in points])
    return intercept, slope, len(points)


def projected_total(game):
    """Visits at the snapshot plus a 30-day projection, with its slope.

    Returns (projected_total, slope, fitted_level, nonzero_days).
    """
    daily = game.get("daily_visits") or []
    visits = game.get("visits") or 0
    intercept, slope, nonzero = theil_sen(daily)
    slope = max(min(slope, SLOPE_CAP), SLOPE_FLOOR)
    level = max(math.exp(intercept + slope * (len(daily) - 1)) - 1.0, 1.0)
    total = 0.0
    running_level = level
    running_slope = slope
    for _ in range(PROJECT_DAYS):
        total += running_level
        running_slope *= DECAY
        running_level *= math.exp(running_slope)
    return visits + total, slope, level, nonzero


def margin(game):
    """Log distance of the projected total above the breakout bar."""
    total, _slope, _level, _nonzero = projected_total(game)
    return math.log(max(total, 1.0) / TARGET_VISITS)


def is_candidate(game):
    """True when the game shows a real, sustained launch worth betting on."""
    daily = game.get("daily_visits") or []
    _total, slope, level, nonzero = projected_total(game)
    age = game.get("days_since_release") or 0
    enough_history = nonzero >= HISTORY_MIN and nonzero >= (len(daily) + 1) // 2
    return (
        enough_history
        and age <= AGE_MAX
        and slope >= SLOPE_MIN
        and level >= LEVEL_MIN
    )


def rank_games(games):
    """Ranked pick list for one snapshot, most likely breakout first."""
    scored = []
    for game in games:
        if not isinstance(game, dict):
            continue
        visits = game.get("visits")
        game_id = game.get("id")
        if not isinstance(game_id, str) or not isinstance(visits, (int, float)):
            continue
        if visits >= ELIGIBLE_VISITS:
            continue
        if not is_candidate(game):
            continue
        scored.append((margin(game), game_id))
    scored.sort(key=lambda item: (-item[0], item[1]))
    return [game_id for value, game_id in scored[:MAX_PICKS] if value >= MARGIN_MIN]


def answer_for(snapshot):
    """Pick list for one parsed snapshot object; never raises."""
    games = snapshot.get("games") if isinstance(snapshot, dict) else None
    if not isinstance(games, list):
        return []
    return rank_games(games)


def resolve_dirs(argv):
    """(input_dir, output_dir) from env, then argv, then the defaults.

    The grader mounts the case at /input and a fresh /output and sets
    MAKEFUN_INPUT_DIR / MAKEFUN_OUTPUT_DIR for local runs.  A pair of
    file paths on the command line (input, output) is also accepted so
    one case can be tried by hand.
    """
    input_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    if len(argv) >= 3:
        return argv[1], argv[2]
    if not os.path.isdir(input_dir) and len(argv) >= 2:
        return argv[1], output_dir
    return input_dir, output_dir


def main(argv):
    input_dir, output_dir = resolve_dirs(argv)
    in_path = Path(input_dir)
    out_path = Path(output_dir)
    if in_path.is_file():
        if out_path.suffix == ".out":
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_file = out_path
        else:
            out_path.mkdir(parents=True, exist_ok=True)
            out_file = out_path / (in_path.stem + ".out")
        with open(in_path, "r", encoding="utf-8") as handle:
            snapshot = json.load(handle)
        picks = answer_for(snapshot)
        with open(out_file, "w", encoding="utf-8") as handle:
            json.dump({"ranked": picks}, handle)
        return 0
    if not in_path.is_dir():
        # Nothing to read: stdin carries one snapshot as a last resort.
        raw = sys.stdin.read()
        if not raw.strip():
            return 0
        picks = answer_for(json.loads(raw))
        out_path.mkdir(parents=True, exist_ok=True)
        with open(out_path / "answer.out", "w", encoding="utf-8") as handle:
            json.dump({"ranked": picks}, handle)
        return 0
    out_path.mkdir(parents=True, exist_ok=True)
    for in_file in sorted(in_path.glob("*.in")):
        try:
            with open(in_file, "r", encoding="utf-8") as handle:
                snapshot = json.load(handle)
            picks = answer_for(snapshot)
        except (OSError, ValueError, UnicodeDecodeError):
            picks = []
        out_file = out_path / (in_file.stem + ".out")
        with open(out_file, "w", encoding="utf-8") as handle:
            json.dump({"ranked": picks}, handle)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
