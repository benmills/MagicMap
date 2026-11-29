"""The map's interactions on the simulated client (ui/Menus.lua, ui/ZoneInfo.lua, ui/Window.lua's
input), as the spike's (Core.lua:1161-1240, 1247-1416, 1698-1735; Layers.lua:1786-1811, 1996-2122; ZoneInfo.lua):

  test_picker: the title's click opens the map picker: Continents (300 tiles or more), Other maps, Instances by
    kind and the continent their entrance is on, a lone group's level skipped; a pick shows the map whole, following
    off; a drag of the title picks nothing (F4, S60).
  test_map_and_zone: /mm map alone lists the maps, by id or name shows one whole; an instance's map shown whole has
    no arrow, line to your waypoint, blips or names (the exit's instance-map scenario); /mm zone flies to a zone (0.55 s, fit
    0.92, following off), with the spike's messages (F18).
  test_zone_hover: big (or off your map) with more than one zone in view, the zone under the cursor lit, its name
    brighter (S36's hover); a click flies there in 0.55 s, following off; a quest's area isn't clickable
    while zone clicks are on offer, a pin still is (F17).
  test_modified_clicks: Ctrl-click a waypoint there, Ctrl-right-click none, Shift-click the /way line (the waypoint
    and way Commands, carried out by Game's handlers: M3.2's); none off the zones' maps, where the press is the
    map's (F35, F36).
  test_inspector: the right-click menu: Waypoint here, Clear waypoint (one set, wherever) as they apply; big, it leads with the
    zone, its subzone and coordinates, its levels against yours, how far (5 yd steps close, 10 further, thousands
    with commas) and which way from you, at most 2 quests whose areas hold the spot (F37, F38, S62).
"""
from test_addon import errors
from test_quest_areas import CANDLES_NEAR, HOGGER
from test_quests import FRONTIER, GOLD, client

SEP = "|cff9d9d9d  ·  |r".encode("utf-8").decode("latin-1")  # the inspector's (the sim's Lua strings: latin-1)


def items(d):
    return [(e.kind, e.text) for e in d["items"].values()]


def sub(d, text):
    return next(e for e in d["items"].values() if e.text == text)


def near(a, b, eps=1e-6):
    return all(abs(x - y) < eps for x, y in zip(a, b))


def sea(L, ns):
    """A spot in view on no zone's map."""
    return L.eval("""function(ns)
        local cam, w, h = ns.UI.Camera.cam, ns.UI.Window.Size()
        for x = 10, w - 10, 10 do
            for y = 10, h - 10, 10 do
                local col, row = ns.Atlas.Camera.ScreenToTile(cam, w, h, x, y)
                if not ns.Atlas.ZoneMapAt(ns.UI.Camera.inst, col, row) then return col, row end
            end
        end
    end""")(ns)


def cam(ns):
    c = ns.UI.Camera.cam
    return c.cx, c.cy, c.zoom


def fit(L, ns, r, margin):
    """Where Motion fits tile rect r at margin (atlas/Camera.lua)."""
    w, h = ns.UI.Window.Size()
    return L.eval("function(ns, r, w, h, m) return ns.Atlas.Camera.Fit(r.col0, r.row0, r.col1, r.row1, w, h, m, 16, 800) end")(
        ns, r, w, h, margin)


