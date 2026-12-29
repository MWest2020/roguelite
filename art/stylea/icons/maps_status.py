"""Style A status icon maps, 12x12 with the drawing at most 10x10 (art/stylea/icons/build.py).

Each status keeps the idea of the game's own 8x8 icon and its colour (theme.json `statusColors`);
every map is drawn new for this grid. Extra ramps here: i ice, l fluorescent, x toxic olive,
c glitch cyan, s weekend warm, m coffee, u the void, j flat ice, q flat teal.
"""

STATUS = {
    # Lag: a snail.
    "slow": """
p.p.......
p.p.gggg..
ppp.gGGGg.
.ppgGggGgg
.ppgGgGGgg
.ppgGggggg
pppgGGGGgg
pppppppppp
.ppppppppp""",
    # Frozen Screen: a snowflake.
    "freeze": """
....jj....
.j..jj..j.
..j.jj.j..
...jjjj...
jjjjwwjjjj
jjjjwwjjjj
...jjjj...
..j.jj.j..
.j..jj..j.
....jj....""",
    # Overheated: a flame.
    "burn": """
....r.....
...rr.....
...rrr..r.
..rrrr.rr.
.rryrrrrr.
.rryyrrrrr
rryyyyrrrr
rryyyyyrrr
.rryyyyrr.
..rrrrrr..""",
    # Coffee Spilled: one drop of coffee, pointed at the top.
    "wet": """
....m.....
....mm....
...mmm....
...mmmm...
..mmmmmm..
.mmwmmmmm.
.mmwmmmmm.
.mmmmmmmm.
..mmmmmm..
...mmmm...""",
    # Power Surge: a bolt.
    "shock": """
.....llll.
....llll..
...llll...
..llll....
.lllllll..
...lllll..
....lll...
...lll....
..lll.....
.ll.......""",
    # Social Engineered: a hook through a heart.
    "charm": """
.....gg...
....g.....
.qqqg.qqq.
qqqqgqqqqq
qqqqgqqqqq
qqqqggqqqq
.qqqqqqqq.
..qqqqqq..
...qqqq...
....qq....""",
    # Kernel Panic: a blue screen with a face that has seen it.
    "fear": """
pppppppppp
pAAAAAAAAp
pApAAAApAp
pApAAAApAp
pAAAAAAAAp
pAAppppAAp
pApAAAApAp
pppppppppp
...pppp...
.pppppppp.""",
    # Corrupted: a blob of the void with one eye, one of its rows shifted aside.
    "corrupt": """
..uuuuuu..
.uuuuuuuu.
.uuuppuuu.
.uuupkuuu.
.uuuuuuuu.
..ccuuuuuu
.uuuuuuuu.
.uuuuuuuu.
..uuuuuu..""",
    # Monday Morning: a rain cloud.
    "monday": """
...gggg...
..gggggg..
.ggggggggg
gggggggggg
gggggggggg
.GGGGGGGG.
..........
.aa.aa.aa.
.aa.aa.aa.""",
    # Weekend: a drink with a straw.
    "weekend": """
........r
pppppppprp
.psssssrp
..pssssp
...pssp
....pp
....pp
....pp
..pppppp
..pppppp""",
    # Toxic Environment: a flask of something olive.
    "toxic": """
..gggggg..
...gggg...
...gxxg...
...gxxg...
..gxxxxg..
..gxxxxg..
.gxxxxxxg.
.gxxxxxxg.
gxxxxxxxxg
gggggggggg""",
    # Deadline Panic: an hourglass, most of the sand down.
    "deadline": """
bbbbbbbbbb
.pppppppp.
..ppeepp..
...peep...
....pp....
....pe....
...ppep...
..peeeep..
.peeeeeep.
bbbbbbbbbb""",
    # Stuck in a Meeting: two people face to face over a table, a speech mark between them.
    "meeting": """
.pp.aa.pp.
pppp..pppp
pppp..pppp
.pp....pp.
dddd..dddd
ddddbbdddd
bbbbbbbbbb
bbbbbbbbbb
.bb....bb.
.bb....bb.""",
    # CC'd: one envelope and its copy behind it, each with its flap.
    "cc": """
..cccccccc
..cCccccCc
..ccCCCCcc
ccccccccCc
cCccccCccc
ccCccCcccc
cccCCccc..
cccccccc..
cccccccc..""",
    # Out of Office: a moon.
    "ooo": """
...llll...
..llll....
.llll.....
.llll.....
llll......
llll......
lllll....l
.lllll..ll
.lllllllll
...llllll.""",
    # Cake in the Canteen: a cake with a candle.
    "cake": """
....ss....
....ss....
....aa....
.pppaappp.
pppppppppp
pprpprpprp
bbbbbbbbbb
pppppppppp
bbbbbbbbbb
bbbbbbbbbb""",
    # Paper Jam: a crumpled sheet stuck in the printer's slot.
    "jam": """
gggggggggg
gggggggggg
gDDDDDDDDg
ggppppppgg
..pPppPp..
.ppppPppp.
..pPpppp..
.pppPpPpp.
..pppppp..""",
}
