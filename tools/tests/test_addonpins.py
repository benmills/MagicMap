"""Other addons' HereBeDragons pins on our map, on the sim (game/AddonPins.lua):
world pins past 48 px a tile only those flagged for continents, none drawn for the library's own map
alone (-1) or bigger than 128 px, none of Questie's turn-ins our quests layer shows; minimap pins on a
host of Game's on the minimap socket, centred on you at the Minimap's view, each where the library
puts it, so on its spot on our map, out of sight under Rotate Minimap, off your map and for a renamed
copy whose world pins we host, back on the Minimap at release.
Game reads UI's View: its sockets (ui/Sockets.lua) and layers. The world pins' round trip and Questie's scale: replays/R-G6.lua, R-G6b.lua; the hidden host
while there's no minimap socket: R-G6c.lua."""
from test_addon import boot, errors

# Questie's world pins in Elwynn: (Type, Id, flag, size px).
PINS = {"world": ("available", 77, 3, 16), "continent": ("available", 71, 2, 16), "parent": ("available", 72, 1, 16),
        "zone": ("available", 73, 0, 16), "own": ("available", 74, -1, 16), "big": ("available", 75, 3, 129),
        "128": ("available", 76, 3, 128), "turnIn": ("complete", 62, 3, 16), "notDone": ("complete", 60, 3, 16),
        "offer": ("available", 62, 3, 16), "offered": ("available", 70, 3, 16)}  # (70: one our offers layer shows)


def world_pins(L, sim, q):
    icons = {}
    for i, (name, (kind, qid, flag, px)) in enumerate(PINS.items()):
        icon = sim.QuestieIcon(L.table_from({"Type": kind, "Id": qid}))
        icon.SetSize(icon, px, px)
        q.AddWorldMapIconMap(q, L.globals().Questie, icon, 1429, 0.3 + 0.02 * i, 0.5, flag)
        icons[name] = icon
    return icons


def hosted(L, icons, canvas):
    same = L.eval("rawequal")
    return sorted(n for n, icon in icons.items() if same(icon.GetParent(icon).GetParent(icon.GetParent(icon)), canvas))


def test_world_pins():
    """The show rules: at 96 px a tile all but the library's own map's and the frame bigger than a pin (a
    turn-in too, with our quests layer on: it draws none, and the "!" of one our offers layer shows); zoomed out past
    48, the continent's alone; past about two zones across the view (three on the big map), none; the quests layer
    off, Questie's turn-in still; the offers layer off, its "!"."""
    L, sim, ns = boot()
    sim.Slash("/mm toggle")
    ns.UI.Window.frame.SetSize(ns.UI.Window.frame, 300, 300)  # (8 tiles across at 40: within two zones)
    sim.Run(3)
    q = sim.LoadQuestie()
    sim.FireEvent("ADDON_LOADED", "Questie")
    view = ns.UI.View()
    icons = world_pins(L, sim, q)
    canvas = view.sockets.world.frame
    sim.Run(0.5)
    assert ns.Game.obs.quests[2].id == 62 and ns.Game.obs.quests[2].complete
    assert hosted(L, icons, canvas) == ["128", "continent", "notDone", "offer", "parent", "world", "zone"]

    ns.UI.Motion.SetZoom(40)  # a continent's
    sim.Step()
    sim.Step()
    assert view.sockets.world.zoom == 40
    sim.Run(0.5)
    assert hosted(L, icons, canvas) == ["128", "continent", "notDone", "offer", "world"]
    ns.UI.Motion.SetZoom(48)
    sim.Run(0.5)
    assert hosted(L, icons, canvas) == ["128", "continent", "notDone", "offer", "parent", "world", "zone"]
    # Wider than about two zones across (13 tiles: 300 px at 20 is 15): no world socket, every pin given back.
    ns.UI.Motion.SetZoom(20)
    sim.Run(0.5)
    assert view.sockets.world is None and hosted(L, icons, canvas) == []
    ns.UI.Motion.SetZoom(48)
    sim.Run(0.5)
    assert len(hosted(L, icons, canvas)) == 7

    # The big map: up to about three zones across (15 tiles shown; 22 not).
    sim.Press("M")
    sim.Run(1)
    w, h = ns.UI.Window.Size()
    ns.UI.Motion.SetZoom(max(w, h) / 15)
    sim.Run(1)
    assert ns.UI.BigMap.big and view.sockets.world is not None and len(hosted(L, icons, view.sockets.world.frame)) > 0
    ns.UI.Motion.SetZoom(max(w, h) / 22)
    sim.Run(1)
    assert view.sockets.world is None
    sim.Press("M")
    sim.Run(1)
    ns.UI.Motion.SetZoom(48)
    sim.Run(0.5)

    ns.UI.Feel.Set("pins.quests.show", False)  # ours off: Questie's turn-in is the one shown, by the next regular pass
    sim.Run(1.1)
    assert "turnIn" in hosted(L, icons, canvas)
    ns.UI.Feel.Set("pins.offer.show", False)  # likewise Questie's "!"
    sim.Run(1.1)
    assert "offered" in hosted(L, icons, canvas)
    assert not errors(sim, ns), "\n\n".join(errors(sim, ns))


