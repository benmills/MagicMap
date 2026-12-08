# Telemetry

The addon can't reach the network, but WoW writes SavedVariables to disk on
`/reload` and logout, and this machine can read them (and the client's `Logs/`
and `Screenshots/`). So the loop is: play, `/reload`, run `tools/telemetry.py`.

## In game

- **Version stamp**: `tools/install.py` writes the build's version, the checkout's
  `git describe --always --dirty` and a digest of the files it installs (the gitignored
  QuestieDB-derived Data among them, which git can't see), e.g. `7aa8b30-dirty.55aad87`, into
  the installed TOC's `## Version:` and `## X-Stamped:` (`tools/package.sh`: the ref's describe).
  Every record carries `## Version` (`GetAddOnMetadata(ADDON, "Version")`); the validation log
  is one `## X-Stamped` build's, a TOC without it (a symlink to a checkout) "unstamped".
- **Errors**: everything `Runtime.Wrap` catches, and anything else the global
  error handler sees from our files, is kept with its stack.
- **Flight recorder**: `Runtime.Trace(kind, detail)` appends to an in-memory ring
  of the last 300 events. It's only persisted inside a mark, except the kinds that
  must stay empty (`taint`, `art`, `sensor`), which the session keeps, and the
  layout, swap and sweep events, which the session counts.
- **Motion ring**: the camera (`View.camera`) and your position, every frame, in
  120 preallocated slots (no garbage). Persisted inside a mark.
- **Marks**: a snapshot of state plus the recorder's ring and the motion ring, taken
  on an error's first occurrence, a taint's first occurrence per function,
  `/mm mark <note>`, and `/mm shot <id> [note]` (which also takes a screenshot).
- **Memory**: ours alone after a full `collectgarbage("collect")`, read twice: 10 s
  after login (past its 5 s grace) and at logout, but only once `/mm telemetry memory on`
  asked (`MagicMap2DB.telemetry.memory`, kept across sessions; `/mm telemetry memory off`):
  a full collect is a hitch of 100-200 ms, so it's off by default and `ourKBLoad`, `ourKB`
  are then absent. The collect's frame is graced (`gc`), so it's never an overrun.
- **Taint**: ADDON_ACTION_BLOCKED / ADDON_ACTION_FORBIDDEN naming our addon.
- **Without asking** (below): each session's journal, counts and odds, kept as you play.

## Without asking

Errors, taints and frame cost were always recorded as they happened. A pin that won't hover or a zoom that
wanders raised no error, so it was on disk only if someone saw it, typed `/mm mark` or `/mm pins` at that moment and
reloaded. Now the addon knows what should follow from what and records when it doesn't (game/Watch.lua), with what
was going on around it, in the session; logging out or `/reload` writes it. Nothing leaves the machine: an addon
can't reach the network, and the file is read here by `tools/telemetry.py`.

- **Journal** (`session.journal`): the low-rate events, the last 200: login, zones, loading screens, the map shown
  or hidden, the big map opened or closed, the Minimap taken or released, each `/mm` command typed (its first 60
  characters), each setting changed (a slider dragged is one entry: where it ended), each zoom the map was sent to
  but the wheel's and the buttons' (those are counted), errors, taints, marks, shots and odds. `session.journaled`
  counts every entry made, so the reader says how many rolled off.
- **Counts** (`session.counts`): by name, how often or how many seconds (below). Two builds are compared by their
  rates: no tooltip on 3 of 41 rests, nothing came of 2 of 12 clicks.
