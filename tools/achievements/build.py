#!/usr/bin/env python3
"""Builds themes/b_helpdesk/achievements_systematic.json: the systematic, dry achievements of
Mark's humour sheet (section D, 12 Dec 2026): per enemy type, per boss, per item, floors and
quarters, room events, NPCs, combos, totals, causes of going down and the real clock. They need no
joke ("herkenbaar en klopt"): their names and descriptions are templates in text.json
(ACH_T_* names, ACH_D_* descriptions) filled with the enemy, item, floor or number.

Run after adding an enemy, item, floor or room event:
    python3 tools/achievements/build.py
The hand-written achievements (Mark's own, the unlocks, the headline jokes) stay in
achievements.json. game/progress.gd reads both; game/achievement_feed.gd feeds the counters."""
import glob, json, os

ROOT = os.path.join(os.path.dirname(__file__), "..", "..")
THEME = os.path.join(ROOT, "themes", "b_helpdesk")


def load(p):
    with open(os.path.join(THEME, p), encoding="utf-8") as f:
        return json.load(f)


enemies = load("enemies.json")["enemies"]
floors = load("floors.json")
items = sorted((json.load(open(f, encoding="utf-8")) for f in glob.glob(os.path.join(THEME, "items", "*.json"))), key=lambda d: d["id"])
events = sorted({e["id"] for b in floors["floors"] for e in b.get("events", {}).get("list", [])})
bands = floors["floors"]

out = []


def ach(id_, cat, name, desc, counter, goal, args_name=(), args_desc=(), **extra):
    a = {"id": id_, "category": cat, "name": name, "desc": desc, "counter": counter, "goal": goal}
    if args_name:
        a["name_args"] = list(args_name)
    if args_desc:
        a["desc_args"] = list(args_desc)
    a.update(extra)
    out.append(a)


# Per enemy type: free 1 / 50 / 500, and gone down to it (the printers share a family).
families_done = set()
for e in enemies:
    eid, key = e["id"], e["name"]
    who = e.get("family", eid)
    if e.get("boss"):
        ach(f"boss_{eid}_free", "boss", "ACH_T_BOSS_FREE", "ACH_D_BOSS_FREE", f"freed_{eid}", 1, [key], [key])
        ach(f"boss_{eid}_free10", "boss", "ACH_T_BOSS_FREE10", "ACH_D_FREE_N", f"freed_{eid}", 10, [key], [key, 10])
        ach(f"boss_{eid}_nohit", "boss", "ACH_T_BOSS_NOHIT", "ACH_D_BOSS_NOHIT", f"boss_nohit_{eid}", 1, [key], [key])
        ach(f"boss_{eid}_fast", "boss", "ACH_T_BOSS_FAST", "ACH_D_BOSS_FAST", f"boss_fast_{eid}", 1, [key], [key])
        cat = "boss"
    else:
        for goal, tier in [(1, "1"), (50, "50"), (500, "500")]:
            ach(f"enemy_{eid}_{goal}", "enemy", f"ACH_T_ENEMY_{tier}", "ACH_D_FREE_N", f"freed_{eid}", goal, [key], [key, goal])
        cat = "enemy"
    if who not in families_done:
        families_done.add(who)
        ach(f"down_by_{who}_sys", "death", "ACH_T_DOWN_BY", "ACH_D_DOWN_BY", f"down_by_{who}", 1, [key], [key])

# Items: picked up, and quarter 1 finished holding it.
for it in items:
    iid, key = it["id"], it["name"]
    ach(f"item_{iid}_pick", "item", "ACH_T_ITEM_PICK", "ACH_D_ITEM_PICK", f"pick_{iid}", 1, [key], [key])
    ach(f"item_{iid}_win", "item", "ACH_T_ITEM_WIN", "ACH_D_ITEM_WIN", f"win_with_{iid}", 1, [key], [key])

# Floors: reach floor n, finish floor n without a hit, go down on floor n.
for n, b in enumerate(bands, start=1):
    dept = b["name"]
    ach(f"floor_{n}_reach", "floor", "ACH_T_FLOOR_REACH", "ACH_D_FLOOR_REACH", "floor_best", n, [dept], [n, dept])
    ach(f"floor_{n}_clean", "floor", "ACH_T_FLOOR_CLEAN", "ACH_D_FLOOR_CLEAN", f"floor_clean_{n}", 1, [dept], [dept])
    ach(f"down_on_floor_{n}", "death", "ACH_T_DOWN_ON", "ACH_D_DOWN_ON", f"down_on_floor_{n}", 1, [dept], [dept])

# Room events.
for ev in events:
    k = f"EVENT_{ev}_NAME"
    ach(f"event_{ev.lower()}", "event", "ACH_T_EVENT", "ACH_D_EVENT", f"event_{ev}", 1, [k], [k])

