"""Style A status icon maps, 12x12 with the drawing at most 10x10 (art/stylea/icons/build.py).

Each status keeps the idea of the game's own 8x8 icon and its colour (theme.json `statusColors`);
every map is drawn new for this grid. Extra ramps here: i ice, l fluorescent, x toxic olive,
c glitch cyan, s weekend warm, m coffee, u the void, j flat ice, q flat teal.
"""

STATUS = {
    # Lag: a loading bar, stuck two thirds of the way.
    "slow": """
gggggggggg
gppppppDDg
gppppppDDg
gppppppDDg
gppppppDDg
gggggggggg""",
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
    # Overheated: a thermometer, the red all the way up.
    "burn": """
...eeee...
...errp...
...errp...
...errp...
...errp...
...errp...
..eerrpp..
.eerrrrpp.
.eerrrrpp.
..eeeeee..""",
    # Coffee Spilled: a drop of coffee.
    "wet": """
....mm....
....mm....
...mmmm...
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
    # Social Engineered: a hook (somebody bit).
    "charm": """
...qqqq
...qkkq
...qqqq
....qq
....qq
q...qq
qq..qq
qq..qq
.qqqqq
..qqq""",
    # Kernel Panic: a screen with a face that has seen it.
    "fear": """
pppppppppp
pppppppppp
ppkkppkkpp
ppkkppkkpp
pppppppppp
pppkkkkppp
ppkppppkpp
pppppppppp
...pppp...
.pppppppp.""",
    # Corrupted: a block of the void with bits knocked out and two wrong pixels.
    "corrupt": """
uuuuu..uuu
uuuuuuuuuu
uuccuuuuu.
uuccuuuuuu
.uuuuuuuuu
.uuuuuccuu
uuuuuuccuu
uuuuuuuuu.
uuuuuuuuuu
uuu..uuuuu""",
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
.gxxwxxxg.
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
    # Stuck in a Meeting: a calendar page with one block taken.
    "meeting": """
.dd....dd.
aaaaaaaaaa
aaaaaaaaaa
pppppppppp
pppppppppp
pprrrrpppp
pprrrrpppp
pprrrrpppp
pppppppppp
pppppppppp""",
    # CC'd: a target mark.
    "cc": """
.cccccccc.
cccccccccc
cckkkkkkcc
cckcccckcc
cckcwwckcc
cckcwwckcc
cckcccckcc
cckkkkkkcc
cccccccccc
.cccccccc.""",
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
    # Paper Jam: a sheet folded like a concertina.
    "jam": """
pppppppp
pppppppp
pPPPPPPp
.pppppp
pppppppp
.PPPPPP
pppppppp
.pppppp
pPPPPPPp
pppppppp""",
}
