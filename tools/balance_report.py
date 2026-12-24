#!/usr/bin/env python3
"""Merges the JSON lines of tools/balance_probe.gd and tools/weapon_probe.gd into the markdown
tables of docs/reference/tuning-v016-measured.md.

python3 tools/balance_report.py RAW_DIR > tables.md

File names in RAW_DIR (the experiment's convention):
  surv_c<N>_*.jsonl     balance_probe kit runs (the survival curve; floors 1-4 use seeds 0-23)
  melee_c<N>.jsonl, ranged_c<N>.jsonl   balance_probe melee-only and ranged-only runs
  closein_c<N>.jsonl    balance_probe kit runs with --melee-bot
  survclose_c<N>_*.jsonl  the survival curve's runs with --melee-bot (v0.16d: a second row)
  kitmelee_c<N>*.jsonl, kitshot_c<N>*.jsonl   the kit plus melee weapons / plus shot weapons (v0.16d)
  toxic_*.jsonl         balance_probe forced Toxic builds
  weap_c<N>_*.jsonl     weapon_probe rows (one per weapon and seed block)
"""
import glob
import json
import os
import statistics
import sys
from collections import Counter, defaultdict

NAMES = {0: "bare", 1: "Mike", 2: "Jonathan", 3: "Hank", 4: "Vera"}
NEW9 = ["monday", "weekend", "toxic", "deadline", "meeting", "cc", "ooo", "cake", "jam"]
TPS = 60.0


def load(pattern):
    rows = []
    for f in sorted(glob.glob(pattern)):
        with open(f) as fh:
            for line in fh:
                try:
                    rows.append(json.loads(line))
                except json.JSONDecodeError:
                    pass  # a line still being written
    return rows


def alive_after(runs, n):
    """Runs that cleared floor n (a run that hit the time cap without dying stops counting there)."""
    return sum(1 for r in runs if r["floors_cleared"] >= n)


def reached_floor(runs, f):
    return [r for r in runs if len(r["per"]) >= f and r["floors_cleared"] >= f - 1]


def per_room(total, n):
    return "-" if n == 0 else "%.2f" % (total / n)


def pct(a, b):
    return "-" if b == 0 else "%d %%" % round(100.0 * a / b)


def floor_sums(runs, lo, hi):
    s = Counter()
    for r in runs:
        for i, p in enumerate(r["per"][lo - 1:hi]):
            for k, v in p.items():
                if isinstance(v, (int, float)):
                    s[k] += v
    return s