# Totals and records: [counter, category, label key (name), description key, goals, best?].
TIERS = [
    ("freed_total", "grind", [10, 50, 100, 250, 500, 1000, 2500, 5000, 10000]),
    ("bosses_freed", "grind", [5, 10, 25, 50, 100, 250]),
    ("elites_freed", "grind", [1, 10, 25, 100]),
    ("chests_opened", "grind", [1, 25, 50, 100, 250, 500]),
    ("screens_broken", "grind", [1, 25, 100, 250, 500, 1000]),
    ("terminals_read", "grind", [10, 25, 50, 100]),
    ("coins", "grind", [100, 500, 1000, 2500, 5000, 10000, 25000]),
    ("shots", "grind", [1000, 10000, 50000, 100000, 500000, 1000000]),
    ("items_picked", "grind", [10, 50, 100, 250, 500]),
    ("runs_started", "grind", [1, 5, 10, 25, 50, 100, 250, 500]),
    ("rooms_cleared", "grind", [10, 100, 500, 1000, 2500, 5000]),
    ("rooms_clean", "grind", [10, 50, 100, 250, 500]),
    ("level_best", "grind", [5, 10, 15, 20, 25, 30]),
    ("invoice_best", "grind", [50, 100, 250, 500, 1000]),
    ("items_one_run", "grind", [10, 15, 20, 25, 30]),
    ("weapons_one_run", "grind", [5, 8, 12]),
    ("quarters_done", "floor", [5, 10, 25]),
    ("runs_won", "floor", [1, 5, 10, 25]),
    ("overtime_best", "floor", [1, 2, 3, 5]),
    ("floors_clean", "floor", [1, 5, 25, 50, 100]),
    ("fast_floors", "floor", [5, 25, 100]),
    ("events_seen", "event", [10, 50, 100, 250]),
    ("alarms", "event", [1, 10, 50]),
    ("rams", "combo", [10, 100, 500, 1000, 5000]),
    ("wall_crashes", "combo", [1, 25, 100]),
    ("multikill", "combo", [3, 5, 8, 12, 16, 20]),
    ("infights_room", "combo", [2, 4, 6]),
    ("infights_total", "combo", [10, 100, 500, 1000]),
    ("reactions_total", "combo", [10, 100, 500, 1000, 5000]),
    ("computer_chain", "combo", [3, 5, 8, 12]),
    ("actives_used", "combo", [1, 10, 50, 100, 500]),
    ("talk_concierge", "npc", [1, 10, 50]),
    ("talk_holdout", "npc", [1, 10, 50]),
    ("quests_done", "npc", [1, 5, 10, 25, 50]),
    ("trades_done", "npc", [5, 25]),
    ("canteen_bought", "npc", [1, 5, 25, 100]),
    ("canteen_broke", "npc", [1, 10]),
    ("vending_used", "npc", [1, 10, 50, 100]),
    ("vending_empty", "npc", [1, 10]),
    ("review_good", "npc", [1, 5, 25]),
    ("review_bad", "npc", [1, 5, 25]),
    ("deaths", "death", [1, 10, 25, 50, 100, 250, 500]),
    ("down_boss_room", "death", [1, 10, 50]),
    ("down_fast", "death", [5, 25]),
    ("down_rich", "death", [5]),
    ("down_full_uptime_room", "death", [1, 10]),
    ("days_played", "meta", [2, 7, 30, 100, 365]),
    ("play_streak", "meta", [3, 7, 14, 30]),
]
for counter, cat, goals in TIERS:
    up = counter.upper()
    for g in goals:
        ach(f"{counter}_{g}", cat, f"ACH_T_{up}", f"ACH_D_{up}", counter, g, [g], [g])

# Status reactions and active-item effects, one each.
for r in ["wet_shock", "burn_wet", "freeze_shock", "corrupt_fear"]:
    up = r.upper()
    ach(f"reaction_{r}_1", "combo", f"ACH_T_REACTION_{up}", "ACH_D_REACTION", f"reaction_{r}", 1, [], [f"ACH_R_{up}", 1])
    ach(f"reaction_{r}_100", "combo", f"ACH_T_REACTION_{up}", "ACH_D_REACTION", f"reaction_{r}", 100, [], [f"ACH_R_{up}", 100])
for eff in ["freeze_enemies", "shockwave", "nuke", "heal", "charm", "shield", "rush", "charge", "turret"]:
    up = eff.upper()
    ach(f"active_{eff}_25", "combo", "ACH_T_ACTIVE", "ACH_D_ACTIVE", f"active_{eff}", 25, [f"ACH_E_{up}"], [f"ACH_E_{up}", 25])

# The real clock (counted when a run starts).
for c in ["clock_friday_late", "clock_monday_early", "clock_night", "clock_weekend", "clock_lunch", "clock_1700",
          "clock_xmas", "clock_newyear", "clock_april1", "clock_july1"]:
    up = c.upper()
    ach(c, "meta", f"ACH_T_{up}", f"ACH_D_{up}", c, 1)
    if c in ("clock_friday_late", "clock_monday_early", "clock_night", "clock_weekend", "clock_lunch"):
        ach(f"{c}_10", "meta", f"ACH_T_{up}_10", f"ACH_D_{up}_10", c, 10)

# Cosmetics (sheet D: "~150 geven iets cosmetisch"): the theme's wearables on milestones; the
# player picks one on the achievements page (C).
COSMETIC = {"floor_best": (8, "shades"), "bosses_freed": (25, "tie"), "quarters_done": (1, "cape"),
            "freed_total": (1000, "medal"), "runs_started": (10, "badge"), "screens_broken": (100, "cable"),
            "vending_used": (50, "stain"), "runs_won": (1, "partyhat")}
for a in out:
    c = COSMETIC.get(a["counter"])
    if c and a["goal"] == c[0] and "reward" not in a:
        a["reward"] = "cosmetic"
        a["wear"] = c[1]

doc = ("Generated by tools/achievements/build.py, do not edit by hand: the systematic, dry achievements "
       "(Mark's humour sheet D, 12 Dec 2026). name/desc are template keys in text.json filled with name_args/"
       "desc_args (string keys are translated, numbers stay). The hand-written ones are in achievements.json.")
with open(os.path.join(THEME, "achievements_systematic.json"), "w", encoding="utf-8") as f:
    json.dump({"_doc": doc, "achievements": out}, f, ensure_ascii=False, indent=1)
    f.write("\n")
cats = {}
for a in out:
    cats[a["category"]] = cats.get(a["category"], 0) + 1
print(len(out), cats)
