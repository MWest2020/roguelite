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
.I..jj..I.
..I.jj.I..
...IjjI...
jjjjwwjjjj
jjjjwwjjjj
...IjjI...
..I.jj.I..
.I..jj..I.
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
.qq....qq.
qqqq..qqqq
qqwqqqqqqQ
qqwqqqqqqQ
qqqqqqqqQQ
.qqqqqqQQ.
..qqqqQQ..
...qqQQ...
....QQ....""",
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
gggggggg..
guuuuuug..
guuwuuug..
guuuuuug..
cc.ggggggg
..guuuuuug
..guucuuug
..guuuuuug
..gggggggg""",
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
.hh....hh.
.hh....hh.
pppp..pppp
pppp..pppp
pppp..pppp
bbbbbbbbbb
bbbbbbbbbb
.bb....bb.
.bb....bb.""",
    # CC'd: one envelope and its copy behind it, each with its flap.
    "cc": """
..CCCCCCCC
..CcCCCCcC
..CCccccCC
ccccccccCC
cCccccCcCC
ccCccCccCC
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
gDDDDDDrrg
gggggggggg
..pppppp..
.ppPPPPp..
..pppppp..
...pPPPPpp
..pppppp..
.pppppp...""",
}