def table_floors(runs_by_char):
    out = ["| Character | Floor | reached | died | survive | ½-hearts per normal room | hits per normal room | s per normal room | ½-hearts per champion room | ½-hearts per boss | boss s | deaths there (room: cause) |",
           "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for c, runs in runs_by_char.items():
        for f in range(1, 5):
            reached = reached_floor(runs, f)
            died = [r for r in reached if r["died_floor"] == f]
            cleared = sum(1 for r in reached if r["floors_cleared"] >= f)
            s = floor_sums(reached, f, f)
            n, b = max(s["normal_n"], 1), max(s["boss_n"], 1)
            causes = Counter("%s: %s" % (r["died_room"], r["cause"].replace(" (contact)", " c").replace(" (shot)", " s")) for r in died)
            out.append("| %s | %d | %d | %d | %s | %.2f | %.2f | %.1f | %s | %.2f | %.1f | %s |" % (
                NAMES[c], f, len(reached), len(died), pct(cleared, len(reached)),
                s["normal_lost"] / n, s["normal_hits"] / n, s["normal_ticks"] / TPS / n,
                per_room(s["champ_lost"], s["champ_n"]), s["boss_lost"] / b, s["boss_ticks"] / TPS / b,
                ", ".join("%s %d" % kv for kv in causes.most_common()) or "-"))
    return "\n".join(out)


def table_floors_all(runs_by_char, floors=14):
    runs = [r for rr in runs_by_char.values() for r in rr]
    out = ["| Floor | reached | died | survive | ½-hearts per normal room | s per normal room | ½-hearts per boss | boss s | main causes |",
           "|---|---|---|---|---|---|---|---|---|"]
    for f in range(1, floors + 1):
        reached = reached_floor(runs, f)
        if not reached:
            break
        died = [r for r in reached if r["died_floor"] == f]
        cleared = sum(1 for r in reached if r["floors_cleared"] >= f)
        s = floor_sums(reached, f, f)
        n, b = max(s["normal_n"], 1), max(s["boss_n"], 1)
        causes = Counter(r["cause"] for r in died)
        out.append("| %d | %d | %d | %s | %.2f | %.1f | %.2f | %.1f | %s |" % (
            f, len(reached), len(died), pct(cleared, len(reached)), s["normal_lost"] / n,
            s["normal_ticks"] / TPS / n, s["boss_lost"] / b, s["boss_ticks"] / TPS / b,
            ", ".join("%s %d" % kv for kv in causes.most_common(3)) or "-"))
    return "\n".join(out)


def table_summary14(runs_by_char, close=None):
    """v0.16d (proposal 9 of #120): with `close` (the same runs played by the bot that closes in,
    --melee-bot) each character gets a second row."""
    out = ["| Character | bot | runs | timed out | rooms cleared to floor 4 (mean) | " + " | ".join("after %d" % n for n in (1, 2, 3, 4, 6, 8, 10, 12, 14)) + " | median run (min) | deaths boss / champion / normal |",
           "|---|---|---|---|---|" + "---|" * 9 + "---|---|"]
    rows = []
    for c, runs in runs_by_char.items():
        rows.append((c, "kit", runs))
        if close and c in close:
            rows.append((c, "closes in", close[c]))
    for c, bot, runs in rows:
        rc = []
        for r in runs:
            s = floor_sums([r], 1, 4)
            rc.append(s["normal_n"] + s["champ_n"] + s["boss_n"])
        dk = Counter(r["died_room"] for r in runs if r["died_floor"])
        out.append("| %s | %s | %d | %d | %.1f | %s | %.1f | %d / %d / %d |" % (
            NAMES[c], bot, len(runs), sum(1 for r in runs if r.get("timed_out")), statistics.mean(rc), " | ".join(pct(alive_after(runs, n), len(runs)) for n in (1, 2, 3, 4, 6, 8, 10, 12, 14)),
            statistics.median(r["minutes"] for r in runs), dk["boss"], dk["champion"], dk["normal"]))
    return "\n".join(out)


def table_causes(runs_by_char, top=12):
    allr = [r for runs in runs_by_char.values() for r in runs if r["died_floor"]]
    by = defaultdict(Counter)
    for r in allr:
        by[r["cause"]][NAMES[r["character"]]] += 1
    tot = Counter(r["cause"] for r in allr)
    out = ["| Cause (last hit) | deaths | Mike | Jonathan | Hank | Vera | floors |", "|---|---|---|---|---|---|---|"]
    for cause, n in tot.most_common(top):
        fl = Counter(r["died_floor"] for r in allr if r["cause"] == cause)
        out.append("| %s | %d | %d | %d | %d | %d | %s |" % (cause, n, by[cause]["Mike"], by[cause]["Jonathan"], by[cause]["Hank"], by[cause]["Vera"],
                                                          ", ".join("%d:%d" % kv for kv in sorted(fl.items()))))
    return "\n".join(out)


def table_builds(builds):
    out = ["| Character | Build | runs | alive after 1 | after 2 | after 3 | after 4 | ½-hearts per normal room, 1-4 | s per normal room, 1-4 | ½-hearts per boss | boss s | deaths on floors 1-4: boss / champion / normal | player projectiles (melee build) |",
           "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for (c, b), runs in sorted(builds.items()):
        s = floor_sums(runs, 1, 4)
        dk = Counter(r["died_room"] for r in runs if 0 < r["died_floor"] <= 4)
        leak = sum(r.get("shots_leaked", 0) for r in runs)
        out.append("| %s | %s | %d | %s | %s | %s | %s | %.2f | %.1f | %.2f | %.1f | %d / %d / %d | %s |" % (
            NAMES[c], b, len(runs), *(pct(alive_after(runs, n), len(runs)) for n in (1, 2, 3, 4)),
            s["normal_lost"] / max(s["normal_n"], 1), s["normal_ticks"] / TPS / max(s["normal_n"], 1),
            s["boss_lost"] / max(s["boss_n"], 1), s["boss_ticks"] / TPS / max(s["boss_n"], 1), dk["boss"], dk["champion"], dk["normal"],
            "%d" % leak if b == "melee" else ""))
    return "\n".join(out)


def table_status_enemy(runs_by_char):
    ids = next(iter(runs_by_char.values()))[0]["statuses"]
    out = ["| Status | " + " | ".join("%s: landings / min, on %% of colleague-time" % NAMES[c] for c in runs_by_char) + " | runs with at least one landing |",
           "|---|" + "---|" * len(runs_by_char) + "---|"]
    for k, sid in enumerate(ids):
        cells = []
        any_runs = 0
        total = 0
        for c, runs in runs_by_char.items():
            app = sum(r["en_apply"][k] for r in runs)
            on = sum(r["en_on"][k] for r in runs)
            et = sum(r["en_ticks"] for r in runs)
            mins = sum(sum(p["combat_ticks"] for p in r["per"]) for r in runs) / TPS / 60.0
            any_runs += sum(1 for r in runs if r["en_apply"][k] > 0)
            total += len(runs)
            cells.append("%.1f, %.1f %%" % (app / max(mins, 1e-9), 100.0 * on / max(et, 1)))
        out.append("| %s%s | %s | %s |" % (sid, " (v0.16)" if sid in NEW9 else "", " | ".join(cells), pct(any_runs, total)))
    return "\n".join(out)


def table_status_player(runs_by_char, lo=1, hi=8):
    ids = next(iter(runs_by_char.values()))[0]["statuses"]
    rows = []
    for k, sid in enumerate(ids):
        cells = []
        seen = False
        for c, runs in runs_by_char.items():
            on = app = ct = on_nc = ct_nc = 0
            for r in runs:
                for p in r["per"][lo - 1:hi]:
                    on += p["p_on"][k]
                    app += p["p_apply"][k]
                    ct += p["combat_ticks"]
                    on_nc += p["p_on_nc"][k]
                    ct_nc += p["p_ct_nc"][k]
            seen |= on > 0
            nc = "-" if ct_nc == 0 else "%.1f %%" % (100.0 * on_nc / ct_nc)
            cells.append("%.1f %% (%s w/o counters), %.2f / min" % (100.0 * on / max(ct, 1), nc, app / max(ct / TPS / 60.0, 1e-9)))
        if seen:
            rows.append("| %s | %s |" % (sid, " | ".join(cells)))
    head = ["| Status on you (floors %d-%d) | %s |" % (lo, hi, " | ".join("%s: on %% of combat time, landings / min" % NAMES[c] for c in runs_by_char)),
            "|---|" + "---|" * len(runs_by_char)]
    return "\n".join(head + rows)


def table_toxic(toxic):
    out = ["| Run | runs | damage dealt | of which Toxic ticks | share | alive after 4 / 8 |", "|---|---|---|---|---|---|"]
    for name, runs in toxic.items():
        a = sum(r["dmg_all"] for r in runs)
        t = sum(r["dmg_toxic"] for r in runs)
        out.append("| %s | %d | %.0f | %.0f | %.1f %% | %s / %s |" % (name, len(runs), a, t, 100.0 * t / max(a, 1e-9),
                                                                    pct(alive_after(runs, 4), len(runs)), pct(alive_after(runs, 8), len(runs))))
    return "\n".join(out)


def weapons(rows):
    by = defaultdict(lambda: defaultdict(Counter))
    meta = {}
    for r in rows:
        acc = by[r["character"]][r["weapon"]]
        for k in ("rooms", "clear_ticks", "frees", "ticks"):
            acc[k] += r[k]
        acc["seeds"] += r["seeds"]
        meta[r["weapon"]] = (r["melee"], r["new"])
    res = {}
    for c, ws in by.items():
        t = {w: a["clear_ticks"] / TPS / max(a["rooms"], 1) for w, a in ws.items()}
        med = statistics.median(t.values())
        res[c] = {"median": med, "seeds": max(a["seeds"] for a in ws.values()),
                  "w": {w: (t[w], t[w] / med, ws[w]["frees"] / max(ws[w]["ticks"] / 3600.0, 1e-9)) for w in ws}}
    return res, meta


def table_weapons(res, meta, names):
    chars = sorted(res)
    out = ["| Weapon | kind | v0.16 | " + " | ".join("%s s (x median)" % NAMES[c] for c in chars) + " | mean x | flag |",
           "|---|---|---|" + "---|" * len(chars) + "---|---|"]
    ws = sorted(meta, key=lambda w: statistics.mean(res[c]["w"][w][1] for c in chars if w in res[c]["w"]))
    for w in ws:
        xs = [res[c]["w"][w][1] for c in chars if w in res[c]["w"]]
        mx = statistics.mean(xs)
        flag = "SLOW >1.4" if mx > 1.4 else ("FAST <0.7" if mx < 0.7 else "")
        per = [x for x in xs if x > 1.4 or x < 0.7]
        if not flag and per:
            flag = "outside for %d character(s)" % len(per)
        out.append("| %s | %s | %s | %s | %.2f | %s |" % (names.get(w, w), "melee" if meta[w][0] else "shot", "yes" if meta[w][1] else "",
                                                         " | ".join("%.1f (%.2f)" % res[c]["w"][w][:2] if w in res[c]["w"] else "-" for c in chars), mx, flag))
    out.append("| **median** | | | %s | | |" % " | ".join("%.1f" % res[c]["median"] for c in chars))
    return "\n".join(out)


def item_names(root):
    names = {}
    try:
        text = json.load(open(os.path.join(root, "themes/b_helpdesk/text.json")))
    except Exception:
        return names

    def walk(d):
        for k, v in d.items():
            if isinstance(v, dict):
                if "en" in v and isinstance(v["en"], str) and k.startswith("ITEM_") and k.endswith("_NAME"):
                    names[k] = v["en"]
                else:
                    walk(v)
    walk(text)
    out = {}
    for f in glob.glob(os.path.join(root, "themes/b_helpdesk/items/*.json")):
        d = json.load(open(f))
        key = d.get("name", "")
        if key in names:
            out[d["id"]] = names[key]
    return out


def main():
    raw = sys.argv[1]
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    surv = defaultdict(list)
    for r in load(os.path.join(raw, "surv_c*.jsonl")):
        surv[r["character"]].append(r)
    surv = dict(sorted(surv.items()))
    if surv:
        first24 = {c: [r for r in runs if r["seed"] < 24] for c, runs in surv.items()}
        print("## Floors 1-4, 24 seeds per character (kit)\n\n" + table_floors(first24) + "\n")
        n_seeds = max(len(v) for v in surv.values())
        n_runs = sum(len(v) for v in surv.values())
        close = defaultdict(list)
        for r in load(os.path.join(raw, "survclose_c*.jsonl")):
            close[r["character"]].append(r)
        print("## Survival curve, %d seeds per character (kit), alive after floor N\n\n" % n_seeds + table_summary14(surv, close) + "\n")
        print("## Per floor, all characters (%d runs)\n\n" % n_runs + table_floors_all(surv) + "\n")
        print("## Deaths by cause (%d runs)\n\n" % n_runs + table_causes(surv) + "\n")
        print("## Statuses on colleagues, floors 1-14 of the kit runs\n\n" + table_status_enemy(surv) + "\n")
        print("## Statuses on you\n\n" + table_status_player(surv, 1, 4) + "\n\n" + table_status_player(surv, 1, 8) + "\n")
    builds = defaultdict(list)
    for b in ("melee", "ranged", "closein", "kitmelee", "kitshot"):
        for r in load(os.path.join(raw, b + "_c*.jsonl")):
            builds[(r["character"], r["build"])].append(r)
    # The kit row on the same seeds as the build runs (seed 0 up).
    n_b = max((len(v) for v in builds.values()), default=24)
    for c, runs in surv.items():
        builds[(c, "kit")] = [r for r in runs if r["seed"] < n_b]
    if builds:
        print("## Builds, floors 1-4\n\n" + table_builds(builds) + "\n")
    toxic = {}
    for f in sorted(glob.glob(os.path.join(raw, "toxic_*.jsonl"))):
        toxic[os.path.basename(f)[:-6]] = load(f)
    if toxic:
        print("## Toxic share of damage\n\n" + table_toxic(toxic) + "\n")
    wrows = load(os.path.join(raw, "weap_c*.jsonl"))
    if wrows:
        res, meta = weapons(wrows)
        print("## Weapons, one each, god mode, floors 1-%d, %d seeds per character\n\n" % (wrows[0]["floors"], max(v["seeds"] for v in res.values()))
              + table_weapons(res, meta, item_names(root)) + "\n")


if __name__ == "__main__":
    main()
