-- Telemetry (docs/telemetry.md): sessions, errors with stacks, and marks
-- (state + Runtime's trace ring + the motion ring + the allocation since the
-- last mark) in MagicMap2DB.telemetry,
-- written to disk on /reload or logout for tools/telemetry.py.
-- Errors come from Runtime.onError (every Wrap) and the global error handler
-- (anything else whose stack is in our folder). An error's first occurrence
-- in a session traces "error" and takes an "error" mark; a taint's
-- (ADDON_ACTION_BLOCKED/FORBIDDEN naming us) traces "taint" and takes a "taint" mark.
-- Each session's perf (Runtime.FrameStats, errors, load: docs/runtime.md) is written at logout and
-- with each mark, with the bench (game/Bench.lua) if one ran; our memory after a full collect with it
-- only once /mm telemetry memory on asked (a collect is a hitch: off unless asked). Every trace passes here too (Runtime.onTrace): the
-- kinds that must stay empty are kept past the ring, layouts and swaps counted.
-- And what nobody asked for (docs/telemetry.md "Without asking"): each session's journal (the low-rate events: zones,
-- the map shown, commands, settings, zooms sent by the map itself), its counts (Game.Count) and its odds (Game.Odd: a
-- detector's first hits by signature, small; game/Watch.lua's), so a behaviour gone wrong is on disk at the next
-- logout without a command typed while it happened.

local ADDON, ns = ...
local Game, Runtime = ns.Game, ns.Runtime

local SESSIONS, ERRORS, MARKS, ZONES, KEPT = 10, 50, 64, 30, 50 -- (MARKS: a script's ~30 marks and shots, twice; tools/telemetry.py's)
local MSG, STACK = 300, 2000 -- chars kept
local MOTION = 120 -- frames of camera and you in each mark
local LOAD_KB_AT = 10 -- s after login: past its grace (5 s, game/Game.lua) and the world streaming in (memory on)
local KEEP = { taint = true, art = true } -- trace kinds kept for the session (each a bug)
-- The journal: the trace kinds a session keeps the last JOURNAL of (a few a minute at most: what you did and where,
-- around whatever went wrong). A zoom you asked for (QUIET) isn't one: the wheel's are many, and counted.
local JOURNAL = 200
local NOTED = { login = true, zone = true, enter = true, map = true, minimap = true, position = true, saved = true,
	mark = true, shot = true, error = true, taint = true, command = true, setting = true, big = true, zoom = true, odd = true }
local QUIET = { wheel = true, button = true }
local ODDS, ODDS_KIND = 24, 8 -- odds a session keeps the details of: in all, of one kind (the rest only counted)
local STATS = { layout = true, swap = true } -- counted per layer (or why): n and each number's max
local OURS = "AddOns[/\\]" .. ADDON .. "[/\\]"

local version = C_AddOns.GetAddOnMetadata(ADDON, "Version")
local db, session
local errors, loginAt = 0, nil -- this session's errors; GetTime() at login
local pending = {} -- errors before SavedVariables load
local seen = {} -- error keys this session
local kbLoad, kbOut -- our KB after a full collect: past the login grace, at logout (memory on; else none)

local function R(v, n) return v and math.floor(v * n + 0.5) / n end -- /: never 0 (n: a literal at each call)
local NONE = {}
local boot = Runtime.boot
local function Ms() return R(debugprofilestop() - (boot.login and boot.login.t or boot.t0), 10) end -- as Trace's
local function Secs() return R(Ms() / 1000, 10) end -- s since login: a journal entry's and an odd's `t`

