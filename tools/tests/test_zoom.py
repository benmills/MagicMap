"""The wheel's zoom (ui/Motion.lua; the spike's Core.lua:13-17, 965-980, 1420-1438) on the
simulated client: a tick chases its target in log space at 14/s and lands on it, quick ticks
stack, the tile under the cursor stays put (the buttons': the view's centre), the range is
16..800, and Camera.Settled / Camera.Velocity say when it's moving. Every wheel event is a tick, as the
spike's (test_feel.py holds the camera to the spike's frame by frame).

  .venv/bin/python -m pytest tools/tests/test_zoom.py -s   # prints the priced draw while zooming
"""
import functools
import math

import pytest

from test_addon import boot, errors

LAYERS = ("map: tiles", "map: labels", "map: rares")


def shown():
    L, sim, ns = boot()
    sim.Slash("/mm toggle")
    sim.Run(3)
    return L, sim, ns


def test_zoom_chase():
    L, sim, ns = shown()
    c, w, m, maths = ns.UI.Camera, ns.UI.Window, ns.UI.Motion, ns.Atlas.Camera
    assert c.Settled() and c.Velocity() == (0, 0)

    # Following: about you. Two quick ticks stack (a wheel's and the + button's); each frame closes
    # 1 - e^(-14/60) of the log distance.
    start, cx, cy = c.cam.zoom, c.cam.cx, c.cam.cy
    sim.Wheel(w.view, 1)
    m.ZoomStep(1)
    goal = start * 1.3 * 1.3
    assert c.cam.zoom == start and not c.Settled()
    zooms = []
    while c.cam.zoom != goal and len(zooms) < 30:  # landing within 0.002 log of it: ~0.4 s
        sim.Step()
        zooms.append(c.cam.zoom)
    assert math.log(goal / zooms[0]) == pytest.approx(math.log(goal / start) * math.exp(-14 / 60))
    assert zooms == sorted(zooms) and zooms[-1] == goal, zooms  # no overshoot
    assert (c.cam.cx, c.cam.cy) == (cx, cy) and c.Velocity() == (0, 0)
    sim.Run(0.1)
    assert not c.Settled()  # the zoom unchanged for 0.15 s
    sim.Run(0.1)
    assert c.Settled()

    # Free: about the cursor, the tile under it kept there every frame; the centre moves meanwhile.
    m.SetFollow(False)
    sim.MoveCursorTo(w.view, 0.2, 0.3)
    x, y = w.Cursor()
    width, height = w.Size()
    under = maths.ScreenToTile(c.cam, width, height, x, y)
    sim.FireScript(w.view, "OnMouseWheel", -1)
    moved = False
    for _ in range(40):
        sim.Step()
        col, row = maths.ScreenToTile(c.cam, width, height, x, y)
        assert abs(col - under[0]) < 1e-9 and abs(row - under[1]) < 1e-9
        moved = moved or c.Velocity() != (0, 0)
    assert moved and c.cam.zoom == goal / 1.3 and c.Velocity() == (0, 0)

    # The + button (ui/Controls.lua): one step, about the view's centre.
    cx, cy, zoom = c.cam.cx, c.cam.cy, c.cam.zoom
    sim.Click(ns.UI.Controls.zoomIn)
    sim.Run(1)
    assert c.cam.zoom == pytest.approx(zoom * 1.3) and (c.cam.cx, c.cam.cy) == pytest.approx((cx, cy))

    # The range: 16..800 px per tile.
    for d, end in ((1, 800), (-1, 16)):
        for _ in range(30):
            m.ZoomStep(d)
        sim.Run(1)
        assert c.cam.zoom == end

    # Reopened after you moved (a flight path, a hearth): the camera catches up with you, at no speed.
    m.SetFollow(True)
    sim.Run(0.5)
    sim.Slash("/mm toggle")
    sim.player.col = sim.player.col + 1.5
    sim.Run(0.5)
    sim.Slash("/mm toggle")
    for _ in range(3):
        sim.Step()
        assert c.Velocity() == (0, 0)
    assert c.cam.cx == ns.Model.you.col
    assert not errors(sim, ns), "\n\n".join(errors(sim, ns))


