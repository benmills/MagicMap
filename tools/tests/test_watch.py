"""What the addon notices without being asked (game/Watch.lua; docs/telemetry.md "Without asking"), on the sim: the
cursor resting on a pin with its tooltip, and on one a Questie icon has taken the mouse over, with none; a click a pin
takes, and one on another addon's icon that nothing comes of; a zoom of the map's own that comes back, one you undo,
one nothing named; where the time went; the journal of what you did. Read back by tools/telemetry.py --watch."""
import telemetry
from test_addon import boot, errors
from test_telemetry import SAVE, client


def test_watch(tmp_path, capsys):
    L, sim, ns = boot()
    sim.Slash("/mm toggle")
    ns.UI.Window.frame.SetSize(ns.UI.Window.frame, 300, 300)
    sim.Run(6)
    G, view, cam, M = L.globals(), ns.UI.Window.view, ns.UI.Camera.cam, ns.UI.Motion
    ns.UI.Feel.Set("motion.idle", False)  # (the zooms set here stay)
    M.SetZoom(96, "script")
    sim.Run(1)
    s = list(ns.Game.db.telemetry.sessions.values())[-1]
    odd = lambda: [(o.k, o.sig, o.n) for o in s.odd.values()]  # noqa: E731
    journal = lambda: [(j.k, j.d if isinstance(j.d, str) else dict(j.d)) for j in s.journal.values()]  # noqa: E731
    assert odd() == [], odd()  # (a login, the window sized, the idle return, a script's zoom: none of them odd)

    q = sim.LoadQuestie()
    sim.FireEvent("ADDON_LOADED", "Questie")
    quests = {e.key: e.pos for e in ns.Model.Known("quests")[0].values()}
    a, b = quests["quest:60"], quests["quest:62"]
    w, h = ns.UI.Window.Size()

    def at(col, row):
        return 0.5 + (col - cam.cx) * cam.zoom / w, 0.5 - (row - cam.cy) * cam.zoom / h

    def icon(data, col, row):
        i = sim.QuestieIcon(L.table_from(data))
        north, west = ns.Atlas.TileToWorld(col, row)
        q.AddWorldMapIconWorld(q, G.Questie, i, 0, west, north, 3)
        return i

    # The cursor rests on a pin of ours, the map with the mouse: its tooltip shows. Clicked: its popup, the click taken.
    sim.MoveCursorTo(view, *at(a.col, a.row))
    sim.FireScript(view, "OnEnter", False)
    sim.Run(1)
    assert s.counts["rest ours"] == 1 and s.counts["rest ours: no tooltip"] is None and odd() == []
    sim.Click(view, "LeftButton", *at(a.col, a.row))
    sim.Run(1)
    assert ns.UI.Popup.IsOpen() and s.counts["click ours"] == 1 and s.counts["click ours: nothing"] is None
    assert s.counts["rest: popup"] == 1  # (no tooltip beside a popup: not judged)
    ns.UI.Popup.frame.Hide(ns.UI.Popup.frame)

    # A Questie icon on that pin takes the mouse from the map and shows no tooltip (the sim's shows none): odd, once
    # for the signature, with the moment; under a button of ours instead (the mouse with neither), not judged.
    sim.FireScript(view, "OnLeave", False)
    sim.cursorX, sim.cursorY = 5, 5
    G.OverOurs = icon({"Type": "monster", "Id": 60, "Name": "Kobold Worker"}, a.col, a.row)
    alone = icon({"Type": "event", "Id": 62}, b.col + 40 / cam.zoom, b.row)
    sim.Run(1.5)
    sim.MoveCursorTo(view, *at(a.col, a.row))
    sim.Run(1)
    assert odd() == [] and s.counts["rest: under something else"] == 1
    L.execute("function GetMouseFoci() return { OverOurs } end")  # (the client's answer: the icon has the mouse)
    sim.MoveCursorTo(view, *at(a.col, a.row + 3 / cam.zoom))
    sim.Run(1)
    assert odd() == [("hover", "both: quests + Questie monster, ours gated", 1)], odd()
    d = s.odd[1].d
    assert d.ours == 'quests "Kobold Candles"' and d.theirs == 'Questie monster 60 "Kobold Worker"' and d.zoom == 96
    assert d.focus == 'Questie monster 60 "Kobold Worker" (another addon\'s icon)' and d.gate.startswith("the map doesn't have the mouse")
    assert s.counts["rest both"] == 1 and s.counts["rest both: no tooltip"] == 1

    # A click on another addon's icon that nothing we can see comes of; with Shift it's the addon's own business.
    G.Alone = alone
    L.execute("function GetMouseFoci() return { Alone } end")
    sim.Click(alone, "LeftButton")
    sim.Run(1)
    assert ("click", "theirs: Questie event (LeftButton)", 1) in odd(), odd()
    assert odd()[-1] == ("hover", "theirs: Questie event", 1)  # (and the cursor left on it: no tooltip either)
    sim.modifiers.shift = True
    sim.Click(alone, "LeftButton")
    sim.modifiers.shift = False
    sim.Run(1)
    assert s.counts["click theirs"] == 2 and s.counts["click theirs: nothing"] == 1 and s.counts["click theirs: modified"] == 1
    L.execute("GetMouseFoci = nil")
    sim.cursorX, sim.cursorY = 5, 5
    sim.Run(1)

    # Zooms: the map's own out and back; one of its own that you wheel back; the zoom moved with no name. Yours, and
    # a small building's in and out, aren't odd.
    n = len(odd())
    sim.Wheel(view, 1)
    sim.Run(1)
    sim.Wheel(view, -1)
    sim.Run(1)
    M.ZoomTo(200, "interior")
    sim.Run(1)
    M.ZoomTo(96, "interior")
    sim.Run(1)
    assert len(odd()) == n, odd()[n:]
    sim.cursorX, sim.cursorY = 5, 5
    sim.Run(7)  # (each of these apart from the last: a zoom back within 6 s of another of the map's own is a bounce)
    M.ZoomTo(200, "idle")
    sim.Run(1.5)
    M.ZoomTo(96, "steps")
    sim.Run(1.5)
    assert odd()[n:] == [("zoom", "bounce: idle then steps", 1)], odd()[n:]
    assert (s.odd[len(odd())].d.a, s.odd[len(odd())].d["from"], s.odd[len(odd())].d.to, s.odd[len(odd())].d.after) == ("idle", 96, 200, 96)
    sim.Run(7)
    M.ZoomTo(200, "whole")
    sim.Run(1.5)
    sim.Wheel(view, -1)
    sim.Run(1.5)
    assert odd()[n + 1:] == [("zoom", "undone: whole then your wheel", 1)], odd()[n:]
    sim.cursorX, sim.cursorY = 5, 5
    cam.zoom = 300
    sim.Run(1)
    assert odd()[-1] == ("zoom", "unnamed", 1) and s.counts["zoom unnamed"] == 1

    # The journal: what you did, in order; a slider's notches one entry; the wheel's zooms counted, not kept.
    sim.Slash("/mm pins")
    ns.UI.Feel.Set("glow.size", 1.5)
    ns.UI.Feel.Set("glow.size", 1.8)
    ns.UI.BigMap.Toggle()
    sim.Run(2)
    got = journal()
    assert ("command", "toggle") in got and ("command", "pins") in got and ("big", "open") in got
    assert ("setting", {"key": "glow.size", "v": 1.8}) in got and ("setting", {"key": "glow.size", "v": 1.5}) not in got
    assert ("odd", "zoom: unnamed") in got and ("zoom", {"why": "idle", "from": 96, "to": 200}) in got
    assert not any(k == "zoom" and d["why"] == "wheel" for k, d in got) and s.counts["zoom wheel"] == 3
    assert s.counts["secs small"] >= 20 and s.counts["secs big"] >= 1
    assert not errors(sim, ns), errors(sim, ns)

    # Read back: each odd with its moment, the rates, the journal.
    sim.FireEvent("PLAYER_LOGOUT")
    sv = tmp_path / "MagicMap.lua"
    sv.write_text(L.eval(SAVE)(G.MagicMap2DB), encoding="latin-1")
    client(tmp_path)
    assert telemetry.main(["--wow", str(tmp_path), "--sv", str(sv), "--refs", str(tmp_path / "refs"), "--watch", "--trace"]) == 0
    out = capsys.readouterr().out
    for want in ("x1 hover  both: quests + Questie monster, ours gated", 'theirs=Questie monster 60 "Kobold Worker"',
                 "x1 click  theirs: Questie event (LeftButton)", "x1 zoom  bounce: idle then steps",
                 "hover: the cursor rested on a pin or icon 4 times; no tooltip on 3 (75%): ours 0 of 1, theirs 2 of 2, both 1 of 1",
                 "not judged: 1 popup, 1 under something else",
                 "click: 3 on a pin or icon; nothing came of 1: ours 0 of 1, theirs 1 of 2; 1 with a modifier (not judged)",
                 "! unnamed 1 (the zoom moved and nothing said so)", "the map's own: idle 2, interior 2, steps 1, whole 1",
                 "time: small ", "command pins", "setting {key=glow.size v=1.8}", "big open"):
        assert want in out, (want, out)