def test_picker():
    L, sim, ns, G = client([])
    hit, UI = ns.UI.Title.hit, ns.UI
    sim.FireScript(hit, "OnClick", "LeftButton", False)
    root = sim.menu
    assert items(root) == [("title", "Continents"), ("radio", "Eastern Kingdoms"), ("radio", "Kalimdor"),
                           ("button", "Other maps"), ("divider", None), ("title", "Instances"), ("button", "Dungeons"),
                           ("button", "Raids")]
    assert ("radio", "Azshara Crater") in items(sub(root, "Other maps"))
    dungeons = sub(root, "Dungeons")
    assert items(dungeons) == [("button", "Eastern Kingdoms"), ("button", "Kalimdor"), ("button", "Other")]
    assert items(sub(dungeons, "Eastern Kingdoms")) == [("radio", n) for n in ("Deadmines", "Scarlet Monastery",
                                                                               "Scholomance", "Shadowfang Keep", "Stratholme")]
    assert items(sub(sub(root, "Raids"), "Eastern Kingdoms")) == [("radio", "Blackwing Lair"), ("radio", "Zul'Gurub")]
    ek, kalimdor = sub(root, "Eastern Kingdoms"), sub(root, "Kalimdor")
    assert ek.isSelected() and not kalimdor.isSelected()
    # Picked: Kalimdor whole (its continent's rect at fit 1), following off.
    assert kalimdor.onSelect() == G.MenuResponse.Close
    sim.Run(0.5)
    r = ns.Atlas.MapRect(ns.Atlas.Continent(1))
    assert UI.Camera.inst == 1 and not UI.Camera.follow and near(cam(ns), fit(L, ns, r, 1.0))
    # The title dragged: the window moves, no menu.
    sim.menu = None
    for script in ("OnDragStart", "OnDragStop", "OnClick"):
        sim.FireScript(hit, script, "LeftButton", False)
    assert sim.menu is None
    sim.FireScript(hit, "OnClick", "LeftButton", False)
    assert sim.menu is not None and sub(sim.menu, "Kalimdor").isSelected()
    # Instances of one continent only: no continent level under their kind; no raids, no Raids.
    L.execute("""local ns = ...
        local maps = { { inst = 0, name = "Eastern Kingdoms" }, { inst = 33, name = "Shadowfang Keep", kind = "dungeon", continent = 0 },
            { inst = 36, name = "Deadmines", kind = "dungeon", continent = 0 } }
        ns.Atlas.Maps = function() return maps end""", ns)
    sim.FireScript(hit, "OnClick", "LeftButton", False)
    assert items(sim.menu) == [("title", "Continents"), ("radio", "Eastern Kingdoms"), ("divider", None),
                               ("title", "Instances"), ("button", "Dungeons")]
    assert items(sub(sim.menu, "Dungeons")) == [("radio", "Deadmines"), ("radio", "Shadowfang Keep")]
    assert not errors(sim, ns), "\n\n".join(errors(sim, ns))


def test_map_and_zone():
    L, sim, ns, G = client([], shown=False)
    UI, A = ns.UI, ns.Atlas

    def said():
        return sim.prints[len(sim.prints)]

    sim.Slash("/mm map")
    assert said().startswith("|cffffd100MagicMap|r: usage: /mm map <id|name>  (0=Eastern Kingdoms, 1=Kalimdor, "
                             "33=Shadowfang Keep, 36=Deadmines,")
    # By name, the window hidden: shown, Kalimdor whole.
    sim.Slash("/mm map kalimdor")
    sim.Run(1)
    assert UI.Window.frame.IsShown(UI.Window.frame) and UI.Camera.inst == 1 and not UI.Camera.follow
    # Back on you, Path to Lakeshire: the line to it, the view framing you and it (no edge arrow); not framed (the
    # setting off), the view back on you and the edge arrow where the line leaves it.
    UI.Motion.SetFollow(True)
    UI.Motion.SetZoom(96)
    L.execute("(...).UI.Track.Start({ kind = 'place', key = 'lake', name = 'Lakeshire', "
              "pos = { inst = 0, col = 36.09, row = 49.28 } }, true)", ns)
    sim.Run(1)
    assert UI.Path.pieces > 0 and not sim.state[UI.Path.edge].shown and UI.Camera.cam.cx > 33
    UI.Feel.Set("path.frame", False)
    sim.Run(1)
    assert UI.Path.pieces > 0 and sim.state[UI.Path.edge].shown and abs(UI.Camera.cam.cx - ns.Model.you.col) < 1e-6
    UI.Feel.Set("path.frame", True)
    # An instance's map by id: its tiles whole; no arrow (you're not on it), line, blips or names.
    sim.Slash("/mm map 36")
    sim.Run(2)
    c0, r0, c1, r1 = A.TileBounds(36)
    assert UI.Camera.inst == 36 and near(cam(ns), fit(L, ns, {"col0": c0, "row0": r0, "col1": c1, "row1": r1}, 1.0))
    live = {lay.name: sum(p.n for p in lay.front.pools.values()) if lay.front else 0
            for lay in UI.Engine.layers.values()}
    assert live.pop("tiles") > 0 and not any(live.values()), live
    assert not sim.state[UI.You.arrow].shown
    assert UI.Path.pieces == 0 and not sim.state[UI.Path.edge].shown
    # A zone by part of its name, the map shown's first, then by map: flown to.
    sim.Slash("/mm zone westf")
    westfall = next(z for z in A.Zones(0).values() if z.name == "Westfall")
    sim.Run(0.3)
    assert UI.Camera.inst == 0 and not near(cam(ns), fit(L, ns, westfall, 0.92))
    sim.Run(0.3)
    assert near(cam(ns), fit(L, ns, westfall, 0.92)) and not UI.Camera.follow
    # Off your map, not hovering: the title names the zone flown to, big too, till another map's shown
    # (Core.lua:1071, 1125, 1302).
    title = lambda: UI.Title.title.GetText(UI.Title.title)  # noqa: E731
    UI.Feel.Set("title.rest", "zone,time")  # (the zone first: by default the time is)
    sim.cursorX, sim.cursorY = 100, 100
    sim.Slash("/mm map 0")
    sim.Slash("/mm map kalimdor")
    sim.Slash("/mm zone durotar")
    sim.Run(1)
    view = UI.Window.view
    assert UI.Camera.inst == 1 and not view.IsMouseOver(view) and title() == "Durotar"
    sim.Press("M")
    sim.Run(1)
    assert title() == "Durotar"
    sim.Slash("/mm map 0")
    sim.Run(0.2)
    sim.Slash("/mm map 1")
    sim.Run(0.2)
    assert title() == "Kalimdor"
    sim.Press("M")
    sim.Run(1)
    sim.Slash("/mm zone nowhere")
    assert said() == "|cffffd100MagicMap|r: no zone matching 'nowhere'"
    sim.Slash("/mm zone")
    assert said().startswith("|cffffd100MagicMap|r: /mm [toggle] | follow | map <id|name> | zone <name> |")
    assert not errors(sim, ns), "\n\n".join(errors(sim, ns))