def test_wheel():
    """Every wheel event is a tick by its sign, stacked onto the target, as the spike's (Core.lua:1422-1441): a lone
    notch x1.3, two in a frame x1.69, a trackpad's 40 events in 0.45 s 40 ticks (to the clamp). M1.8b rationed them
    by time (a bucket of 1 tick refilling 2 a second, 3 a gesture), and a fast scroll did next to nothing: the user's
    play-test of M1 (M1b). The `wheel` cam trace says what the device sent each frame: the events' deltas summed
    (delta), how many (n), s from the event before them (dt)."""
    L, sim, ns = shown()
    c, w = ns.UI.Camera, ns.UI.Window

    def ticks(a, b):
        return math.log(b / a) / math.log(1.3)

    def wheel_traces():
        return [e.d for e in ns.Runtime.TraceCopy().values() if e.k == "cam" and e.d.e == "wheel" and e.d.n]

    start = c.cam.zoom
    sim.Wheel(w.view, 1)
    sim.Run(1)
    assert c.cam.zoom == pytest.approx(start * 1.3)
    assert [(t.delta, t.n) for t in wheel_traces()] == [(1, 1)]

    # Two in a frame, one of them small: a tick each.
    start = c.cam.zoom
    sim.Wheel(w.view, 1)
    sim.Wheel(w.view, 0.25)
    sim.Run(1)
    assert ticks(start, c.cam.zoom) == pytest.approx(2)
    t = wheel_traces()[-1]
    assert (t.delta, t.n, t.dt) == (1.25, 2, 1)

    # A trackpad's flick out: an event a frame, each a tick.
    for _ in range(40):
        sim.Wheel(w.view, -1)
        sim.Step(0.45 / 40)
    sim.Run(1)
    assert c.cam.zoom == 16 and c.Settled()
    assert [(t.delta, t.n, t.dt) for t in wheel_traces()[-40:]] == [(-1, 1, 1)] + [(-1, 1, 0.011)] * 39
    assert not errors(sim, ns), "\n\n".join(errors(sim, ns))


@functools.cache
def wheel_priced():
    """Zooming in and out a few times on the priced clock (n ticks at once, as the M0 gate priced it):
    Runtime's perf (each name's slowest call meanwhile), and how many Focus Model was sent."""
    L, sim, ns = shown()
    m, perf = ns.UI.Motion, ns.Runtime.Perf()[0]
    sends = L.eval("""function(Model)
        local n, focus = { v = 0 }, Model.Focus
        Model.Focus = function(f) n.v = n.v + 1; return focus(f) end
        return n
    end""")(ns.Model)
    sim.Price(True)
    for name in ("map: draw", "map: motion", *LAYERS):
        perf[name].max = 0
    for d, n in ((1, 3), (-1, 6), (1, 2)):
        for _ in range(n):
            m.ZoomStep(d)
        sim.Run(0.5)
    print(f"zooming: map: draw max {perf['map: draw'].max:.2f} ms, map: motion max {perf['map: motion'].max:.3f} ms, "
          f"{sends.v} Focus sent; layouts' slowest frame: "
          + ", ".join(f"{name[5:]} {perf[name].max:.1f} ms" for name in LAYERS))
    return perf, sends.v


def test_zoom_motion_priced():
    """Zooming, Motion's own step stays within a call's budget (2 ms), and Model hears the focus where
    the view rests, not each frame of the chase."""
    perf, sends = wheel_priced()
    assert perf["map: motion"].max <= 2 and sends <= 6


def test_zoom_draw_priced():
    """Zooming keeps the draw step within a call's budget (2 ms) on the priced clock (a canvas's
    SetScale is ~8 us however many regions it holds: /mm bench regions)."""
    perf, _ = wheel_priced()
    assert perf["map: draw"].max <= 2


def test_zoom_layouts_priced():
    """Zooming keeps each layer's layout within a job's resume budget (2x its 4 ms) on the priced clock,
    its swap included (before M1.3, 93 ms the old borders, 25 tiles, 13 rares: each swap showed its whole canvas)."""
    perf, _ = wheel_priced()
    assert all(perf[name].max <= 8 for name in LAYERS), {name: perf[name].max for name in LAYERS}