-- session.counts[name]: how often, or how many seconds (game/Watch.lua's names: docs/telemetry.md "Counts"). Nothing
-- before the saved part is loaded.
function Game.Count(name, n)
	if not session then return end
	local c = session.counts
	c[name] = (c[name] or 0) + (n or 1)
end

-- A detector's hit: counted ("odd <kind>"), and the first of each signature a session kept in session.odd as
-- { k = kind, sig, n, t, last, f, d }: returned for the caller to give its details (`d`: a flat table, small), nil for
-- one seen before (its n and last moved) or past what a session keeps (ODDS, ODDS_KIND of a kind).
local odds, oddKinds = {}, {} -- this session's: by kind and signature; how many of each kind
function Game.Odd(kind, sig)
	if not session then return nil end
	Game.Count("odd " .. kind)
	local key = kind .. ": " .. sig
	local o = odds[key]
	if o then
		o.n, o.last = o.n + 1, Secs()
		return nil
	end
	if #session.odd >= ODDS or (oddKinds[kind] or 0) >= ODDS_KIND then return nil end
	oddKinds[kind] = (oddKinds[kind] or 0) + 1
	o = { k = kind, sig = sig, n = 1, t = Secs(), f = Runtime.frames }
	odds[key] = o
	session.odd[#session.odd + 1] = o
	Runtime.Trace("odd", key)
	return o
end

-- fn(d) for each trace of a kind as it's traced (game/Watch.lua: the zooms UI names), wrapped apart: one failing
-- doesn't stop what the session keeps.
local heard = {} -- kind -> its functions
function Game.OnTrace(kind, fn)
	heard[kind] = heard[kind] or {}
	table.insert(heard[kind], Runtime.Wrap("telemetry: heard " .. kind, fn, false))
end

local function Copy(v)
	if type(v) ~= "table" then return v end
	local t = {}
	for k, x in pairs(v) do t[k] = Copy(x) end
	return t
end

-- View as Game's apply step last read it (types/view.lua: Game reads View only there): the
-- motion ring's camera, shot stamps, and marks' diag (called only for a mark, ADR 0003; wrapped:
-- an error marking an error is reported, not the reporter switched off).
local applied = { inst = 0, big = false }
local Diag = Runtime.Wrap("telemetry: diag", function() return applied.diag() end, false)

local function State()
	local you = Game.obs.you
	local diag = applied.diag and Diag() or {}
	local map, layers = diag.map, diag.layers
	return {
		you = { inst = you.inst, col = you.col, row = you.row, facing = you.facing },
		zone = GetZoneText(), subzone = GetSubZoneText(), map = map, layers = layers,
	}
end

-- Our memory alone, garbage collected first (else ~a third is garbage: docs/runtime.md). Slow: the collect
-- walks every addon's heap and Blizzard's UI, a frame of 100-200 ms in the client. So only when asked
-- (db.memory: /mm telemetry memory on): a hitch 10 s after every login is not a price to play at.
local function OurKB()
	collectgarbage("collect")
	UpdateAddOnMemoryUsage()
	return math.floor(GetAddOnMemoryUsage(ADDON))
end

-- session.perf: Runtime.FrameStats() (alloc, gaps, ledger, byState with it) plus errors, errors an
-- hour, load ms, our KB at load and logout (memory on); session.bench[build]: the last /mm bench.
local function Perf()
	local p = Runtime.FrameStats()
	local hours = math.max((GetTime() - (loginAt or 0)) / 3600, 1 / 60) -- at least a minute
	local perHour = errors / hours -- /: never 0 (hours: at least a minute)
	p.errors, p.errorsPerHour, p.loadMs = errors, math.floor(perHour * 10 + 0.5) / 10, session.boot.loadMs
	p.ourKBLoad, p.ourKB = kbLoad, kbOut
	session.perf, session.frames = p, Runtime.frames
	local bench = Game.Bench.result
	if bench then session.bench[bench.build] = Copy(bench) end
end

-- The motion ring: the camera (View.camera) and you each frame, in preallocated slots (no garbage).
local motion, at = {}, 0
for i = 1, MOTION do motion[i] = {} end

local function Motion() -- oldest first
	local out = {}
	for i = 1, MOTION do
		local m = motion[(at + i - 1) % MOTION + 1]
		if m.f then
			out[#out + 1] = { f = m.f, ms = m.ms, cx = R(m.cx, 1e4), cy = R(m.cy, 1e4), zoom = R(m.zoom, 100),
				px = R(m.px, 1e4), py = R(m.py, 1e4), w = R(m.w, 10), h = R(m.h, 10) }
		end
	end
	return out
end

-- Lua allocation since this session's last mark (outside graces): KB/s in all and the 5 names making most,
-- so two marks around a stretch read it alone; session.perf's alloc is the whole session's.
local since = { kb = 0, secs = 0, names = {} } -- FrameStats' kb, kbSecs and Perf's kb by name at the last mark
local function Alloc(p)
	local secs, top, names = p.kbSecs - since.secs, {}, {}
	for name, e in pairs(Runtime.Perf()) do
		local kb = e.kb - (since.names[name] or 0)
		if kb > 0 and secs > 0 then top[#top + 1] = { name = name, kbPerSec = R(kb / secs, 100) } end -- /: never 0 (secs > 0: checked)
		names[name] = e.kb
	end
	table.sort(top, function(a, b) return a.kbPerSec > b.kbPerSec end)
	for i = #top, 6, -1 do top[i] = nil end
	local out = { secs = R(secs, 10), kbPerSec = secs > 0 and R((p.kb - since.kb) / secs, 10) or nil, top = top } -- /: never 0 (secs > 0: checked)
	since = { kb = p.kb, secs = p.kbSecs, names = names }
	return out
end

local function Mark(kind, note, stamp, shot, more)
	Perf()
	local marks, state = db.marks, State()
	for k, v in pairs(more or NONE) do state[k] = v end
	marks[#marks + 1] = {
		kind = kind, note = note, t = time(), stamp = stamp, session = session.id, version = version,
		frame = Runtime.frames, state = state, trace = Runtime.TraceCopy(), motion = Motion(), shot = shot,
		alloc = Alloc(session.perf),
	}
	if #marks > MARKS then table.remove(marks, 1) end
end
-- A mark with a report of another part's in its state (/mm pins: state.pins, game/AddonPins.lua).
function Game.Mark(note, more)
	Runtime.Trace("mark", note)
	Mark("mark", note, nil, nil, more)
end

local function Record(name, msg, stack)
	msg = tostring(msg)
	if not db then pending[#pending + 1] = { name, msg, stack }; return end
	errors = errors + 1
	local key = name .. ": " .. msg:match("^[^\n]*"):sub(1, MSG)
	local kept, t = db.errors, time()
	local e = kept[key]
	if not e then
		local n, oldest = 0, nil
		for k, o in pairs(kept) do
			n = n + 1
			if not oldest or (o.last or 0) < (kept[oldest].last or 0) then oldest = k end
		end
		if n >= ERRORS then kept[oldest] = nil end
		e = { name = name, msg = msg:sub(1, MSG), count = 0, first = t }
		kept[key] = e
	end
	e.count, e.last = e.count + 1, t
	if seen[key] then return end
	seen[key] = true
	e.stack, e.version, e.session = stack and stack:sub(1, STACK), version, session.id
	Runtime.Trace("error", key)
	Mark("error", key)
end

Runtime.onError = Record

-- Everything else's errors: ours (by stack) recorded; never re-entered (an error while
-- recording one is dropped), and the previous handler always runs.
local previous, inHandler = geterrorhandler(), false
seterrorhandler(function(msg, ...)
	if not inHandler then
		inHandler = true
		local stack = debugstack(2)
		if (tostring(msg) .. stack):find(OURS) then pcall(Record, "lua", msg, stack) end
		inHandler = false
	end
	return previous(msg, ...)
end)

-- Every trace passes here too (Runtime.onTrace, after the ring has it): KEEP kinds go to
-- session.kept (the ring forgets them), STATS kinds to session.stats["<kind> <layer or why>"] =
-- { n, <field> = max |value| }, a swap's `lag` being frames since its layer's last layout end.
local ends = {} -- [layer] = Runtime.frames at its last layout end
local Keep = Runtime.Wrap("telemetry: trace", function(kind, d)
	if KEEP[kind] then
		local kept = session.kept
		if #kept < KEPT then kept[#kept + 1] = { f = Runtime.frames, ms = Ms(), k = kind, d = d } end
	end
	if NOTED[kind] and not (kind == "zoom" and QUIET[d.why]) then
		local j = session.journal
		local last = j[#j]
		-- (a slider dragged sets its key at every notch: the journal keeps where it ended; a zoom the map keeps sending
		-- for the same reason, Path to's framing as you walk, is one entry: where it began, where it is now, how many)
		if kind == "setting" and last and last.k == kind and last.d.key == d.key then
			last.t, last.d = Secs(), d
		elseif kind == "zoom" and last and last.k == kind and last.d.why == d.why then
			last.d = { why = d.why, from = last.d.from, to = d.to, n = (last.d.n or 1) + 1 }
		else
			if #j >= JOURNAL then table.remove(j, 1) end
			j[#j + 1] = { t = Secs(), k = kind, d = d }
			session.journaled = session.journaled + 1
		end
	end
	for _, fn in ipairs(heard[kind] or NONE) do fn(d) end
	if not (STATS[kind] and type(d) == "table") or (kind == "layout" and d.e ~= "end") then return end
	local by = d.layer or d.why
	local key = by and kind .. " " .. by or kind
	local s = session.stats[key]
	if not s then s = { n = 0 }; session.stats[key] = s end
	s.n = s.n + 1
	for k, v in pairs(d) do
		if type(v) == "number" and not (s[k] and s[k] >= math.abs(v)) then s[k] = math.abs(v) end -- (a 0 is kept: recorded)
	end
	if kind == "layout" then ends[d.layer] = Runtime.frames end
	if kind == "swap" and ends[d.layer] then s.lag = math.max(s.lag or 0, Runtime.frames - ends[d.layer]) end
end, false)

Game.Load("telemetry", function(saved)
	local last = saved.sessions[#saved.sessions]
	local v, build = GetBuildInfo()
	session = {
		id = (tonumber(type(last) == "table" and last.id) or 0) + 1, version = version, build = v .. "." .. build,
		started = time(), boot = { loadMs = boot.loaded.t - boot.t0, loadKB = boot.loaded.mem - boot.mem0 }, frames = 0,
		zones = {}, kept = {}, stats = {}, bench = {},
		journal = {}, journaled = 0, counts = {}, odd = {},
	}
	db = saved
	db.sessions[#db.sessions + 1] = session
	if #db.sessions > SESSIONS then table.remove(db.sessions, 1) end
	Runtime.onTrace = Keep -- (from here: the session holds what it keeps)
	for _, p in ipairs(pending) do Record(p[1], p[2], p[3]) end
	pending = nil
end, { version = 1, defaults = { sessions = {}, errors = {}, marks = {}, memory = false } })

local function Zone()
	local zone, zones = GetZoneText(), session.zones
	Runtime.Trace("zone", zone)
	if zones[#zones] ~= zone and #zones < ZONES then zones[#zones + 1] = zone end
end

local loadAt -- GetTime() to read ourKBLoad at
Runtime.On("PLAYER_LOGIN", "telemetry.login", function()
	session.boot.loginMs = boot.login.t - boot.t0
	loginAt, loadAt = GetTime(), GetTime() + LOAD_KB_AT
	Runtime.Trace("login", version)
	Zone()
end)
Runtime.On("ZONE_CHANGED_NEW_AREA", "telemetry.zone", Zone)
Runtime.On("PLAYER_LOGOUT", "telemetry.logout", function() -- also /reload
	if db.memory then kbOut = OurKB() end
	Perf()
end)

-- Each frame, from View (Game.Apply): what shots stamp and the motion ring (View.camera is
-- OPEN: none, no row); once, with memory on, ourKBLoad, its full collect in a grace ("gc": not an overrun).
Game.Apply("telemetry", function(view)
	local cam, place, you = view.camera, view.window.place, Game.obs.you
	local c, p = cam or NONE, place or NONE
	applied.inst, applied.big, applied.diag, applied.left, applied.top = view.inst, view.window.big, view.diag, p.left, p.top
	applied.cx, applied.cy, applied.zoom, applied.w, applied.h = c.cx, c.cy, c.zoom, c.w, c.h
	if cam then
		at = at % MOTION + 1
		local m = motion[at]
		m.f, m.ms, m.cx, m.cy, m.zoom, m.w, m.h = Runtime.frames, Ms(), cam.cx, cam.cy, cam.zoom, cam.w, cam.h
		m.px, m.py = you.col, you.row
	end
	if loadAt and GetTime() >= loadAt then
		loadAt = nil
		if db.memory then
			Runtime.Grace("gc", 0.1)
			kbLoad = OurKB()
		end
	end
end)

-- Taint: the client blocked a protected call and blamed us. The first per function takes a mark.
local tainted = {}
local function Taint(event, addon, fn)
	if addon ~= ADDON then return end
	local d = { e = event == "ADDON_ACTION_BLOCKED" and "blocked" or "forbidden", fn = tostring(fn) }
	Runtime.Trace("taint", d)
	if tainted[d.fn] then return end
	tainted[d.fn] = true
	Mark("taint", d.e .. " " .. d.fn)
end
Runtime.On("ADDON_ACTION_BLOCKED", "telemetry.taint", Taint)
Runtime.On("ADDON_ACTION_FORBIDDEN", "telemetry.taint", Taint)

-- Shots: stamped when asked (what the screenshot shows), marked on SCREENSHOT_SUCCEEDED;
-- stamp as in WoWScrnShot_<stamp>.jpg. Chat answers by id, after the picture: on the client's
-- SCREENSHOT_SUCCEEDED or _FAILED (Forever's Blizzard_ActionStatus shows both), or when neither
-- came in ANSWER_S (none taken).
local ANSWER_S = 5
local shot -- the pending /mm shot: { id, note, at = its stamp, wait = its timer }

local function Answer(said)
	Runtime.Cancel(shot.wait)
	Game.Print("shot " .. shot.id .. ": " .. said)
	shot = nil
end

Runtime.On("SCREENSHOT_SUCCEEDED", "telemetry.shot", function()
	if not shot then return end -- not ours (Print Screen)
	local stamp = date("%m%d%y_%H%M%S")
	Runtime.Trace("shot", shot.note)
	Mark("shot", shot.note, stamp, shot.at)
	Answer("WoWScrnShot_" .. stamp .. ", marked")
end)
Runtime.On("SCREENSHOT_FAILED", "telemetry.shot failed", function()
	if not shot then return end
	Runtime.Trace("shot", "failed " .. shot.note)
	Answer("the client took no screenshot (no mark)")
end)

Game.Slash("mark", "<note>: save state and the recent trace (written on /reload)", function(note)
	note = note ~= "" and note or nil
	Runtime.Trace("mark", note)
	Mark("mark", note)
	Game.Print("marked")
end)

Game.Slash("shot", "<id> [note]: a screenshot, and a mark matched to it (tools/telemetry.py pairs them)", function(note)
	local id = note:match("^%S+")
	if not id then return Game.Print("shot: the id first, e.g. /mm shot small-home") end
	if shot then return Game.Print("shot " .. id .. ": not taken, " .. shot.id .. "'s still waiting on the client") end
	local a = applied
	shot = { id = id, note = note, at = { inst = a.inst, cx = R(a.cx, 1e4), cy = R(a.cy, 1e4), zoom = R(a.zoom, 100),
		w = R(a.w, 10), h = R(a.h, 10), left = a.left, top = a.top, big = a.big,
		uiScale = R(UIParent:GetEffectiveScale(), 1e3), screenW = R(UIParent:GetWidth(), 10),
		screenH = R(UIParent:GetHeight(), 10) } }
	shot.wait = Runtime.After(ANSWER_S, "telemetry.shot unanswered", function()
		Runtime.Trace("shot", "failed " .. shot.note)
		Answer("the client took no screenshot (no answer, no mark)")
	end)
	Screenshot()
end)

Game.Slash("telemetry", "counts of sessions, errors and marks kept; telemetry clear", function(args)
	if args == "clear" then
		wipe(db.errors)
		wipe(db.marks)
		wipe(db.sessions)
		db.sessions[1] = session
		wipe(seen)
		errors = 0
	end
	local n = 0
	for _ in pairs(db.errors) do n = n + 1 end
	Game.Print(string.format("session %d (%s): %d sessions, %d errors, %d marks, %d traced; /reload to write them",
		session.id, tostring(version), #db.sessions, n, #db.marks, #Runtime.TraceCopy()))
end)

-- Our memory after a full collect, in each session's perf (ourKBLoad, ourKB): read 10 s after login and at
-- logout, each a hitch, so off until switched on here; kept across sessions.
Game.Slash("telemetry memory", "[on|off]: record our memory after a full collection, 10 s after each login and at logout"
	.. " (a hitch each time; off by default)", function(args)
	if args == "on" or args == "off" then db.memory = args == "on" end
	Game.Print("telemetry memory: " .. (db.memory and "on (a full collection 10 s after each login and at logout; /mm telemetry memory off)"
		or "off (/mm telemetry memory on: a hitch 10 s after each login)"))
end)