def test_zone_hover():
    L, sim, ns, G = client([GOLD])
    UI, S, view = ns.UI, sim.state, ns.UI.Window.view
    L.execute("""local Sim, ns = ...
        -- The zone name glowing (the pointed-at zone's: ui/ZoneInfo.lua's own account), "" for none.
        function Lit() return (ns.UI.ZoneInfo.Lit()) or "" end""", sim, ns)
    sim.FireScript(view, "OnEnter", False)
    G.Over(32.6, 49.9)  # Elwynn, your map at the minimap's size: no zone to click
    sim.Run(0.3)
    assert G.Lit() == ""
    sim.Press("M")
    sim.Run(1)
    z = UI.Camera.cam.zoom
    G.Over(32.6, 49.9)
    sim.Run(0.3)
    assert G.Lit() == "Elwynn Forest"
    # Its name glows, golden, come and at rest 0.3 s on; the name itself stays as it's dressed (your zone's Gold:
    # you're in it), the hover no colour of its own. The glow: 32 copies of the name behind it, in its colour.
    label = next(fs for fs in UI.Labels.front.pools.label.values() if getattr(fs, "text", None) == "Elwynn Forest")
    _, lit, spread, rgb = UI.ZoneInfo.Lit()
    assert (lit, spread) == (1, 1) and [round(v, 2) for v in rgb.values()] == [1, 0.78, 0.1]
    assert list(label.color.values()) == [1, 0.82, 0, 0.95]
    glow = next(g for g in UI.Labels.front.glows.values() if g.name is not None)
    copies = [glow[i] for i in range(1, 33)]
    assert all(S[c].shown and S[c].text == "Elwynn Forest" and S[c].font[3] == "" for c in copies)

    def glowing(text):  # (the zone under the pointer is looked for each frame on the big map: the next frame's)
        sim.Step()
        assert G.Lit() == text, G.Lit()
    # It comes and goes with a snap: left, most of its light is gone in 4 frames and it's hidden within 0.3 s; come
    # to, most of its light is there in 4 frames, never dimming, its rings springing a little past their place and
    # back to rest.
    G.Over(35.9, 51.3)  # Deadwind Pass: its name glows, Elwynn's glow goes; Elwynn's name as it was throughout
    glowing("Deadwind Pass")
    going = next(g for g in UI.Labels.front.glows.values() if g.to == 0 and g.name is not None)
    for _ in range(4):
        sim.Step()
    assert going.a < 0.5
    sim.Run(0.3)
    assert going.name is None and not any(S[c].shown for c in copies)
    assert G.Lit() == "Deadwind Pass" and list(label.color.values()) == [1, 0.82, 0, 0.95]
    G.Over(32.6, 49.9)
    glowing("Elwynn Forest")
    trace = []
    for _ in range(30):
        sim.Step()
        trace.append(UI.ZoneInfo.Lit()[1:3])
    lights, spreads = [a for a, _ in trace], [k for _, k in trace]
    assert lights[3] > 0.7 and lights == sorted(lights) and lights[-1] == 1, lights
    assert 1.02 < max(spreads) < 1.2 and spreads[0] < 1 and spreads[-1] == 1, spreads
    G.Over(35.9, 51.3)
    sim.Run(0.3)
    # With the level lines on, the name alone glows (its level line is left alone).
    UI.Feel.Set("labels.levels", True)
    sim.Run(1)
    G.Over(32.6, 49.9)
    sim.Run(0.3)
    assert G.Lit() == "Elwynn Forest"
    G.Over(35.9, 51.3)
    sim.Run(0.3)
    assert G.Lit() == "Deadwind Pass"
    UI.Feel.Set("labels.levels", False)
    sim.Run(1)
    # Glow on hover, a setting: off, no name glows; on, in the glow's colour (another setting).
    UI.Feel.Set("labels.hover", False)
    G.Over(32.6, 49.9)
    sim.Run(0.3)
    assert G.Lit() == ""
    UI.Feel.Set("labels.hover", True)
    UI.Feel.Set("labels.glowColor", "Sky")
    sim.Run(0.3)
    assert G.Lit() == "Elwynn Forest" and [round(v, 2) for v in UI.ZoneInfo.Lit()[3].values()] == [0.6, 0.82, 1]
    UI.Feel.Set("labels.glowColor", "Gold")

    # The pointed-at look's size and outline, settings too: the name bigger and thick while pointed at, and back as
    # it was dressed once left.
    def name(text):
        return next(fs for fs in UI.Labels.front.pools.label.values() if getattr(fs, "text", None) == text)

    def face(text):
        f = sim.state[name(text)].font
        return f[2], f[3]
    UI.Feel.Set("labels.hoverSize", 1.2)
    UI.Feel.Set("labels.hoverOutline", "thick")
    sim.Run(0.3)
    assert G.Lit() == "Elwynn Forest" and face("Elwynn Forest") == (26, "THICKOUTLINE")
    G.Over(35.9, 51.3)
    sim.Run(0.3)
    assert face("Elwynn Forest") == (22, "OUTLINE") and face("Deadwind Pass") == (26, "THICKOUTLINE")
    UI.Feel.Set("labels.hoverSize", 1)
    UI.Feel.Set("labels.hoverOutline", "same")
    sim.Run(0.3)
    assert face("Deadwind Pass") == (22, "OUTLINE")
    # Your zone's name in a look of its own, each part a setting: off, it's dressed as the rest; its size and
    # outline its own, the other names' as they were.
    UI.Feel.Set("labels.here", False)
    sim.Run(1)
    assert [round(v, 2) for v in name("Elwynn Forest").color.values()] == [1, 0.89, 0.63, 0.95]
    UI.Feel.Set("labels.here", True)
    UI.Feel.Set("labels.hereColor", "Sky")
    UI.Feel.Set("labels.hereSize", 1.2)
    UI.Feel.Set("labels.hereOutline", "none")
    G.Over(35.9, 51.3)
    sim.Run(1)
    assert [round(v, 2) for v in name("Elwynn Forest").color.values()] == [0.6, 0.82, 1, 0.95]
    assert face("Elwynn Forest") == (26, "") and face("Deadwind Pass") == (22, "OUTLINE")
    for key in ("labels.hereColor", "labels.hereSize", "labels.hereOutline"):
        UI.Feel.Set(key, UI.Feel.Default(key))
    sim.Run(1)
    assert face("Elwynn Forest") == (22, "OUTLINE")
    # Zoomed in on one zone's heart: nothing to click.
    G.Over(32.6, 49.9)
    sim.Run(0.3)
    UI.Motion.SetZoom(600)
    sim.Run(1)
    assert G.Lit() == ""
    UI.Motion.SetZoom(z)
    sim.Run(1)

    # A click on Gold Dust's area (no pin under it): not the quest's, while zone clicks are on offer, but the zone's:
    # flown to, fit 0.92, in 0.55 s, following off. Held still, nothing lit (Core.lua:1323, 1349); the press's zone flown to.
    G.Over(32.15, 49.7)
    sim.Run(0.3)
    assert G.Lit() == "Elwynn Forest"
    sim.buttonsDown["LeftButton"] = True
    sim.FireScript(view, "OnMouseDown", "LeftButton")
    sim.Run(0.2)
    assert G.Lit() == "" and not UI.Motion.Dragging()
    sim.buttonsDown["LeftButton"] = None
    sim.FireScript(view, "OnMouseUp", "LeftButton")
    sim.Step()
    elwynn = ns.Atlas.MapRect(1429)
    sim.Run(0.4)
    assert not UI.Camera.follow and not near(cam(ns), fit(L, ns, elwynn, 0.92))
    sim.Run(0.2)
    assert near(cam(ns), fit(L, ns, elwynn, 0.92)) and sim.superTracked == 0
    # Its pin is still its quest's: its popup (ui/Popup.lua), no flight; its Track follows the quest.
    G.Over(GOLD["col"], GOLD["row"])
    sim.Run(0.3)
    sim.Click(view, "LeftButton", sim.cursorX, sim.cursorY, "screen")
    rows = UI.Popup.buttons
    assert [rows[i].label for i in (1, 2, 3)] == ["Track", "Path to", "Open in quest log"]
    sim.FireScript(rows[1], "OnClick", "LeftButton", False)
    sim.Run(0.2)
    assert sim.superTracked == 47 and near(cam(ns), fit(L, ns, elwynn, 0.92))
    assert not errors(sim, ns), "\n\n".join(errors(sim, ns))