def test_script_a_priced():
    """Script (a)'s shape on the priced clock (the wheel 16 -> 800 -> 16 twice, flings,
    a follow walk, the big window's pans): a third of its frames move, each running a layout slice (4-5 ms),
    so the session's p95 would be ~2 ms. The budgets by map state (docs/runtime.md): at rest p95 <= 1 ms and
    p99 <= 5 ms, moving p95 <= 5 ms, none over 8."""
    L, sim, ns = shown()
    L.execute("""local sim, ns = ...
        local view, M = ns.UI.Window.view, ns.UI.Motion
        sim.Price(true)
        sim.Run(12) -- past the graces
        local function Wheel(d, n, gap) for _ = 1, n do sim.Wheel(view, d); sim.Run(gap) end end
        local function Drag(dx, dy, frames)
            sim.MoveCursorTo(view)
            sim.buttonsDown.LeftButton = true
            sim.FireScript(view, "OnMouseDown", "LeftButton")
            for _ = 1, frames do sim.cursorX, sim.cursorY = sim.cursorX + dx, sim.cursorY + dy; sim.Step() end
            sim.buttonsDown.LeftButton = nil
            sim.FireScript(view, "OnMouseUp", "LeftButton")
        end
        for _ = 1, 2 do M.SetZoom(16); sim.Run(1); Wheel(1, 30, 0.3); Wheel(-1, 30, 0.3) end
        M.SetZoom(200); sim.Run(1)
        for i = 1, 6 do Drag(i % 2 == 0 and 30 or -30, 10, 20); sim.Run(1.5) end
        M.SetFollow(true); sim.Run(1)
        sim.player.facing, sim.player.speed = 3 * math.pi / 2, 7 -- east
        sim.Run(30)
        sim.player.speed = 0
        sim.Press("M"); sim.Run(1.5)
        M.SetFollow(false)
        for _, z in ipairs({ 100, 200 }) do
            M.SetZoom(z); sim.Run(1)
            for i = 1, 6 do Drag(i % 2 == 0 and 25 or -25, i % 3 == 0 and 15 or -10, 30); sim.Run(1) end
            Wheel(1, 4, 0.4); Wheel(-1, 4, 0.4)
        end
        sim.Press("M"); sim.Run(2)
        sim.Price(false)""", sim, ns)
    fs = ns.Runtime.FrameStats()
    by = {k: v for k, v in fs.byState.items()}
    print(f"script (a), priced: {fs.frames} frames, p95 {fs.p95} p99 {fs.p99} max {fs.max}; "
          + ", ".join(f"{k} {v.frames} p95 {v.p95} p99 {v.p99}" for k, v in sorted(by.items())))
    rest, moving = [by[k] for k in ("small", "big") if k in by], [by[k] for k in ("zoom", "drag") if k in by]
    assert len(rest) == 2 and len(moving) == 2
    assert max(v.p95 for v in rest) <= 1 and max(v.p99 for v in rest) <= 5 and max(v.p95 for v in moving) <= 5
    assert fs.max <= 8 and not errors(sim, ns), errors(sim, ns)


def test_zoom_reset():
    """The reset button (ui/Controls.lua) shows while the zoom is off the default (UI.DefaultZoom(): ui/View.lua),
    and a click flies back to it, after which it hides."""
    L, sim, ns = shown()
    c, ctl = ns.UI.Camera, ns.UI.Controls
    sim.Click(ctl.zoomIn)
    sim.Run(0.1)
    assert ctl.zoomReset.IsShown(ctl.zoomReset)
    sim.Click(ctl.zoomReset)
    sim.Run(2)
    assert abs(c.cam.zoom - ns.UI.DefaultZoom()) <= 1 and not ctl.zoomReset.IsShown(ctl.zoomReset)
    assert not errors(sim, ns), "\n\n".join(errors(sim, ns))


def test_load_default_zoom():
    """Every load starts at the default zoom (ui/View.lua), though the window's saved size rescales the zoom as it's
    applied: held there till Blizzard's zooms are known, so its blips show at once. (No saved zoom here: with one the
    simulator starts a test there, UI.StartAt.)"""
    saved = ("MagicMap2DB = { UI = { _v = 1, shown = true, follow = true, cluster = false,"
             " window = { left = 20, top = 300, w = 360, h = 150 } } }")
    L, sim, ns = boot(saved)
    ns.UI.Motion.SetZoom(200)  # (in the game the saved size lands a frame or two late, rescaling the zoom: as here)
    sim.Run(3)
    UI, mm = ns.UI, ns.Model.minimap
    assert mm.steps and abs(UI.Camera.cam.zoom - UI.DefaultZoom()) < 0.01 and mm.overlaid
    assert not errors(sim, ns), errors(sim, ns)


SMALL = ("MagicMap2DB = { UI = { _v = 1, shown = true, follow = true, cluster = false,"
         " window = { left = 20, top = 300, w = 234, h = 219 } } }")


def test_default_zoom_held():
    """Blizzard's zooms unknown for a while (a zone change's odd radius; a map you aren't on), the default stays the
    one last known (ui/View.lua), so the idle return has nowhere else to fly: the zoom never visits DEFAULTS.zoom."""
    L, sim, ns = boot(SMALL)
    sim.cursorX, sim.cursorY = 5, 5  # (off the map: the idle return waits while it's pointed at)
    sim.Run(6)
    UI, cam = ns.UI, ns.UI.Camera.cam
    home = UI.DefaultZoom()
    assert ns.Model.minimap.steps and abs(cam.zoom - home) < 0.01 and abs(home - 384) > 5

    # A few frames of a radius none of its zooms has (seen a frame on): no steps, the same default, the zoom kept.
    L.execute("SimRadius = C_Minimap.GetViewRadius; C_Minimap.GetViewRadius = function() return 77 end")
    sim.Step()
    for _ in range(3):
        sim.Step()
        assert ns.Model.minimap.steps is None and abs(UI.DefaultZoom() - home) < 0.01
    L.execute("C_Minimap.GetViewRadius = SimRadius")
    for _ in range(360):
        sim.Step()
        assert abs(cam.zoom - home) < 0.01

    # Another continent looked at, left alone: back to you in one flight, at that default (not 384 and on again).
    sim.Slash("/mm map Kalimdor")
    sim.Run(1)
    assert not UI.Camera.follow and ns.Model.minimap.steps is None and abs(UI.DefaultZoom() - home) < 0.01
    sim.Run(4)
    assert UI.Camera.follow and abs(cam.zoom - home) < 0.01
    for _ in range(300):
        sim.Step()
        assert abs(cam.zoom - home) < 0.01
    assert not errors(sim, ns), errors(sim, ns)


