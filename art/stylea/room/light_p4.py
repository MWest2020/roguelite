"""Phase 4 (floors 8-10): the light tables of the Cloud, the upper floor and the roof, registered into
light.py (`register`), so light.py's own tables only grow by a hook. The same rules as floors 5-7
(docs/reference/style-a.md section 4): a pool steps out from its source in the light's own hue, its
outer band a tint of the floor's own value; the dark band's two darkest steps one tone, a step above
the joints' dark; on a wall a halo two flat steps lighter in the material's family. A department's
floor tones are never the tones another light tints a floor to.
"""
import copy

F, M, S = "#3D4768", "#624C8C", "#9558C0"


def register(L) -> None:
    mk = L.LOOK_RAMPS["marketing"]
    # The Cloud: black-glass floor #15242D, bevel #213845, joints #0E1B23 (puddles and vents #0B0E14,
    # the fibre #0C5F6B / #12A5B0, a puddle's glint #315E70); slate cladding #6A7182 (marketing's
    # wall: its ramps), #56607A, #3A3F4E, #99AFBA; the stage's band #2B3140, #1E2230.
    cloud = {
        "dark": {
            "#15242D": ["#15242D", "#0E1B23", "#0E1B23", "#0E1B23"],
            "#213845": ["#1B2E38", "#15242D", "#15242D", "#0E1B23"],
            "#0E1B23": ["#0E1B23", "#0B0E14", "#0B0E14", "#0B0E14"],
            "#0B0E14": ["#0B0E14"] * 4,
            "#0C5F6B": ["#0C5F6B", "#0C5F6B", "#15242D", "#15242D"],
            "#12A5B0": ["#12A5B0", "#12A5B0", "#0C5F6B", "#0C5F6B"],
            "#315E70": ["#315E70", "#213845", "#15242D", "#15242D"],
            "#1B2E38": ["#1B2E38", "#15242D", "#0E1B23", "#0E1B23"],
            "#284350": ["#284350", "#1B2E38", "#15242D", "#15242D"],
            "#2B3140": ["#2B3140", "#1E2230", "#1E2230", "#14121C"],
            "#1E2230": ["#1E2230", "#14121C", "#14121C", "#0B0E14"],
            "#3A3F4E": ["#3A3F4E", "#2B3140", "#2B3140", "#1E2230"],
        },
        "violet": {
            "#15242D": ["#24163F", "#24163F", "#3F2578", "#3F2578", M, S],
            "#213845": [F, F, "#483B58", "#483B58", S, "#D9B0FF"],
            "#0E1B23": ["#0E1B23", "#14121C", "#24163F", "#24163F", "#24163F", "#3F2578"],
            "#0B0E14": ["#0B0E14", "#0B0E14", "#14121C", "#24163F", "#24163F", "#3F2578"],
            "#0C5F6B": ["#0C5F6B"] * 6,
            "#12A5B0": ["#12A5B0"] * 6,
            "#315E70": ["#315E70", "#315E70", F, M, M, S],
        },
        "amber": {
            "#15242D": ["#302A2F", "#302A2F", "#4B3F3A", "#4B3F3A", "#6C5949", "#937A5D"],
            "#213845": ["#4B3F3A", "#4B3F3A", "#6C5949", "#6C5949", "#937A5D", "#937A5D"],
            "#0E1B23": ["#1E2230", "#1E2230", "#302A2F", "#302A2F", "#4B3F3A", "#4B3F3A"],
            "#0B0E14": ["#14121C", "#14121C", "#1E2230", "#1E2230", "#302A2F", "#302A2F"],
            "#0C5F6B": ["#0C5F6B"] * 6,
            "#12A5B0": ["#12A5B0"] * 6,
            "#315E70": ["#315E70", "#4B3F3A", "#6C5949", "#6C5949", "#937A5D", "#937A5D"],
        },
        "cyan": {
            "#15242D": ["#1B2E38", "#213845", "#284350", "#2D4A54", "#315E70", "#3B6379"],
            "#1B2E38": ["#213845", "#284350", "#2D4A54", "#315E70", "#3B6379", "#5F828D"],
            "#213845": ["#284350", "#2D4A54", "#315E70", "#3B6379", "#5F828D", "#85A2AB"],
            "#0E1B23": ["#15242D", "#15242D", "#1B2E38", "#1B2E38", "#213845", "#284350"],
            "#0B0E14": ["#0E1B23", "#0E1B23", "#15242D", "#15242D", "#1B2E38", "#213845"],
            "#0C5F6B": ["#0C5F6B", "#0C5F6B", "#0C5F6B", "#12A5B0", "#12A5B0", "#12A5B0"],
            "#12A5B0": ["#12A5B0"] * 6,
            "#315E70": ["#315E70", "#3B6379", "#3B6379", "#5F828D", "#5F828D", "#85A2AB"],
        },
    }
    for hue in ("dark", "violet", "amber", "cyan"):
        for c in ("#6A7182", "#56607A", "#99AFBA"):
            if c in mk.get(hue, {}):
                cloud[hue].setdefault(c, mk[hue][c])
    board = L.LOOK_RAMPS["board"]
    for hue in ("violet", "amber", "cyan"):
        for c in ("#2B3140", "#1E2230"):
            cloud[hue].setdefault(c, board[hue][c])

    # The upper floor: grey stone #415161, bevel and veins #53595E, joints #2B3140; plaster #85A2AB,
    # mid and worn #5F828D, shade #53595E, its light line #C4C8CC; the brass skirting #C89440,
    # #8A6A10, #413917; the rug's charcoal #1E2230 with brass.
    upper = {
        "dark": {
            # (the band along the walls one step under the stone: its two darker steps on the slabs
            # read as loose dark blocks)
            "#415161": ["#415161", "#3A3F4E", "#3A3F4E", "#3A3F4E"],
            "#53595E": ["#53595E", "#415161", "#415161", "#3A3F4E"],
            "#2B3140": ["#2B3140", "#1E2230", "#1E2230", "#1E2230"],
            "#85A2AB": ["#5F828D", "#5B6D74", "#53595E", "#415161"],
            "#5F828D": ["#5B6D74", "#53595E", "#415161", "#2B3140"],
            "#C4C8CC": ["#99AFBA", "#85A2AB", "#5F828D", "#53595E"],
            "#1E2230": ["#1E2230", "#14121C", "#14121C", "#0B0E14"],
        },
        "violet": {
            "#415161": [F, F, F, M, M, S],
            "#53595E": ["#53595E", "#624C8C", "#624C8C", "#624C8C", S, "#D9B0FF"],
            "#2B3140": ["#2B3140", "#2B3140", F, "#3F2578", "#3F2578", M],
        },
        "amber": {
            "#415161": ["#53595E", "#6C5949", "#6C5949", "#937A5D", "#937A5D", "#C8B48E"],
            "#53595E": ["#6C5949", "#6C5949", "#937A5D", "#937A5D", "#C8B48E", "#C8B48E"],
            "#2B3140": ["#2B3140", "#302A2F", "#4B3F3A", "#4B3F3A", "#6C5949", "#6C5949"],
            "#85A2AB": ["#85A2AB", "#C8B48E", "#C8B48E", "#E0CBA3", "#E0CBA3", "#F4F1E8"],
            "#5F828D": ["#5F828D", "#937A5D", "#937A5D", "#C8B48E", "#C8B48E", "#E0CBA3"],
        },
        "cyan": {
            "#415161": ["#3B6379", "#3B6379", "#5F828D", "#5F828D", "#85A2AB", "#99AFBA"],
            "#53595E": ["#5F828D", "#5F828D", "#85A2AB", "#85A2AB", "#99AFBA", "#C4C8CC"],
            "#2B3140": ["#2B3140", "#213845", "#315E70", "#3B6379", "#5F828D", "#85A2AB"],
            "#85A2AB": ["#85A2AB", "#99AFBA", "#99AFBA", "#C4C8CC", "#C4C8CC", "#DCE6EC"],
            "#5F828D": ["#5F828D", "#85A2AB", "#85A2AB", "#99AFBA", "#99AFBA", "#C4C8CC"],
        },
    }
    for hue in ("violet", "amber", "cyan"):
        upper[hue].setdefault("#1E2230", board[hue]["#1E2230"])

    # The roof: wet concrete pavers #2B3140, bevel #3A3F4E, joints #1E2230, gravel #415161 and
    # #14121C (puddles #14121C, their glint #5F828D); the parapet #53595E, mid and worn #415161,
    # shade #2B3140, the coping #828C91 and #677072; the sky #14121C, #1E2230 and its clouds.
    roof = {
        "dark": {
            "#2B3140": ["#2B3140", "#1E2230", "#1E2230", "#1E2230"],
            "#3A3F4E": ["#3A3F4E", "#2B3140", "#1E2230", "#1E2230"],
            "#1E2230": ["#1E2230", "#14121C", "#14121C", "#14121C"],
            "#14121C": ["#14121C", "#0B0E14", "#0B0E14", "#0B0E14"],
            "#415161": ["#415161", "#2B3140", "#2B3140", "#1E2230"],
            "#53595E": ["#53595E", "#415161", "#415161", "#2B3140"],
            "#828C91": ["#677072", "#53595E", "#415161", "#2B3140"],
            "#677072": ["#53595E", "#53595E", "#415161", "#2B3140"],
            "#18305C": ["#18305C", "#1E2230", "#1E2230", "#14121C"],
        },
        "violet": {
            "#2B3140": ["#483B58", "#483B58", "#483B58", M, M, S],
            "#3A3F4E": ["#483B58", "#483B58", "#483B58", M, M, S],
            "#1E2230": ["#1E2230", "#1E2230", "#24163F", "#24163F", "#3F2578", "#3F2578"],
            "#14121C": ["#14121C", "#14121C", "#24163F", "#24163F", "#24163F", "#3F2578"],
            "#415161": ["#483B58", "#483B58", "#75617F", "#75617F", S, S],
            "#18305C": ["#24163F", "#24163F", "#3F2578", "#3F2578", M, M],
        },
        "amber": {
            "#2B3140": ["#4B3F3A", "#4B3F3A", "#6C5949", "#6C5949", "#937A5D", "#937A5D"],
            "#3A3F4E": ["#4B3F3A", "#6C5949", "#6C5949", "#937A5D", "#937A5D", "#C8B48E"],
            "#1E2230": ["#1E2230", "#302A2F", "#302A2F", "#4B3F3A", "#4B3F3A", "#6C5949"],
            "#14121C": ["#14121C", "#1E2230", "#302A2F", "#302A2F", "#4B3F3A", "#4B3F3A"],
            "#415161": ["#415161", "#6C5949", "#6C5949", "#937A5D", "#937A5D", "#C8B48E"],
            "#53595E": ["#53595E", "#6C5949", "#6C5949", "#937A5D", "#937A5D", "#C8B48E"],
            "#5F828D": ["#5F828D", "#937A5D", "#937A5D", "#C8B48E", "#C8B48E", "#E0CBA3"],
            "#18305C": ["#302A2F", "#302A2F", "#4B3F3A", "#4B3F3A", "#6C5949", "#937A5D"],
        },
        "cyan": {
            "#18305C": ["#18305C", "#2458A6", "#2458A6", "#3B6379", "#3B6379", "#5F828D"],
            "#2B3140": ["#213845", "#284350", "#315E70", "#3B6379", "#5F828D", "#85A2AB"],
            "#3A3F4E": ["#315E70", "#315E70", "#3B6379", "#3B6379", "#5F828D", "#85A2AB"],
            "#1E2230": ["#1E2230", "#213845", "#213845", "#284350", "#315E70", "#3B6379"],
            "#14121C": ["#14121C", "#15242D", "#1B2E38", "#213845", "#284350", "#2D4A54"],
            "#415161": ["#415161", "#3B6379", "#3B6379", "#5F828D", "#5F828D", "#85A2AB"],
            "#53595E": ["#53595E", "#5F828D", "#5F828D", "#85A2AB", "#85A2AB", "#99AFBA"],
        },
    }
    L.LOOK_RAMPS.update({"cloud": cloud, "upper": upper, "roof": roof})

    # The stratosphere office (floor 11): steel deck plates #3A3F4E, bevel and rivets #56607A, shade
    # #2B3140, joints #1E2230 (Service's carpet tones, so Service's ramps), frost #85A2AB with white
    # tips #C4C8CC, ice #56607A / #85A2AB / #DCE6EC; the cabin's panels are the Helpdesk's wall tones.
    sv = L.LOOK_RAMPS["service"]
    strato = {hue: dict(rows) for hue, rows in sv.items()}
    strato["dark"].update({
        "#C4C8CC": ["#99AFBA", "#85A2AB", "#5F828D", "#53595E"],
        "#DCE6EC": ["#C4C8CC", "#99AFBA", "#85A2AB", "#5F828D"],
    })
    strato["cyan"].update({"#C4C8CC": ["#C4C8CC", "#DCE6EC", "#DCE6EC", "#A8F0FF", "#A8F0FF", "#A8F0FF"]})
    strato["amber"].update({"#C4C8CC": ["#C4C8CC", "#E0CBA3", "#E0CBA3", "#F4F1E8", "#F4F1E8", "#F4F1E8"]})
    strato["violet"].update({"#C4C8CC": ["#C4C8CC", "#C4C8CC", "#D9B0FF", "#D9B0FF", "#D9B0FF", "#D9B0FF"]})

    # The orbit (floor 12): padded deck mats in frame A's teal #284350, bevel #2D4A54, shade #213845,
    # joints #15242D (the Helpdesk's own ramps), velcro #3A3F4E / #2B3140, the cable run #2458A6,
    # #4DA3FF, #828C91; white module panels #828C91, mid #677072, worn #5B6D74, shade #53595E, light
    # line #C4C8CC. Its focal light is amber (the growth chamber's lamp): on the teal a warm light
    # that brightens towards its source (warm grey, then the brass and gold), never the olive of the
    # Helpdesk's screens, so the cone reads as light and not as a brown wedge (floors 8-10's lesson).
    op = L.LOOK_RAMPS["open"]
    orbit = {"dark": {}, "violet": {}, "amber": {}, "cyan": {}}
    for hue in orbit:
        for c in ("#828C91", "#99AFBA"):
            if c in op.get(hue, {}):
                orbit[hue][c] = op[hue][c]
        for c in ("#3A3F4E", "#2B3140"):
            if c in sv.get(hue, {}):
                orbit[hue][c] = sv[hue][c]
    orbit["amber"].update({
        "#284350": ["#3F4D4A", "#4B3F3A", "#6C5949", "#937A5D", "#C89440", "#E9C46A"],
        "#2D4A54": ["#4B3F3A", "#6C5949", "#937A5D", "#937A5D", "#C8B48E", "#E0CBA3"],
        "#213845": ["#302A2F", "#4B3F3A", "#4B3F3A", "#6C5949", "#937A5D", "#C89440"],
        "#15242D": ["#1E2230", "#302A2F", "#302A2F", "#4B3F3A", "#4B3F3A", "#6C5949"],
    })
    L.LOOK_RAMPS.update({"strato": strato, "orbit": orbit})
    # (the numbers: the board's, floors 5-7's stepped pools, hang_pool and two-step wall halos)
    for look in ("cloud", "upper", "roof", "strato", "orbit"):
        L.LOOK_GEO[look] = copy.deepcopy(L.LOOK_GEO["board"])
        L.LOOK_GEO[look].pop("wall_halo_box", None)

    # What glows in the kits (pixels from a picture's top left; a fifth number the cone's length, a
    # sixth its half width at the foot; -1 no pool): found on the kits' contact sheets.
    L.SCREENS.update({
        "room/cloud/workstation.png": [[33, 9, "cyan", 0.9], [81, 9, "cyan", 0.9]],
        "room/cloud/desk.png": [[27, 8, "cyan", 1.0]],
        "room/cloud/desk-b.png": [[27, 8, "amber", 0.9]],
        "room/cloud/planter.png": [[26, 30, "cyan", 0.9]],
        # (the immersion tank of the back-wall row: the room's focal light, a cone as Service's kiosk)
        "room/cloud/set.png": [[20, 20, "cyan", 0.9, 100]],
        "room/cloud/meeting-table.png": [[29, 21, "cyan", 0.6], [61, 21, "cyan", 0.6], [93, 21, "cyan", 0.6]],
        "room/cloud/copier-station.png": [[30, 40, "cyan", 0.5], [78, 40, "cyan", 0.5]],
        "room/cloud/cabinet.png": [[14, 22, "cyan", 0.4]],
        "room/cloud/copier.png": [[27, 26, "cyan", 0.4]],
        "room/upper/workstation.png": [[25, 7, "cyan", 0.9], [81, 7, "cyan", 0.9]],
        "room/upper/desk.png": [[23, 7, "cyan", 1.0]],
        # (the brass desk lamp lights the desk top, not the floor, as the board's)
        "room/upper/desk-b.png": [[16, 8, "amber", 0.9, -1]],
        "room/upper/planter.png": [[24, 30, "cyan", 0.9]],
        # (the aquarium of the back-wall row: the room's focal light, its water's cyan cone)
        "room/upper/set.png": [[24, 14, "cyan", 0.9, 100]],
        "room/upper/cabinet.png": [[14, 22, "amber", 0.4]],
        "room/roof/workstation.png": [[54, 8, "cyan", 0.8], [75, 9, "cyan", 0.8]],
        "room/roof/desk.png": [[37, 11, "cyan", 0.9]],
        "room/roof/desk-b.png": [[25, 8, "amber", 0.9]],
        # (the patio heater of the back-wall row: the room's focal light, an amber cone meeting the
        # floor round its foot, as the board's standing lamp)
        "room/roof/set.png": [[8, 7, "amber", 1.15, 110, 11]],
        # (floors 11-12, measured on the built pieces)
        "room/strato/workstation.png": [[30, 8, "cyan", 0.9], [83, 8, "cyan", 0.9]],
        "room/strato/desk.png": [[26, 7, "cyan", 1.0]],
        # (the fan heater on the desk: its warm light on the deck in front)
        "room/strato/desk-b.png": [[17, 13, "amber", 0.8]],
        "room/strato/planter.png": [[20, 20, "cyan", 0.9]],
        # (the flight radar console of the back-wall row: the room's focal light, its cyan cone)
        "room/strato/set.png": [[19, 16, "cyan", 0.9, 100]],
        "room/strato/copier-station.png": [[78, 31, "cyan", 0.5]],
        "room/orbit/workstation.png": [[20, 8, "cyan", 0.9], [78, 5, "amber", 0.8, -1]],
        "room/orbit/desk.png": [[18, 7, "cyan", 1.0]],
        "room/orbit/desk-b.png": [[20, 8, "amber", 0.9, -1]],
        "room/orbit/planter.png": [[13, 18, "amber", 0.7], [39, 18, "amber", 0.7]],
        # (the plant growth columns of the back-wall row: the room's focal light, a warm cone that
        # brightens to brass and gold at its foot, light_p4's orbit amber ramp)
        "room/orbit/set.png": [[24, 14, "amber", 1.0, 100, 14]],
        "room/orbit/meeting-table.png": [[44, 9, "cyan", 0.5], [78, 9, "cyan", 0.5]],
        # (the congregation's lectern: its book's glowing lines)
        "props/lectern.png": [[14, 4, "cyan", 0.5]],
    })