def test_modified_clicks():
    L, sim, ns, G = client([])
    UI, mods, view, obs = ns.UI, sim.modifiers, ns.UI.Window.view, ns.Game.obs
    said = len(sim.prints)

    def click(button, col, row, key):
        mods[key] = True
        G.Over(col, row)
        sim.Click(view, button, sim.cursorX, sim.cursorY, "screen")  # (Game's input step carries it out)
        mods[key] = None

    before = cam(ns)
    click("LeftButton", 32.5, 49.6, "ctrl")
    w = obs.waypoint
    assert sim.waypoint.uiMapID == 1429 and w.inst == 0 and near((w.col, w.row), (32.5, 49.6), 1e-3)
    click("RightButton", 32.5, 49.6, "ctrl")
    assert sim.waypoint is None and obs.waypoint is False and sim.menu is None
    click("LeftButton", 31.0, 50.2, "shift")
    x, y = ns.Atlas.TileToMap(1429, 31.0, 50.2)
    way = sim.chat.split(" ")
    assert way[:3] == ["/way", "Elwynn", "Forest"] and near((float(way[3]), float(way[4])), (x * 100, y * 100), 0.1)
    sim.chat = None
    click("RightButton", 31.0, 50.2, "shift")
    assert sim.chat is None and sim.waypoint is None and sim.menu is None and cam(ns) == before and UI.Camera.follow
    # Off the zones' maps (the sea, further out): nothing taken, the press the map's.
    UI.Motion.SetZoom(30)
    sim.Run(0.5)
    col, row = sea(L, ns)
    click("LeftButton", col, row, "ctrl")
    assert sim.waypoint is None and len(sim.prints) == said
    assert not errors(sim, ns), "\n\n".join(errors(sim, ns))