def test_minimap_pins():
    """GatherMate's herb (the shared copy) and Questie's (renamed) minimap pins through every host."""
    L, sim, ns = boot()
    sim.Slash("/mm toggle")
    sim.Run(3)
    q = sim.LoadQuestie()
    sim.FireEvent("ADDON_LOADED", "Questie")
    socket = ns.UI.View().sockets.minimap
    G, same = L.globals(), L.eval("rawequal")
    quest = sim.QuestieIcon(L.table_from({"Type": "available", "Id": 70}))
    q.AddMinimapIconMap(q, G.Questie, quest, 1429, 0.29, 0.56)
    world = sim.QuestieIcon(L.table_from({"Type": "available", "Id": 70}))  # its world pin: we host it
    q.AddWorldMapIconMap(q, G.Questie, world, 1429, 0.29, 0.56, 3)
    herb, frame, Atlas = sim.gatherPin, socket.frame, ns.Atlas
    sim.Run(0.5)
    host = herb.GetParent(herb)

    def spot(pin):  # its centre in the socket frame's units, from its TOPLEFT
        x, y = pin.GetCenter(pin)
        return x - frame.GetLeft(frame), y - frame.GetTop(frame)

    # Around you on the socket at the Minimap's view, the herb where our map has its spot.
    you = ns.Model.you
    z = socket.zoom
    hx, hy = spot(host)
    assert same(host.GetParent(host), frame) and herb.IsVisible(herb)
    assert abs(hx - you.col * z) < 1e-6 and abs(hy + you.row * z) < 1e-6
    assert host.GetWidth(host) == int(2 * G.C_Minimap.GetViewRadius() / Atlas.TILE_YARDS * z + 0.5)
    m = sim.maps[1429]  # the sim's Elwynn, where it put the herb
    col, row = m[5] + (m[7] - m[5]) * 0.297, m[6] + (m[8] - m[6]) * 0.546
    x, y = spot(herb)
    print(f"the herb {x - col * z:.2f}, {y + row * z:.2f} px off its spot at {z} px a tile")
    assert abs(x - col * z) < 0.6 and abs(y + row * z) < 0.6
    assert host.GetZoom(host) == G.Minimap.GetZoom(G.Minimap) and herb.GetFrameLevel(herb) > host.GetFrameLevel(host)

    # Questie's: its world pins hosted, they'd repeat them; its layer off, none of its pins (the switch hides them all).
    assert not same(quest.GetParent(quest), host) and not quest.IsVisible(quest)
    ns.UI.Engine.SetLayer("addon:Questie", False)
    sim.Step()
    assert not quest.IsVisible(quest)
    # GatherMate's herb (minimap pins alone: no row to turn it off) stays; Questie back on, still none (hosted).
    assert herb.IsVisible(herb)
    ns.UI.Engine.SetLayer("addon:Questie", True)
    sim.Step()
    assert same(herb.GetParent(herb), host) and herb.IsVisible(herb) and not quest.IsVisible(quest)

    # Rotate Minimap: the library turns them with your facing, our map doesn't: out of sight.
    sim.cvars.rotateMinimap = "1"
    sim.Step()
    assert not herb.IsVisible(herb)
    sim.cvars.rotateMinimap = "0"
    sim.Step()
    assert same(herb.GetParent(herb), host) and herb.IsVisible(herb)

    # The map shown isn't yours: they're around you, not on it.
    sim.Slash("/mm map 36")
    sim.Run(0.5)
    assert socket.inst == 36 and same(herb.GetParent(herb), host) and not herb.IsVisible(herb)
    sim.Slash("/mm follow")
    sim.Run(0.5)
    assert socket.inst == 0 and herb.IsVisible(herb)

    mm = G.Minimap

    sim.Slash("/mm toggle")  # released: back on the Minimap (at its home), placed there again
    sim.Step()
    assert not ns.Game.minimap.engaged and same(q.Minimap, mm) and same(sim.hbdPins.Minimap, mm)
    assert same(herb.GetParent(herb), mm) and herb.IsVisible(herb) and not host.IsShown(host)
    assert not errors(sim, ns), "\n\n".join(errors(sim, ns))


