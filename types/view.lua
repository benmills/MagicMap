---@meta
-- Contract 3: View (UI-owned, read by Game in Apply) and Commands (UI -> Game,
-- carried out in Input, and in Apply those a ui step sent: their effect shows in the
-- next frame's Observation). docs/decisions/0003-view-and-commands.md
--
-- View is the one place Game reads UI. It is cross-system, so it is minimal
-- and versioned: only what Game acts on, nothing UI keeps for itself (camera,
-- animation, layout, menus stay inside UI). The one exception is telemetry's:
-- `diag` and `camera` are sampled for telemetry and never acted on, and their
-- shapes are UI's (OPEN), so they don't widen what Game depends on.
--
-- LOCKED (one-way door):
--   * UI publishes with UI.View() -> MM.View (the same table each call is fine);
--     Game reads it only in its apply step, never writes it
--   * `v`: Game acts on a View only if it knows `v`; otherwise it acts as on
--     SAFE_VIEW (below) (Blizzard's minimap, nothing borrowed). Adding an optional
--     field doesn't bump `v`; renaming, removing or changing a meaning does
--   * the fields below and their meaning
--   * Commands: Game.Command(cmd); the kinds below, each idempotent
--   * HookedInput: what Game's hooks catch for UI, via Observation.hooked
-- OPEN: new optional View fields, new command kinds, new hooked kinds.
-- Removed (ADR 0008): `renderer`, which Game had stopped reading, so `v` stays 1.
-- Removed (#20, the quest tooltip's droppers gone): CmdTooltip's `npc` and `line`, a dropper's portrait.

---@alias MM.ViewVersion 1

---Who has the Minimap. "blizzard": Game releases it (puts back everything it
---changed); "ours": Game takes it while the window is shown and nothing blocks it.
---@alias MM.MinimapMode "blizzard"|"ours"

---@class MM.View
---@field v MM.ViewVersion
---@field frame MM.Frame         when UI last changed it
---@field minimap MM.MinimapMode
---@field inst MM.Inst           the map shown: Game scopes per-map reads (offers, places, addon pins) to it and to yours
---@field window MM.ViewWindow
---@field layers table<string, boolean> shown layers Game acts on (keys: MM.GameLayer); a missing key is off
---@field sockets MM.ViewSockets
---@field button boolean         Game's minimap button is shown
---@field keep? integer|false   a spell's tracking type (MM.ObsTracking.id, `spell`) Game turns back on each time the game
---                              may have dropped it (login, loading screens, death, resurrection: game/Keep.lua); false/nil: none
---@field replace? { minimap: boolean, worldmap: boolean }  what the user has MagicMap replace (ui/Replace.lua); nil: neither.
---                              worldmap: M is ours while the window is shown, or while minimap is off (it then opens the window big)
---@field diag? fun(): table      UI's state for telemetry marks (camera, layouts: docs/telemetry.md "State" `map`, `layers`).
---                              Game calls it only when taking a mark and stores the result; it never acts on it. Its shape is UI's (OPEN).
---@field pins? fun(light?: boolean): table?  UI's pins at the cursor and in view (ui/Pins.lua Pins.Report; nil: the map
---                              hidden; light: those at the cursor alone). Game calls it only for /mm pins' report
---                              (game/AddonPins.lua: with other addons' icons, stored with a mark) and as the cursor comes to rest
---                              or clicks (game/Watch.lua: stored with an odd); it never acts on it. Its shape is UI's (OPEN).
---@field chrome? MM.ViewChrome  Blizzard's Minimap rim parts while the Minimap is ours; nil: left as Blizzard has them
---@field here? { x: number, y: number, zoom: number, w: number }|false  you on the view (its pixels from TOPLEFT), its zoom
---                              (pixels per tile) and width: where the overlay spike lays Blizzard's Minimap; false: not on it
---@field pathing? boolean      a path's line is drawn (ui/Path.lua: Path.drawing): the overlay steps aside, our zoom the map's
---@field minimapZoom? integer  Blizzard's Minimap's zoom (0 widest .. 5) where it shows as itself, over a blank map (an
---                              instance: obs.minimap.instance); nil: left at the zoom it has
---@field camera? MM.ViewCamera  where the map looks now, for telemetry's motion ring (docs/telemetry.md); Game copies it
---                              in its apply step, never acts on it. Its shape is UI's (OPEN).

---Each field nil: that part left as Blizzard has it.
---@class MM.ViewChrome
---@field rimArrows? boolean     its arrows at the rim toward tracked things out of view; false: hidden (our edge arrow stands in)
---@field questRing? boolean     its quest / dig-site / bonus-objective rings at the rim (Set*BlobRingScalar); false: hidden
---@field indicators? MM.Frame  where Blizzard's mail and crafting-order indicators (MinimapCluster.IndicatorFrame) hang, its TOPRIGHT
---                              theirs, while the takeover hides their cluster

---The same table every frame is fine (UI updates it in place): Game copies the numbers. OPEN (telemetry only).
---@class MM.ViewCamera
---@field cx MM.Col              the view's centre, on View.inst
---@field cy MM.Row
---@field zoom number            pixels per tile
---@field w number               the view's size, pixels
---@field h number

---@class MM.ViewWindow
---@field shown boolean
---@field big boolean            grown to the big map: Game shows its Escape catcher
---@field place? MM.ScreenRect   the map's view (where tiles are drawn), screen units; nil while hidden
---@field strata string          the window's frame strata: the Minimap's overlay goes in it
---@field level integer          the window's frame level
---@field homeAlpha number       0..1: the Minimap's home corner (cluster), faded out while big

---Layers Game acts on:
---  "flight", "quests", "pois"  ours are drawn: Game turns Blizzard's tracking of the same off (and back on when not)
---  "addon:" .. MM.ObsAddon.key  borrow that addon's pins onto the sockets
---@alias MM.GameLayer "flight"|"quests"|"offers"|"pois"|string

---Frames UI owns and Game places other addons' pins on. Game hosts the pins on a 1x1
---frame of its own at the socket frame's TOPLEFT (the same coordinates), which it may fade
---while it re-places them; it never moves, sizes, hides or fades the socket's frame itself,
---and takes every pin back when the socket goes (nil) or changes frame.
---@class MM.ViewSockets
---@field world? MM.Socket       other addons' world-map pins (HereBeDragons), on the map shown
---@field minimap? MM.Socket     their minimap pins, around you (Game sizes them to the Minimap's view)

---A canvas: tile (col, row) of `inst` sits at (col * zoom, -row * zoom) from the frame's TOPLEFT.
---@class MM.Socket
---@field frame table            a Frame (UI's)
---@field inst MM.Inst
---@field zoom number            pixels per tile on the frame
---@field level? integer         frame level for the pins (default: the frame's + 1)

---What Game falls back to when it can't use the View (unknown `v`, UI.View
---missing or failing): Blizzard's minimap, nothing borrowed, our tracking changes undone.
---@type MM.View
local SAFE_VIEW = {
	v = 1, frame = 0, minimap = "blizzard", inst = 0,
	window = { shown = false, big = false, still = false, strata = "LOW", level = 0, homeAlpha = 1 },
	layers = {}, sockets = {}, button = true,
}

-- Commands ------------------------------------------------------------------------
--
-- UI calls Game.Command(cmd) from anywhere (a click script, its input step).
-- Game queues it and carries the queue out, in order, in its input step: in the
-- same frame for a click (scripts run between frames); and again in its apply
-- step, so one a ui step sends is carried out that frame too. Each command states
-- the result wanted, so sending it again does nothing new. No reply: the effect
-- shows in the next Observation (the same frame for one carried out in Input).
-- One that fails is reported (Runtime) and dropped, never retried.

---@alias MM.Command MM.CmdFollow|MM.CmdQuestLog|MM.CmdWaypoint|MM.CmdWay|MM.CmdTracking|MM.CmdTooltip|MM.CmdSlash|MM.CmdLoad|MM.CmdRun|MM.CmdButton|MM.CmdButtons

---Follow a quest: the game's super-tracked quest (and watched); false: follow none.
---@class MM.CmdFollow
---@field kind "follow"
---@field quest MM.QuestID|false

---Open the client's quest log on a quest.
---@class MM.CmdQuestLog
---@field kind "questlog"
---@field quest MM.QuestID

---Set the user waypoint at pos (Game finds the zone uiMap there); false clears it.
---@class MM.CmdWaypoint
---@field kind "waypoint"
---@field pos MM.Pos|false

---Open the chat box holding a "/way <zone> <x> <y>" line for pos (not sent).
---@class MM.CmdWay
---@field kind "way"
---@field pos MM.Pos

---Turn one of Blizzard's tracking types (MM.ObsTracking.id) on or off.
---@class MM.CmdTracking
---@field kind "tracking"
---@field id integer
---@field on boolean

---Show GameTooltip's own content for a game thing on owner (what UI can't
---write itself: a unit's tooltip); owner false hides it if Game showed it.
---@class MM.CmdTooltip
---@field kind "tooltip"
---@field owner table|false      a Frame (UI's)
---@field anchor? string         "ANCHOR_RIGHT" etc. (default ANCHOR_CURSOR)
---@field member? string         a group member's id (MM.ObsMember.id)
---@field button? string         a Minimap button's (MM.ObsButton.id): its own tooltip

---Register `/mm <name>` (Game owns slash commands): fn(args) runs wrapped when typed.
---Sending it again replaces fn. Added with the walking skeleton (open: new kinds).
---@class MM.CmdSlash
---@field kind "slash"
---@field name string
---@field help string
---@field fn fun(args: string)

---Hand UI its saved part (ADR 0004): Game.Load(owner, fn, spec) on UI's behalf.
---fn gets the part once (again on a repeat: the same table).
---@class MM.CmdLoad
---@field kind "load"
---@field owner "UI"
---@field fn fun(saved: table)
---@field spec? MM.SavedSpec

---Run `/mm <line>` as if typed (game/Slash.lua's Game.Run): the gear's Advanced runs the slash
---commands' own code (GearMenu.lua:28). Not idempotent: each one runs it once (open: new kinds).
---@class MM.CmdRun
---@field kind "run"
---@field line string

---Click one of the Minimap's buttons (MM.ObsButton.id) as its own click does. Not idempotent: each clicks once.
---@class MM.CmdButton
---@field kind "button"
---@field id string
---@field button? string         "LeftButton" (default), "RightButton"...

---Look for the Minimap's buttons again: obs.buttons is fresh from the next frame. Sent as the pointer reaches the
---AddOns button, whose menu is their one reader (they aren't looked for on a timer). Idempotent.
---@class MM.CmdButtons
---@field kind "buttons"

---@class MM.GameEntry
local Game = {}

---@param cmd MM.Command
function Game.Command(cmd) end

-- Hooked input (Game -> UI, through Model) -----------------------------------------
--
-- Keys Blizzard owns (M, Escape) reach us only through Game's hooks. Game puts
-- what they caught in Observation.hooked; Model hands it on unchanged as
-- Model.hooked for UI's ui step to act on, the same frame.

---@alias MM.HookedKind
---| "worldmap"   M (ToggleWorldMap) while View.replace.worldmap (and View.window.shown, or View.replace.minimap off): Game has hidden Blizzard's world map
---| "escape"     Escape while View.window.big: Game's catcher closed
---| "toggle"     the minimap button or the addon compartment clicked: UI shows or hides the map (as /mm toggle)

---@class MM.HookedInput
---@field kind MM.HookedKind