def test_big_map_reset():
    """The big map's default is the zoom it opened at: no reset arrow as it opens or shrinks back, one once you zoom
    it, and a click goes back to how it opened (not to a zoom of the small map's)."""
    L, sim, ns = boot(SMALL)
    sim.cursorX, sim.cursorY = 5, 5
    sim.Run(6)
    UI, cam, ctl = ns.UI, ns.UI.Camera.cam, ns.UI.Controls
    small = cam.zoom

    def arrow(frames):
        seen = set()
        for _ in range(frames):
            sim.Step()
            seen.add(bool(ctl.zoomReset.IsShown(ctl.zoomReset)))
        return seen

    UI.BigMap.Toggle()
    assert arrow(60) == {False}
    opened = cam.zoom
    assert opened < small and abs(UI.DefaultZoom() - opened) < 0.01
    sim.Click(ctl.zoomIn)
    assert arrow(40) == {True} and cam.zoom > opened * 1.2
    sim.Click(ctl.zoomReset)
    assert arrow(60) == {False} and abs(cam.zoom - opened) < 0.01
    UI.BigMap.Toggle()
    assert arrow(60) == {False} and abs(cam.zoom - small) < 0.01
    assert not errors(sim, ns), errors(sim, ns)


def test_instance_zoom():
    """In an instance that withholds where you are, Blizzard's own Minimap shows in place of the map, and the zoom is
    its own: going in changes nothing (its zoom the default's, the camera as it was), the wheel walks its six zooms in
    order and stops at each end, on the big map too, a zoom left alone goes back to the default's, and out again the
    map is at the zoom you had."""
    L, sim, ns = boot(SMALL)
    sim.cursorX, sim.cursorY = 5, 5
    sim.Run(6)
    UI, cam, ctl, view = ns.UI, ns.UI.Camera.cam, ns.UI.Controls, ns.UI.Window.view
    zoom, default = cam.zoom, UI.DefaultZoomIndex()[0] - 1
    blizzard = lambda: L.eval("Minimap:GetZoom()")  # noqa: E731
    assert blizzard() == default

    def watch(frames):
        seen = set()
        for _ in range(frames):
            sim.Step()
            seen.add((cam.zoom, blizzard(), bool(ctl.zoomReset.IsShown(ctl.zoomReset))))
        return seen

    def wheel(ticks):
        got = []
        for _ in range(abs(ticks)):
            sim.Wheel(view, 1 if ticks > 0 else -1)
            sim.Run(0.2)
            got.append(blizzard())
        return got

    sim.restricted, sim.indoors, sim.player.inst = True, True, 36  # the Deadmines: its tiles ours, its minimap indoors
    sim.FireEvent("PLAYER_ENTERING_WORLD", False, False)
    assert watch(240) == {(zoom, default, False)} and ns.Model.minimap.instance

    assert wheel(6) == [min(5, default + i) for i in range(1, 7)]
    assert wheel(-7) == [max(0, 4 - i) for i in range(7)]
    assert ctl.zoomReset.IsShown(ctl.zoomReset) and cam.zoom == zoom
    sim.cursorX, sim.cursorY = 5, 5
    sim.Run(4)  # left alone, the cursor off it: the default's again
    assert watch(1) == {(zoom, default, False)}

    UI.BigMap.Toggle()
    sim.Run(1)
    assert wheel(-1) == [default - 1] and wheel(1) == [default]
    UI.BigMap.Toggle()
    sim.Run(1)
    assert blizzard() == default and cam.zoom == zoom

    wheel(-1)
    sim.cursorX, sim.cursorY = 5, 5
    sim.restricted, sim.indoors, sim.player.inst = False, False, 0  # out: the map as you left it
    sim.FireEvent("PLAYER_ENTERING_WORLD", False, False)
    assert {z for z, _, _ in watch(240)} == {zoom} and blizzard() == default
    assert not ctl.zoomReset.IsShown(ctl.zoomReset)
    assert not errors(sim, ns), errors(sim, ns)