def test_pins_report():
    """/mm pins, for a pin that can't be hovered: with a Questie icon on one of our quest pins and the cursor there, it
    names the icon as what has the mouse, lists ours and theirs at the cursor, counts ours in view that touch or lie
    under an addon's icon, and keeps it all in a mark; zoomed out, ours whose centre another of ours has."""
    L, sim, ns = boot()
    sim.Slash("/mm toggle")
    ns.UI.Window.frame.SetSize(ns.UI.Window.frame, 300, 300)
    sim.Run(6)
    G, view, cam = L.globals(), ns.UI.Window.view, ns.UI.Camera.cam
    ns.UI.Feel.Set("motion.idle", False)  # (the zooms set here stay)
    ns.UI.Motion.SetZoom(96)
    q = sim.LoadQuestie()
    sim.FireEvent("ADDON_LOADED", "Questie")

    def icon(data, col, row):
        i = sim.QuestieIcon(L.table_from(data))
        north, west = ns.Atlas.TileToWorld(col, row)
        q.AddWorldMapIconWorld(q, G.Questie, i, 0, west, north, 3)
        return i

    def said(line):
        n = len(sim.prints)
        sim.Slash(line)
        sim.Step()
        return [sim.prints[i] for i in range(n + 1, len(sim.prints) + 1)]

    quests = {e.key: e.pos for e in ns.Model.Known("quests")[0].values()}
    a, b = quests["quest:60"], quests["quest:62"]
    G.OverOurs = icon({"Type": "monster", "Id": 60, "Name": "Kobold Worker"}, a.col, a.row)  # on our pin's centre
    icon({"Type": "event", "Id": 62}, b.col + 14 / cam.zoom, b.row)  # beside our turn-in: touching it
    sim.Run(0.5)
    w, h = ns.UI.Window.Size()
    sim.MoveCursorTo(view, 0.5 + (a.col - cam.cx) * cam.zoom / w, 0.5 - (a.row - cam.cy) * cam.zoom / h)
    L.execute("function GetMouseFoci() return { OverOurs } end")  # (the client's answer: the icon over our pin)
    got = said("/mm pins")
    assert got[1] == '  has the mouse: Questie monster 60 "Kobold Worker" (another addon\'s icon)'
    assert '  ours here: quests "Kobold Candles" 24 px, 0 px off' in got
    assert any(g.startswith('  other addons\' here: Questie monster 60 "Kobold Worker" 16 px, level ')
               and g.endswith(", takes the mouse") for g in got), got
    assert any(g.startswith("  in view: 4 of ours (quests 2, ") and g.endswith("2 of other addons' (Questie 2)") for g in got), got
    assert ("  of ours in view: 0 under another of ours at its centre; 2 touch an addon's icon, "
            "1 under one at its centre (Questie 1)") in got
    assert '  under an addon\'s: quests "Kobold Candles"' in got
    mark = list(ns.Game.db.telemetry.marks.values())[-1]
    assert mark.note == "pins" and mark.state.pins.under == 1 and mark.state.pins.touch == 2
    assert list(mark.state.pins.said.values())[1:] == got[1:-1]  # (what it said, but the mark's own line)

    L.execute("GetMouseFoci = nil")
    ns.UI.Motion.SetFollow(False)
    ns.UI.Motion.SetZoom(16)  # a continent's: our pins crowd, no addon's on the map
    sim.Run(1)
    got = said("/mm pins")
    assert any("under another of ours at its centre (offers under quests 1" in g for g in got), got
    assert any(g.startswith("  other addons' here: none on the map") for g in got), got
    assert not errors(sim, ns), errors(sim, ns)


def test_questie_tooltip():
    """A Questie icon's tooltip lists the icons its library has pinned on Blizzard's world map: hosted on ours, one off
    that map (another zone's) lists itself and the rest all the same, and given back its OnEnter is Questie's again."""
    L, sim, ns = boot()
    sim.Slash("/mm toggle")
    ns.UI.Window.frame.SetSize(ns.UI.Window.frame, 300, 300)
    sim.Run(3)
    G = L.globals()
    q = sim.LoadQuestie()
    sim.FireEvent("ADDON_LOADED", "Questie")

    def icon(qid, col, row):
        i = sim.QuestieIcon(L.table_from({"Type": "monster", "Id": qid}))
        north, west = ns.Atlas.TileToWorld(col, row)
        q.AddWorldMapIconWorld(q, G.Questie, i, 0, west, north, 3)
        return i

    def tip(i):
        sim.FireScript(i, "OnEnter")
        return list(sim.questieTip.values())

    you = ns.Model.you
    here, far = icon(60, you.col, you.row), icon(99, you.col + 6, you.row - 6)  # in Elwynn; off its map
    own = far.GetScript(far, "OnEnter")
    assert tip(far) == [60]  # Questie's alone: the world map (Elwynn's) has no pin for the far one
    sim.Run(0.5)
    canvas = ns.UI.View().sockets.world.frame
    assert hosted(L, {"here": here, "far": far}, canvas) == ["far", "here"]
    assert tip(far) == [60, 99] and tip(here) == [60, 99]
    provider = q.worldmapProvider
    assert provider.GetMap(provider).GetMapID() == 1429  # (the library's own map again after the call)
    sim.Slash("/mm toggle")  # given back
    sim.Run(0.5)
    assert L.eval("rawequal")(far.GetScript(far, "OnEnter"), own) and tip(far) == [60]
    assert not errors(sim, ns), errors(sim, ns)