- **Odds** (`session.odd`): a detector's hit. Every hit is counted (`odd <kind>`); the first of each signature a
  session keeps the moment of, small (a few hundred bytes, not a mark's 300 events): 24 a session, 8 of a kind.
  `n` counts its repeats. Each is a `odd` trace too, so it's in the journal and in any mark's ring.

The detectors (`k`, and what `sig` says):

| k | when | sig | d |
|---|---|---|---|
| `hover` | the cursor stood 0.5 s on a pin of ours or another addon's icon and no tooltip showed, still none 0.3 s on (a tooltip of ours lost to another addon is built again in that time) | `<what>: <ours' layer> + <theirs' addon and kind>`, `, ours gated` where ours couldn't hover | the moment: `inst, col, row, zoom, big`, `ours` and `theirs` there (three of each), `hovered`, `gate` (why ours don't hover), `focus` (what has the mouse), `combat` |
| `click` | a click (down and up within 0.35 s, moved under 5 px, no modifier) on one, that no pin of ours took and that opened or closed no popup and didn't open Blizzard's map | `<what>: <...> (<button>)` | the moment, as `hover`'s |
| `zoom` | `bounce: <a> then <b>`: the map sent the camera to a zoom and, within 6 s of arriving, back where it left from. `relay: <a> then <b>`: sent somewhere, and somewhere else within 2 s. `undone: <a> then your <b>`: one of the map's own, and within 4 s your wheel or button the other way, or your reset. `unnamed`: the zoom moved 1% from where it rested and nothing said why | as named | `a, from, to` (the first zoom), `b, after` (the second, and where that ended), `secs`, `inst, big, indoors`; `unnamed`: `from, to, inst, big, shown` |
| `blips` | Blizzard's blips out of sight 3 s where they should show: the small map, you in its middle, no path's line, the camera on one of Blizzard's zooms and still a second | `hidden on zoom <n>[, indoors]: <why>` (its radius withheld, a radius none of its zooms has, no reason known) | `inst, zoom, step, blizzard` (its zoom), `radius, odd, need, room, combat` |

`<what>` is `ours`, `theirs` or `both`: what was at the cursor. A pin is at the cursor only where the map has the
mouse, or an icon hosted on it does: under anything else (a button of ours over the map, a bag, another addon's
window) nothing is judged (`rest: under something else`, `click: on something else`). Zooms are judged by why they
were sent (ui/Motion.lua's `Named`, the `zoom` trace): only the map's own (`idle`, `steps`, `whole`, `back`,
`path`, `path end`, `interior`, `unnamed`) can bounce, relay or be undone; out and back by design isn't odd (a
small building entered and left, an instance likewise, Path to's framing as you walk and once you arrive).

Counts (`session.counts`):

| name | what |
|---|---|
| `rest ours`, `rest theirs`, `rest both` | times the cursor came to rest on one and was judged; `rest <what>: no tooltip` those with none; `rest both: ours`, `: theirs`, `: other` whose tooltip showed with both there |
| `rest: popup`, `rest: blip`, `rest: under something else`, `rest: theirs with no tooltip of its own` | rests not judged: a popup open, a blip's tooltip first, the mouse with another frame, an addon's icon that shows none |
| `click ours`, `click theirs`, `click both` | clicks on one; `click <what>: nothing` those nothing came of; `click <what>: modified` with Shift, Ctrl or Alt (not judged); `click: on something else` on a frame over the map |
| `zoom <why>` | zooms sent, by why (`wheel` and `button`: one a burst of ticks half a second apart) |
| `secs small`, `secs big`, `secs instance`, `secs hidden` | seconds the map was each; and of small, with Blizzard's zooms known: `secs zoom <1..6>` on each, `secs zoom off Blizzard's` between or past them, `secs blips shown` |
| `odd <kind>` | every hit of a detector |

What a session's journal, counts and odds can hold of you: where you were on which map, zone names, the names of
quests, places and other addons' icons at the cursor, the commands typed and settings changed. No character or
realm name, no chat.

## SavedVariables: `MagicMap2DB.telemetry`

```lua
telemetry = {
  sessions = {          -- newest last, last 10 kept
    { id = 1, version = "7aa8b30-dirty", build = "1.60.1.70374", started = <time()>,
      boot = { loadMs, loadKB, loginMs }, frames = <n>, zones = { "Elwynn Forest", ... }, -- zones: first 30
      perf = { frames, p50, p95, p99, max, overruns,  -- our cost a frame (ms), outside graces
               grace = { login, loading, map, gc, bench }, -- slowest frame (ms) in each grace (a frame: the newest's)
               graceTop = { [grace] = { top, topMs } },  -- that frame's slowest call (the first open's owner)
               slow = { { name, n, max }, ... },      -- the 5 calls with most overruns
               slowGc = { { name, n }, ... },         -- the 5 most over budget while the collector freed more than they made (its step: not gated)
               kbMin, kbMax,                          -- Lua KB: all addons' heap (sampled)
               kbPerSec, kbFrameP95, kbFrameMax, kbFrames, -- allocation outside graces (docs/runtime.md)
               ourKBLoad, ourKB,                      -- ours, after a full collect: 10 s after login, at logout (memory on: else absent)
               alloc = { { name, kbPerSec, kbMax, calls }, ... },  -- top 5 allocators (KB/s; kbMax: one call's most)
               gaps = { { job, ms, n, stack }, ... }, -- a job ran longer than its budget between Yields: longest, how often, first stack
               ledger = { { frame, ms, top, topMs, events = { <events> } }, ... }, -- worst 5 frames outside graces, ±10 events
               byState = { [state] = { frames, p50, p95, p99, max, -- by map state: closed small big zoom drag
                                       kb, kbSecs, kbPerSec,       -- its allocation, as the session's
                                       client = { p50, p95, p99, max } } }, -- the client's whole frame (ms between OnUpdates)
               errors, errorsPerHour, loadMs },       -- written at logout (and /reload) and with each mark
      kept = { <events> },  -- taint, art and sensor events, the first 50 (each one a bug)
      journal = { { t = <s since login>, k = kind, d = detail }, ... }, -- the low-rate events, the last 200 ("Without asking")
      journaled = <n>,      -- journal entries made in all
      counts = { ["<name>"] = <n> },  -- how often, or how many seconds ("Without asking": Counts)
      odd = { { k = kind, sig, n, t = <s since login>, last, f = frame, d = { ... } }, ... }, -- detectors' first hits by signature, 24 kept
      stats = { ["<kind> <layer or why>"] = { n, <field> = max |value|, lag } }, -- layout ends, swaps, blips sweeps, sensor restarts
      bench = { [build] = { build, t, ops = { [op] = { n, ms, us } } } },  -- /mm bench regions (game/Bench.lua)
    },
  },
  memory = false,       -- /mm telemetry memory on: sessions read ourKBLoad and ourKB (a full collect each)
  _v = 1,               -- Game.Load's version stamp (docs/runtime.md "Saved data")
  errors = {            -- by key (name .. ": " .. first line), 50 kept (least recent dropped)
    [key] = { name, msg, stack, count, first = <time()>, last = <time()>, version, session },
  },
  marks = {             -- newest last, 64 kept (MARKS; tools/telemetry.py says when it's full)
    { kind = "error" | "taint" | "sensor" | "mark" | "shot", note, t = <time()>, stamp = "MMDDYY_HHMMSS",
      session, version, frame, state = { ... }, trace = { <events> },
      motion = { { f, ms, cx, cy, zoom, px, py, w, h }, ... }, -- the last 120 frames, oldest first
      alloc = { secs, kbPerSec, top = { { name, kbPerSec }, ... } }, -- Lua allocation since this session's last
                            -- mark, outside graces (5 names): two marks around a storm read it alone (b11)
      shot = { inst, cx, cy, zoom, w, h, left, top, big, uiScale, screenW, screenH } }, -- shot marks only
  },
}
```

- **Event**: `{ f = frame, ms = <ms since login>, k = kind, d = detail }`. `d` is a
  short string or a flat table of numbers and strings.
- **State** (Game assembles it; `map` and `layers` from UI's `View.diag()`): `you = { inst, col, row, facing }`, `zone`,
  `subzone`, `map = { shown, inst, cx, cy, zoom, follow, w, h }`, and
  `layers = { { name, busy, zoom, region = { c0, r0, c1, r1 } }, ... }` (the shown
  layout's; `zoom`/`region` nil before the first). A `/mm pins` mark (note `pins`) adds `pins`: what it said in chat
  (`said`, its lines), where the cursor was (`inst, col, row, zoom`), what had the mouse (`focus`) and why our pins
  didn't hover (`gate`; nil: they did), ours and other addons' icons at the cursor (`ours`, `theirs`: a line each),
  and of ours in view (`seen`; `borrowed`: other addons' icons there) how many had their centre under another of ours
  (`own`), touched an addon's icon (`touch`) or had their centre under one (`under`).
- **Motion**: one row a frame, sampled in the apply phase: `f`, `ms` (as an event's), the
  camera's centre `cx, cy` (tiles), `zoom` (px a tile) and view size `w, h` (UI's `View.camera`),
  and your position `px, py` (tiles; nil where the game hides it). Following, `cx, cy` = `px, py`.
  It's what to read for a tear: frame pacing (`ms` steps), camera steps in screen pixels, you
  against the camera, and the tile edges crossed.
- **Shot stamp**: what the screenshot shows, as View was in the last apply step when `/mm shot` runs
  (Game reads View only there: types/view.lua): the map shown (`inst`), the
  camera (`cx, cy, zoom`), the view's size (`w, h`) and top-left on screen (`left, top`, UI units;
  nil while hidden), small or `big`, `uiScale` (UIParent's effective scale) and the screen in UI
  units (`screenW, screenH`). `note`'s first word is the shot's id.
- **Errors' names**: the `Runtime.Wrap` name (e.g. `map: draw`), or `lua` for one
  the global error handler caught. "First occurrence" is per key per session: it
  sets the entry's `stack`, `version`, `session`, traces `error` (`d` = the key) and
  takes an `error` mark (`note` = the key).
- **Shot**: `stamp` is the local time formatted like the screenshot's file name
  (`WoWScrnShot_<stamp>.jpg`), taken when SCREENSHOT_SUCCEEDED fires; chat then says
  `shot <id>: WoWScrnShot_<stamp>, marked`. On SCREENSHOT_FAILED: no mark, a `shot` trace
  `failed <note>`, and chat says `the client took no screenshot (no mark)`; with neither event in
  5 s, the same trace and `the client took no screenshot (no answer, no mark)`. `/mm shot` without
  an id takes no shot (chat asks for one), and one asked while another waits on the client is not
  taken.
- **Kept**: every event of a kind in Telemetry's `KEEP` (`taint`, `art`, `sensor`) as it's traced,
  the first 50 a session: the ring forgets them, and each one fails the gate. The first `sensor`
  event of each `e` a session takes a `sensor` mark (`note` = `e` and its `why` or `px`), so the
  state and the trace it came in are kept, as a taint's first per function takes a `taint` mark.
- **Stats**: every `layout` end, `swap` and `blips` sweep as it's traced, by kind and layer:
  `n`, and the largest absolute value of each number in its `d` (a swap's `ms` and `live`: the
  frame max's suspect before M1.3; its `x`, `y` are canvas offsets, the tear's ~33,000 px suspect,
  now within a few thousand px of the shared origin); a swap's `lag` is frames since its layer's
  last layout end (the end→swap delay).
- **Bench**: `Game.Bench.result` (M0.5, `/mm bench regions`) copied at logout and with each mark,
  keyed by its build: `ops[op] = { n, ms, us }`, `us` a call's µs (op names like `CreateLine`,
  `SetPoint`, `canvas.SetScale@1000live`, `canvas.Show@1000hidden`, `SetParent.park`; M1.3's
  `canvas.Show.moved@1000live`, `canvas.Show.moved.alpha0@1000live`, `canvas.SetAlpha.moved@1000live`,
  `canvas.Show.moved@100masked`: docs/runtime.md "The map's engine").

## Trace kinds (so far)

`login`, `zone` (zone changed), `map` (shown or hidden), `cam` (a drag starts or
ends, wheel zoom, follow on/off: at most one of each a frame), `layout` (a rebuild:
start with its region, end with ms and regions used), `swap` (a layout shown: its cost,
regions and where it was placed), `error`, `taint`, `mark`, `shot`; and Runtime's (docs/runtime.md):
`slow` (a call over its budget), `spike` (a frame over its budget), `gap` (a job between
Yields over its budget), `throttled`, `job` (cancelled), `enter` (PLAYER_ENTERING_WORLD),
`position` (lost or back), `saved`; Game's `minimap` (the takeover engaged or released), `command` (a `/mm` line
typed), `odd` (a detector's first hit of a signature); UI's `zoom` (the camera sent to a zoom, and why), `big` (the
big map opened or closed), `setting` (one changed),
`art` (`/mm check art`, run by hand: a name ui/Art.lua lists that the client lacks; not checked at login). Sessions till 2.2.1 also hold the
blip sensor's `blips`, `restart` and `sensor` (game/Blips.lua, gone: Blizzard's overlay draws the blips).

Their `d`:

| k | d |
|---|---|
| `login` | the version |
| `zone` | the zone's name |
| `map` | `"shown"` or `"hidden"` |
| `cam` | `{ e, cx, cy, zoom }`, `e` = `drag start` (follow turns off), `drag end`, `wheel`, `follow on`, `follow off`; at most one of each e a frame. The wheel's, once a frame with wheel events: `{ e, delta, n, dt }`, `delta` (their deltas summed), `n` (how many), `dt` (s from the wheel event before them), no camera (one a frame of a flick: the marks' motion ring has it; M1b review); the ± buttons' `wheel` is `{ e, cx, cy, zoom }` (M1.14) |
| `layout` | `{ e = "start", layer, zoom, ox, oy }` (`ox, oy` the shared origin tile; its region: a mark's `View.diag` layers), then `{ e = "end", layer, ms, regions, made }` (`ms` wall time, over several frames; `made` the regions it had to create), or `{ e = "failed", layer, retry }` |
| `swap` | `{ layer, ms, live, parked, x, y, scale }`: `ms` the swap's own time (new canvas placed, the two canvases' alphas swapped: it can't yield), `live` the regions it shows, `parked` the regions its layout parked (SetParent onto a hidden frame), `x, y, scale` where it was placed (`x, y` absent for a held layer still zooming) |
| `error` | the error's key |
| `taint` | `{ e, fn }`: `e` = `blocked` (ADDON_ACTION_BLOCKED) or `forbidden` (ADDON_ACTION_FORBIDDEN), `fn` the protected function the client named |
| `art` | the missing atlas name or file |
| `mark`, `shot` | the note (nil without one) |
| `slow` | `{ name, ms, n, gc }`: the call's 1st, 10th, then every 100th overrun (`n` = overruns so far); `gc` true: over budget while the collector freed more than the call made (counted apart, `perf.slowGc`) |
| `spike` | `{ ms, top, topMs, alloc, allocKb }`: the frame's cost, its slowest call and its top allocator (`alloc` nil: none measured) |
| `gap` | `{ job, ms, n }`: a job's stretch between Yields over its budget, at its 1st, 10th, then every 100th (`perf.gaps` has its stack) |
| `throttled` | the name failing 10 calls in a row (now run once a second) |
| `job` | `{ name, e = "cancelled" }` |
| `enter` | `"login"`, `"reload"` or `"loading"` |
| `position` | `"lost"` or `"back"` |
| `saved` | `{ owner, e = "reset", was }` or `{ owner, e = "newer", v }` |
| `minimap` | `"engaged"` or `"released"` |
| `zoom` | `{ why, from, to }`: the camera sent to zoom `to` from `from` (px a tile), and why: yours (`wheel`, `button`, `reset`, `zone`, `map`), the window's (`big`, `small`, `resize`, `place`, `load`, `follow`, `script`), the map's own (`idle`, `steps`, `whole`, `back`, `path`, `path end`, `interior`), or `other` (a caller that didn't say: ui/Motion.lua's `Named`). Not one that's where it's headed already; the same why within half a second is one |
| `command` | the line after `/mm`, its first 60 characters |
| `setting` | `{ key, v }`: a setting set to another value (ui/Feel.lua) |
| `big` | `"open"` or `"closed"` |
| `odd` | `"<kind>: <sig>"` |
| `indoor` | `{ building, room, area, rooms, floor, indoors }`: each change of the building and room you're in, or of whether the Minimap draws its indoor map (game/parts/Interior.lua; ADR 0008): the building's key (nil: in none), your room (nil: unsure) and its subzone name, the candidates kept (`"65,88"`), your floor (your room's real floor, world height, yd) |
| `blips` | (retired with the sensor in 3.0: blips are Blizzard's overlay now; older sessions may hold it) `{ sweep, blips, yd, frames, probes }`: the sweep's number, the blips the sensor knows after it, its reach (yd), and the frames and probes it took |
| `restart` | (retired in 3.0, as `blips`) `{ why, probes }`: the sensor dropped a look in progress or what it had looked over (`why`: `radius` (a door, a zoom), `map`, `combat`, `alt-z`, `moved`/`rotated`/`hidden` (blind), `zoom`, `off`, `square` (refined), `tracking`, `error`); `probes`: the dropped look's so far. Counted by `why` in the session's stats |
| `sensor` | (retired in 3.0, as `blips`) `{ e = "blind", why }`: for 1 s the sensor couldn't read the Minimap where Apply placed it, `why` = `hidden`, `rotated` or `moved` (something fights Apply: G3); or `{ e = "square", px [, n = 4] }`: the refined answer square (screen units each way) strayed past 25% of the measured 8, or `n = 4`: one blip read as four (a square too big to read as lone, D3), so the sensor took the client's size, `px` |

## Reading it

`.venv/bin/python tools/telemetry.py` finds the SavedVariables for the addon and
prints the sessions (with their perf and how many odds of each kind), the newest session's watch (`--watch`: each
odd with its moment, the counts as rates, the journal's last 40 entries, all with `--trace`; `! other` and
`! unnamed` there are zooms nothing named), the newest session's attribution (`perf`:
allocators, gaps, the worst-frames ledger, per-state histograms, memory after GC,
layout/swap/sweep stats, the bench), its kept events, errors (with stacks), marks
(state, the motion ring's summary, each layout's start → end → swap with the end→swap
delay, and the trace around them), the newest screenshots matched to their shot marks
and paired with the reference shots, the validation report (`/mm check log`: one build's log,
named by its `version`; game/Validate.lua clears another build's at load), and
client `Logs/` lines that mention the addon. It also lists
other addons' Lua errors in `Logs/` while ours was loaded (from each session's start to the
next's; any time when there are no sessions), `SHARED` first: an addon sharing our
`MagicMap` prefix, or an error naming a `MagicMap_` global. The spike's E1 (our old data
globals breaking it) named only its own files, so a filter on our own name missed it.

- `--trace`: every event of each mark's ring (not the last 40), each ledger frame's events, and
  each motion ring frame by frame: `dt`, the camera's step in screen pixels, you against the
  camera in pixels, `|col`/`|row` where a tile edge was crossed. `--trace N`: the last N events.
- `--budgets`: the newest session with perf against the budgets in docs/runtime.md, a
  PASS / FAIL line each and, under each FAIL, its **owner**: the frame budgets from the ledger
  (the call slowest in the worst frames, what that frame did), the per-state histograms and
  the gaps; allocation from `perf.alloc`; memory from `ourKBLoad` against `ourKB`; first open
  from `perf.graceTop.map` (older sessions: `perf.slow`); errors from the session's errors. Then the
  gate's empties: `perf.slow`, `perf.gaps`, `taint`, `art`, `sensor`, each named
  (`/mm bench` runs in its own grace, so it's in neither; older sessions' `bench: regions` is left out).
  Exit 1 on any FAIL.
  `--budgets --trace` also prints the perf, kept and marks sections it judged from.
- `--compare A B`: two sessions side by side with B − A: the budgets, memory after GC,
  per-state p95/p99/max and allocation, allocators, bench ops. A session is its id in the SavedVariables
  read, or `FILE:id` for another SavedVariables file (sessions roll off after 10: keep a copy).
- Shot pairing: a shot mark's id (its note's first word) is matched to a reference shot
  `ref-<id>.jpg|png` in the `--refs` folder, if you keep one.

Older SavedVariables (before these fields) still read: a missing field prints "not recorded"
and an owner says what's missing.