def test_inspector():
    L, sim, ns, G = client([GOLD, HOGGER, CANDLES_NEAR, FRONTIER], followed=176)
    UI, view, obs = ns.UI, ns.UI.Window.view, ns.Game.obs
    # Every area and cell explored, as Game's sweep would hand them over (obs.explored, obs.exploredCells): line 2
    # names the spot's (test_world_layers: the explored and landmark lines).
    L.execute("local ns, all = ..., setmetatable({}, { __index = function() return true end })\n"
              "local rows = setmetatable({}, { __index = function() return all end })\n"
              "local cells = setmetatable({}, { __index = function() return rows end })\n"
              "ns.Game.Part('explored', function() return all end)\n"
              "ns.Game.Part('exploredCells', function() return cells end)", ns)

    def menu(col, row):
        G.Over(col, row)
        sim.Click(view, "RightButton", sim.cursorX, sim.cursorY, "screen")
        return items(sim.menu) if sim.menu else None

    # Small: the actions alone.
    assert menu(32.28, 49.65) == [("button", "Waypoint here")]
    sim.Press("M")
    sim.Run(1)
    gold, grey, white = "|cffffd100", "|cff9d9d9d", "|cffffffff"  # (ui/Tip.lua's one DIM)
    # In Gold Dust's area alone: Hogger's pin is in none (you follow Hogger; it isn't listed).
    lines = menu(32.28, 49.65)
    assert lines == [
        ("title", gold + "Elwynn Forest|r"),
        ("title", white + "Crystal Lake|r" + SEP + grey + "48.5, 63.7|r"),
        ("title", grey + "Level|r |cffffd1001-10|r" + SEP + white + "185 yd|r " + grey + "E of you|r"),
        ("title", grey + "Quest|r |cffffd100Gold Dust Exchange|r " + grey + "7|r"),
        ("title", grey + "Graveyard|r " + white + "Goldshire|r" + SEP + grey + "310 yd W|r"),  # (M4.1's places)
        ("divider", None), ("button", "Waypoint here")]
    # Quest areas off: no area drawn there (its parent off: Layers.lua:82-87, 2297).
    UI.Engine.SetLayer("questAreas", False)
    sim.Run(0.5)
    assert [t for _, t in menu(32.28, 49.65) if t and "Quest|r" in t] == []
    UI.Engine.SetLayer("questAreas", True)
    sim.Run(1)
    assert len([t for _, t in menu(32.28, 49.65) if t and "Quest|r" in t]) == 1
    # How far: 5 yd steps close by, 10 further out, thousands apart; here: "You're here".
    assert menu(32.45, 49.75)[2][1].endswith(white + "270 yd|r " + grey + "E of you|r")
    assert menu(34.95, 49.75)[2][1].endswith(white + "1,600 yd|r " + grey + "E of you|r")
    assert menu(31.9, 49.7)[2][1].endswith(white + "40 yd|r " + grey + "NW of you|r")
    assert menu(31.95, 49.75)[2][1].endswith(grey + "You're here|r")
    # Westfall, its lowest level one over yours (8): yellow, as a quest of that level (orange from 3 over, red from 5).
    assert menu(29.0, 50.5)[2][1].startswith(grey + "Level|r |cffffd1009-18|r")
    # Waypoint here: the game's waypoint at the spot (the waypoint Command, Game's handler).
    menu(32.5, 49.6)
    sub(sim.menu, "Waypoint here").onSelect()
    sim.Step()  # (carried out in Game's input step)
    w = obs.waypoint
    assert sim.waypoint.uiMapID == 1429 and near((w.col, w.row), (32.5, 49.6), 1e-3)
    # A waypoint known (Model's): Clear waypoint.
    UI.Motion.SetFollow(False)
    lines = menu(32.5, 49.6)
    assert lines[-2:] == [("button", "Waypoint here"), ("button", "Clear waypoint")]
    sub(sim.menu, "Clear waypoint").onSelect()
    sim.Step()
    assert sim.waypoint is None and obs.waypoint is False and len(ns.Model.Known("waypoint")[0]) == 0
    assert ("button", "Clear waypoint") not in menu(32.5, 49.6)
    # One on a map Atlas hasn't (a mine's own): no pin, but Clear waypoint (Layers.lua:2080-2081).
    sim.waypoint = L.eval("UiMapPoint.CreateFromCoordinates")(1601, 0.5, 0.5)
    sim.FireEvent("USER_WAYPOINT_UPDATED")
    sim.Step()
    assert obs.waypoint is False and ("button", "Clear waypoint") in menu(32.5, 49.6)
    sub(sim.menu, "Clear waypoint").onSelect()
    sim.Step()
    assert sim.waypoint is None and ("button", "Clear waypoint") not in menu(32.5, 49.6)
    assert not errors(sim, ns), "\n\n".join(errors(sim, ns))
