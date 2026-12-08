-- Watch: what goes wrong without an error, noticed as you play and kept with the session (docs/telemetry.md
-- "Without asking"), so nobody has to see it happen and type a command at that moment. Each detector knows what should
-- follow from what, and records when it doesn't: a count every time (Game.Count: the rates two builds are compared
-- by) and, the first time for each signature, a small record of the moment (Game.Odd). In the apply phase: it reads
-- View (the camera, the window, UI's pins at the cursor: View.pins, asked only as the cursor comes to rest or clicks)
-- and the client (the cursor, the mouse buttons, GameTooltip), and acts on nothing.
--   hover: the cursor at rest (REST s) on a pin of ours or another addon's icon, and no tooltip, still none CONFIRM s on
--   click: a click on one that no pin of ours took and that opened or closed nothing we can see
--   zoom:  the map sent the camera to a zoom and back (bounce), twice in a moment (relay), you undid a zoom of its own
--          at once (undone), or the zoom moved with no name (ui/Motion.lua's Named: every zoom says why)
--   blips: Blizzard's blips out of sight for GONE s on one of its own zooms, where they should show
-- And the seconds spent small, big, in an instance, at each of Blizzard's zooms and off them, with the blips shown.

local _, ns = ...
local Game = ns.Game
local Count, Odd = Game.Count, Game.Odd

local REST, CONFIRM = 0.5, 0.3 -- s the cursor is still before a look; then till the second look, where the first saw no tooltip
local SLOP = 2 -- screen units the cursor may move and still be at rest
local CLICK_SLOP, CLICK_TIME = 5, 0.35 -- a click moves less than this, up this soon (ui/Motion.lua's)
local EFFECT = 0.4 -- s after a click before it's judged (a popup's there the same frame; Blizzard's map, the next)
local LISTED = 3 -- of ours and of theirs at the cursor, named in a record
local STILL = 0.5 -- s the zoom stays put before a zoom under way is over
local DRIFT = 0.01 -- of a zoom (log): the zoom this far from where it came to rest, unnamed
local MOVED, SAME = 0.03, 0.02 -- of a zoom (log): one that went somewhere; two zooms the same
local BOUNCE, RELAY, UNDONE = 6, 2, 4 -- s: back within this of arriving; sent on within this of being sent; undone within this
local GONE = 3 -- s the blips stay out of sight before it's odd
local ON_STEP = 0.01 -- of a zoom: on one of Blizzard's
local FRAME = 0.25 -- s: a frame longer than this (a loading screen) counts as this

local function R1(v) return math.floor(v * 10 + 0.5) / 10 end
local function R2(v) return math.floor(v * 100 + 0.5) / 100 end

-- The cursor in the screen's units (View.window.place's), y up. The screen's scale read once a second (it changes
-- with a setting of the client's): not a widget call a frame.
local scale, scaleAt = 1, -1
local function Cursor(now)
	if now - scaleAt >= 1 then scale, scaleAt = UIParent:GetEffectiveScale(), now end
	local x, y = GetCursorPosition()
	return x / scale, y / scale -- /: never 0 (an effective scale is > 0)
end
local function In(p, x, y) return x >= p.left and x <= p.left + p.w and y <= p.top and y >= p.top - p.h end

---------------------------------------------------------------------------
-- What's at the cursor
---------------------------------------------------------------------------

-- Ours and other addons' at the cursor: { ui (View.pins, light), ours, theirs (Game.IconsAt), what = "ours" | "theirs" |
-- "both", sig: the topmost of each ("quests + Questie available") }; nil: none there, or the map hidden. Only where
-- the map has the mouse, or an icon hosted on it does: under anything else (a button of ours over the map, a bag, a
-- window of another addon's) a pin isn't there to hover or click, and `covered` is counted instead.
local function Sample(view, covered)
	local ui = view.pins and view.pins(true)
	if not ui then return nil end
	local ours, theirs = ui.under, Game.IconsAt(ui)
	local o, t = ours[1], theirs[1]
	if not (o or t) then return nil end
	if not ui.mouse then
		local has = false -- (one of theirs there has the mouse)
		for i = 1, #theirs do has = has or theirs[i].mouse end
		if not has then return Count(covered) end
	end
	return { ui = ui, ours = ours, theirs = theirs, what = o and (t and "both" or "ours") or "theirs",
		sig = (o and o.layer or "") .. (o and t and " + " or "") .. (t and t.kind or "") }
end

-- Whose tooltip shows: "ours" (the hovered pin's), "theirs" (a hosted icon's), "other" (a blip's, an area's); nil: none.
local function Tooltip(s)
	if not GameTooltip:IsShown() then return nil end
	local n = GameTooltip:NumLines()
	if not issecretvalue(n) and n == 0 then return nil end -- (shown with no line: nothing to read)
	if s.ui.tip then return "ours" end
	local owner = GameTooltip:GetOwner()
	return owner and Game.IsHosted(owner) and "theirs" or "other"
end

local function Listed(list, word)
	local out = {}
	for i = 1, math.min(#list, LISTED) do out[i] = word(list[i]) end
	if #list > LISTED then out[#out + 1] = "and " .. (#list - LISTED) .. " more" end
	return #out > 0 and table.concat(out, "; ") or nil
end
local function Ours(p) return p.layer .. " " .. (p.name and '"' .. p.name .. '"' or p.key) end
local function Theirs(t) return t.words .. (t.takes and "" or " (doesn't take the mouse)") end

-- The moment, for a record: where on which map at what zoom, ours and theirs there, the one of ours hovered, why
-- ours don't hover (gate), and what has the mouse.
local function Moment(view, s)
	local ui = s.ui
	return { inst = ui.inst, col = R2(ui.col), row = R2(ui.row), zoom = R1(ui.zoom), big = view.window.big or nil,
		ours = Listed(s.ours, Ours), theirs = Listed(s.theirs, Theirs), gate = ui.gate,
		hovered = ui.hovered and ui.hovered.layer .. " " .. ui.hovered.key or nil,
		focus = Game.MouseFocus(ui), combat = InCombatLockdown() or nil }
end

---------------------------------------------------------------------------
-- Zooms
---------------------------------------------------------------------------

-- The map's own zooms (ui/Motion.lua's Named: nobody asked for these), and yours that undo one going the other way.
-- The rest (the window's: big, small, resize, place, load; follow, script, and other: a caller that didn't say, which
-- tools/telemetry.py points out by its count) are neither. MEANT: a pair of its own that goes out and back by design
-- (Path to's framing once you arrive, a small building entered and left, an instance likewise); and nothing is held
-- against Path to's framing coming second (you chose it, and it breathes as you walk).
-- SENT_ON: those that count as a relay coming second (not Path to's end: your arriving, or your stopping it).
local OWN = { idle = true, steps = true, whole = true, back = true, path = true, ["path end"] = true, interior = true,
	unnamed = true }
local UNDO = { wheel = true, button = true }
local MEANT = { ["path then path end"] = true, ["interior then interior"] = true, ["whole then back"] = true }
local SENT_ON = { idle = true, steps = true, whole = true, back = true, interior = true, unnamed = true }

local now = 0 -- GetTime at this apply
local where = { inst = 0, big = false } -- the map shown and whether big, as of the last apply (a record's)
local ep -- the zoom under way: { why, from, at }
local prev -- the one before it, over: { why, from, to (where it came to rest), at, done }
local lastZ, restZ, stillAt, zoomedAt = nil, nil, 0, 0 -- the zoom last frame; where it last came to rest; since when it's still; when it last moved

local function Went(e) return math.abs(math.log(e.to / e.from)) end -- /: never 0 (zooms > 0)

local function Said(sig, a, b)
	local o = Odd("zoom", sig)
	if o then
		o.d = { a = a.why, from = R2(a.from), to = R2(a.to), b = b.why, after = R2(b.to), secs = R1(b.at - a.at),
			inst = where.inst, big = where.big or nil, indoors = Game.Indoors() or nil }
	end
end

-- b over, a the one before it: a zoom of the map's own that went somewhere, then one back to where it left from
-- (bounce), another of its own on its heels (relay), or yours the other way or your reset (undone).
local function Judge(a, b)
	if not (a and OWN[a.why]) or Went(a) < MOVED then return end
	if OWN[b.why] then
		local pair = a.why .. " then " .. b.why
		if Went(b) < MOVED or MEANT[pair] or b.why == "path" then return end
		if b.at - a.done <= BOUNCE and math.abs(math.log(b.to / a.from)) < SAME then -- /: never 0 (zooms > 0)
			Said("bounce: " .. pair, a, b)
		elseif b.why ~= a.why and SENT_ON[b.why] and b.at - a.at <= RELAY then
			Said("relay: " .. pair, a, b)
		end
	elseif b.at - a.done <= UNDONE and (UNDO[b.why] and (b.to > b.from) ~= (a.to > a.from) or b.why == "reset" and a.why ~= "idle") then
		Said("undone: " .. a.why .. " then your " .. b.why, a, b)
	end
end

-- The zoom under way is over, at zoom z.
local function Over(z)
	ep.to, ep.done = z, now
	Judge(prev, ep)
	prev, ep, restZ = ep, nil, z
end

-- A zoom sent (UI's `zoom` trace): counted by why; the same why again is the same one going on, another ends the
-- one under way where the camera is.
Game.OnTrace("zoom", function(d)
	Count("zoom " .. d.why)
	now = GetTime()
	if ep and ep.why == d.why then return end
	if ep then Over(d.from) end
	ep, stillAt = { why = d.why, from = d.from, at = now }, now
end)

-- Each frame: a zoom under way is over once the camera's zoom has stood STILL s; with none under way, the zoom DRIFT
-- from where it rested is one nobody named.
local function Zoom(view)
	local z = view.camera and view.camera.zoom or 0
	if z <= 0 then return end
	if not lastZ then lastZ, restZ = z, z end
	if z ~= lastZ then stillAt, zoomedAt = now, now end
	if ep then
		if now - stillAt >= STILL then Over(z) end
	elseif math.abs(math.log(z / restZ)) > DRIFT then -- /: never 0 (zooms > 0)
		ep = { why = "unnamed", from = restZ, at = now }
		Count("zoom unnamed")
		local o = Odd("zoom", "unnamed")
		if o then o.d = { from = R2(restZ), to = R2(z), inst = view.inst, big = view.window.big or nil, shown = view.window.shown } end
	end
	lastZ = z
end

---------------------------------------------------------------------------
-- The cursor at rest, and clicks
---------------------------------------------------------------------------

local rest = { x = 0, y = 0, at = 0, looked = 0 } -- where the cursor stands since when; looks taken (2: done); sig: the first look's
local press -- a button down on the map: { x, y, at, s (Sample then), taps, popup, world, mods }
local click -- one waiting to be judged: press, at = when it was let go

-- The cursor has stood REST s: what's under it and whose tooltip shows, counted "rest <what>" (and, both there, whose:
-- "rest both: theirs"); none, a second look CONFIRM s on (a tooltip of ours lost is built again in that time), and still
-- none: "rest <what>: no tooltip" and odd. Not judged: a popup open (no tooltip beside it), a blip under the cursor
-- (its tooltip comes first), another addon's icon alone that shows none (no OnEnter, or it doesn't take the mouse).
local function Look(view)
	local s = Sample(view, "rest: under something else")
	rest.looked = 2
	if not s then return end
	if s.ui.popup then return Count("rest: popup") end
	if Game.minimap.blip then return Count("rest: blip") end
	local tip = Tooltip(s)
	if tip then
		Count("rest " .. s.what)
		if s.what == "both" then Count("rest both: " .. tip) end
		return
	end
	if s.what == "theirs" then
		local shows = false
		for _, t in ipairs(s.theirs) do shows = shows or t.takes and t.tip end
		if not shows then return Count("rest: theirs with no tooltip of its own") end
	end
	if rest.sig ~= s.sig then -- (the first look at this: once more, CONFIRM s on, before it's said)
		rest.looked, rest.sig, rest.at = 1, s.sig, now - REST
		return
	end
	Count("rest " .. s.what)
	Count("rest " .. s.what .. ": no tooltip")
	local o = Odd("hover", s.what .. ": " .. s.sig .. (s.ours[1] and s.ui.gate and ", ours gated" or ""))
	if o then o.d = Moment(view, s) end
end

-- A click let go EFFECT s ago: whether a pin of ours took it (View.pins' taps), a popup opened or closed, or
-- Blizzard's map did; none of them: "click <what>: nothing" and odd.
local function Clicked(view)
	local c = click
	click = nil
	local ui = view.pins and view.pins(true)
	if not ui then return end -- (the map hidden since)
	if ui.taps ~= c.taps or ui.popup ~= c.popup or WorldMapFrame:IsShown() ~= c.world then return end
	Count("click " .. c.s.what .. ": nothing")
	local o = Odd("click", c.s.what .. ": " .. c.s.sig .. " (" .. c.button .. ")")
	if o then o.d = Moment(view, c.s) end
end

-- Each frame the map's shown: the cursor's rest and the buttons, polled (a click on another addon's icon is its own:
-- no script of ours hears it). A click: down and up within CLICK_TIME, moved under CLICK_SLOP, on a pin or an icon
-- (what was there as it went down: a popup of ours is up by the time it's let go); with Shift, Ctrl or Alt it's counted
-- and not judged (other addons' icons give those their own meanings).
local function Pointer(view)
	local p = view.window.place
	local x, y = Cursor(now)
	local on = p and In(p, x, y) and not Game.minimap.instance
	local button = IsMouseButtonDown("LeftButton") and "LeftButton" or IsMouseButtonDown("RightButton") and "RightButton" or nil
	if click and now - click.at >= EFFECT then Clicked(view) end
	if press and not button then
		local c = press
		press = nil
		if on and c.s and now - c.at < CLICK_TIME and math.abs(x - c.x) <= CLICK_SLOP and math.abs(y - c.y) <= CLICK_SLOP then
			Count("click " .. c.s.what)
			if c.mods then Count("click " .. c.s.what .. ": modified") else click, c.at = c, now end
		end
	elseif button and not press and on then
		local s = Sample(view, "click: on something else")
		press = { x = x, y = y, at = now, button = button, s = s, taps = s and s.ui.taps, popup = s and s.ui.popup,
			world = WorldMapFrame:IsShown(), mods = IsShiftKeyDown() or IsControlKeyDown() or IsAltKeyDown() }
	end
	-- The rest: begun again by a move, a button, a zoom (other addons' icons are see-through while one moves), off the map.
	if not on or button or math.abs(x - rest.x) > SLOP or math.abs(y - rest.y) > SLOP or now - zoomedAt < REST then
		rest.x, rest.y, rest.at, rest.looked, rest.sig = x, y, now, 0, nil
	elseif rest.looked == 0 and now - rest.at >= REST or rest.looked == 1 and now - rest.at >= REST + CONFIRM then
		Look(view)
	end
end

---------------------------------------------------------------------------
-- Blizzard's blips, and where the time goes
---------------------------------------------------------------------------

local AT = {} -- a zoom's state by its number ("zoom 3": no string made a frame)
for i = 1, 6 do AT[i] = "zoom " .. i end

-- Which of Blizzard's zooms the camera is on (1 widest); nil: off them, or they aren't known.
local function Step(m, z)
	if not (m.engaged and m.stepsOn) then return nil end
	for i = 1, #m.steps do
		if math.abs(m.steps[i] - z) <= m.steps[i] * ON_STEP then return i end
	end
end

-- Out of sight where they should show: the Minimap ours, the small map, you in its middle, no path's line, the
-- camera on one of its zooms and still a second. Said once a stretch, with what the takeover knows of why.
local gone -- since when; false: said for this stretch
local function Blips(view, step)
	local m, here, cam = Game.minimap, view.here, view.camera
	local should = step and not m.instance and not view.pathing and not view.window.big and here and now - zoomedAt >= 1
		and math.abs(here.x - cam.w / 2) < 2 and math.abs(here.y - cam.h / 2) < 2
	if not should or m.overlaid then gone = nil; return end
	if gone == nil then gone = now end
	if not gone or now - gone < GONE then return end
	gone = false
	local r = C_Minimap.GetViewRadius()
	local why = (not r or issecretvalue(r)) and "its radius withheld" or m.oddSince and "a radius none of its zooms has" or "no reason known"
	local o = Odd("blips", "hidden on zoom " .. step .. (Game.Indoors() and ", indoors" or "") .. ": " .. why)
	if o then
		o.d = { inst = view.inst, zoom = R2(cam.zoom), step = step, blizzard = m.zoom, odd = m.odd and R1(m.odd) or nil,
			radius = r and not issecretvalue(r) and R1(r) or nil, need = m.need and R1(m.need) or nil, room = m.room and R1(m.room) or nil,
			combat = InCombatLockdown() or nil }
	end
end

-- Seconds in a state, counted whole ("secs <state>"): the rest waits for the next.
local part = {} -- state -> the fraction of a second not yet counted
local function Spend(state, dt)
	local v = (part[state] or 0) + dt
	if v >= 1 then
		Count("secs " .. state, math.floor(v))
		v = v - math.floor(v)
	end
	part[state] = v
end

local last -- GetTime at the last apply
Game.Apply("watch", function(view)
	now = GetTime()
	local dt = math.min(now - (last or now), FRAME)
	last = now
	local w = view.window
	where.inst, where.big = view.inst, w.big
	Zoom(view)
	if not w.shown then
		press, click, gone, rest.looked = nil, nil, nil, 2
		return Spend("hidden", dt)
	end
	Pointer(view)
	local m = Game.minimap
	if w.big then return Spend("big", dt) end
	if m.instance then return Spend("instance", dt) end
	Spend("small", dt)
	if not (m.engaged and m.stepsOn) then return end
	local step = Step(m, view.camera.zoom)
	Spend(step and AT[step] or "zoom off Blizzard's", dt)
	if m.overlaid then Spend("blips shown", dt) end
	Blips(view, step)
end)
