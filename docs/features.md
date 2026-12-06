# MagicMap: every feature

The full reference behind the [README](../README.md).

## What it does

**What MagicMap replaces.** The first time you open it (the minimap button, the addon compartment or
`/mm`) a welcome asks what MagicMap should take over, as four cards: **minimap and world map**
(recommended), **minimap only**, **world map only**, or **neither**, opened from the button alone.
Continue saves the choice and opens the map as it says; Escape saves nothing and asks again next
time. Until you answer, nothing of Blizzard's is touched. The choice is two switches in Settings >
General (Replace minimap, Replace world map), live, any time; `/mm welcome` shows the welcome again.
Players who had 2.0 keep their setup (migrated to both, no welcome).

- *Minimap replaced:* our small map sits at the screen's top right from login.
- *Minimap not replaced:* Blizzard's minimap stays, and our map is never small: it opens big, and
  closing it hides it. Blizzard's minimap is left as it is: no blips over our map, no AddOns button.
- *World map replaced:* M opens our big map. Not replaced: M is Blizzard's world map, as always.
- *Neither:* nothing of Blizzard's is touched; the minimap button, the addon compartment and `/mm`
  open and close our big map as a window of its own.

**The minimap.** It sits at the screen's top right (234 by 219, until you move or size it), about 200 yards across, in a metal frame
whose buttons show while you hover. The wheel or + / − zoom it, every notch a step, and the reset
button above + (shown while you're off the default zoom) glides back to it; drag to pan, and left
alone for 3 seconds after a pan or zoom it glides back to you at the default zoom (Return to default, in
Settings). The pin above the reset arrow holds the view you've made till you click it again, Track or Path to
something, or reload. The default zoom is Settings > General > Default zoom (a slider; the gear's Default zoom
too): one of Blizzard's minimap zooms the map reaches, so its blips always show there, named by the yards across the
window; by default (auto) the one before the closest. Move it by the
zone name or the border (or Alt-drag the map), resize it by the corner (it keeps the yards across),
and `/mm reset` puts it back. `/mm`, the rim button or the addon compartment swaps it for
Blizzard's minimap, and back (with the minimap replaced). The minimap button is drawn as other
addons' buttons are (LibDBIcon's shape), draggable round the rim. Button collectors (HidingBar, MBB...) gather it: when
another addon has loaded LibDataBroker and LibDBIcon, it's a launcher LibDBIcon draws; otherwise it's named
`MagicMapMinimapButton` for a collector's grab or manual add.

<img src="images/minimap-zoomed-out.jpg" alt="The minimap zoomed out over the Barrens and Durotar, with the gear, the big-map button and the zoom buttons" width="400">

*The minimap zoomed out over the Barrens and Durotar, the hover buttons showing: the gear and the
big-map button by the zone name, reset, + and − on the right.*

**The big map (M).** M or the red button grows it into a big map, centred on you; M, the button
or Escape shrinks it. Move or resize the big map and it opens there next time, as the small one does
(`/mm reset` puts both back). The quest log (L) still opens Blizzard's map (so does M, with Replace world
map off in Settings). The title over the map says what you choose (Settings > Header), at rest and with
the pointer on the map, in your order: the zone, subzone, coordinates (the pointer's on the big map), the
tracked target and its distance, the local or server time, each time led by the minimap's own day or night picture in its gold ring (no AM or PM); by
default the zone and the local time, and on hover the zone, subzone, target and its distance. Click the zone name to pick a
continent, another map or an instance; with several zones in view, hover one (its name glows) and click
to fly there. `/mm map` and `/mm zone` do the same by name.

![The big map over the Barrens: subzone names, a quest's area and pins, and the line to it from the Crossroads](images/big-map-barrens-route.jpg)

*The Barrens on the big map: the subzone names, a quest's objective area and pins, and the walking line
to it from the Crossroads.*

**The ground.** The game's minimap tiles at any zoom, as Blizzard drew them, on each map's own dark
backdrop; zone and subzone names on the big map (none at the minimap's size; every zone's name in one treatment, the same size at a zoom and outlined, but the name of the zone you're in, gold, and the one you point at, which glows golden (the glow comes and goes with a snap); no zone borders: [ADR 0012](decisions/0012-no-borders.md)); your arrow (the Minimap's own player arrow), with a denser shadow. Every pin is Blizzard's art (an atlas, a texture of the client's or its tinted circle); the addon's own files are the map art alone. Under the tiles, a one-picture stand-in for each continent
(Eastern Kingdoms, Kalimdor: zone colours, a crisp coast) shows through wherever the tiles aren't
there yet, so a fast zoom out or a flick never shows bare backdrop. It's never switched over to:
the tiles are the map at every zoom. **The ocean** (Settings > Map > Ocean, on): a coloured sea round
the Eastern Kingdoms, Kalimdor and Zephras Isle, where Blizzard's water is near-black, and the same deep
colour past it. **Time of day** (Settings > Map > Time of day, on): the map takes on the game's own outdoor
light where you are, as WoW Forever's minimap does, on both map sizes: warm at dawn and dusk, cool and dimmer at
night, from the lights the game places round you (Light.db2, blended by their reach) at the server's time. Its
Strength (30%) and Night darkening (25%) are under it (+); not indoors. `/mm tint` says what it is here and now. **Map art repairs** (Settings > Map > Repair broken map art, on):
16 places where Blizzard's art is broken, flat unfinished blocks and straight joins in shallow water, are
patched with repaints made with AI image generation from the art round them. Everything else in the tiles
stays the game's own. Off, or on a game build they weren't made for, you see Blizzard's map as it is
([NOTICE.md](../NOTICE.md), [ADR 0011](decisions/0011-ai-map-art.md)).

**Indoors.** In a building, Blizzard's own indoor minimap pictures, placed on our map over the
terrain (dimmed on the small map while the ground is over you: where you can't mount, or underground; not on a
city's street or through a gate): the rooms you can walk to from yours lit (through
doorways, on your side of the ground), the rest faded where nothing else is drawn (never one see-through picture over another), the room you're in on top:
a doorway changes little, a change of layer (upstairs, down into the Cleft of Shadow) what's lit. Your pins, zoom and pan work as outdoors; a
small building (a house, an inn) zooms the small map all the way in as you walk in, and back out as you
leave (Settings > Map > Indoor auto-zoom). The big map has no dimming veil over the terrain. **City
maps**: on the big map in a capital (Ironforge, Orgrimmar, Undercity...), every
building of the city at once, indoors or out, what's underground faded, with the city's own area
names (The Great Forge, the Cleft of Shadow...) among the subzone names.

![Undercity: the floor plan on the small map as you walk, and the whole city on the big map](images/indoors-undercity.jpg)

*Undercity from Blizzard's indoor minimap pictures: the floor you're on, on the small map as you walk,
and every building of the city at once on the big map.*

**Blizzard's blips.** Blizzard's own Minimap draws its blips (herbs, ore, the mailbox, trainers, quest givers'
`!` and `?`) over our map: no ground, north up, centred on you and sized to our zoom, with Blizzard's own arrow.
While the map follows you the wheel and the zoom buttons step through Blizzard's Minimap zooms; zoomed out past
its widest, or in past its closest, the blips hide and the zoom glides. They hide on the big map and while a
path's line is drawn (our arrow and our smooth zoom then). While they show, our flight point and waypoint pins step aside
(Blizzard's own are there). In an instance that hides where you are, Blizzard's
own minimap shows, ground and all, at your default zoom's step of its six: the wheel and the zoom buttons step
through them, on the big map too, and the reset arrow (or leaving it alone) goes back to the default's. The map
itself waits as you left it, so coming out it's at the zoom you had. (Since game build 1.60.1.70862 addons can't read the blips, so MagicMap draws
none of its own.) Their tooltips are ours, in our pins' look, where the game lets addons read a blip's name: a
herb or ore led by the icon of what it gives, in the colour of your skill against it (red, orange, yellow, green,
grey) with the skill it needs in a pill beside it, its profession under it; an NPC's title under its name ("General
Goods"), then its quests for you, each in its difficulty's colour: `!` one to pick up, `?` one of yours to hand in.
Since build 1.60.1.70938 the game keeps those names from addons, so Blizzard's own tooltip shows instead
(`/mm overlay` says which this client does).
**Tracking that stays on**: your gathering tracker (Find Herbs, else Find Minerals, else Find Treasure) or the one
you choose is turned back on after login, a /reload, a loading screen, death or resurrection, waiting out combat
and casts. The game has one tracking spell on at a time, so it's one choice: the gear's Keep tracking (Settings > Pins > Resources too). One you
pick yourself in the tracking menu becomes the one kept; one you turn off stays off till the game next drops it.
Blizzard's own flight, quest and POI tracking is
switched off while MagicMap draws those itself, and put back when it stops, even after a crash.

**Quests.** The quests you're on, in Blizzard's icons, with their objective icon, in their difficulty colour;
with Settings > Pins > Quest > Names on big map and Names on small map (each off by default), each one's name under
its pin on that map, in that colour, and its progress under that, smaller and muted (the small map's switch is for
playing without Questie, whose own minimap pins say it). Quests to pick up are a `!` where they're given, and
quests done a gold `?` where they're handed in, on both maps (Settings > Pins > Quests: To pick up, To turn in);
where ours shows, Questie's matching `!` or `?` doesn't, so nothing is drawn twice. A quest's tooltip has its facts, what's left to do (the objects an item is in, else
who sells it; not the mobs that drop it) and who to turn it in to. Objective areas are drawn as the game draws
them (its edges and fills); the quest you follow is filled, the rest a quiet edge; hovering an area lifts it
gently. The fills, edges and hover are adjustable in Settings > Quests > Areas (and the raw numbers in Advanced). The tooltip is compact: one row of
facts with the level in its difficulty colour, a `?` icon before who takes the quest in.
**The quest pill** at the bottom left shows what you track: the quest you follow (or your waypoint, the icon you
track, your corpse). By default it says the quest's progress, then the yards to it, smaller and muted (its name
and the time to arrive on offer; the pieces and their order on Settings > Quests), on a dark rounded track
in a thin bronze frame, filled (gold by default) by how far you've come since you began going to it. The `×` at
its end stops it: unfollows the quest, or stops tracking or pathing. With nothing tracked it's hidden. Off by default (Settings > Quests > Quest pill: Shows).

<img src="images/quest-tooltip.jpg" alt="A quest pin's tooltip in the Barrens: Miner's Fortune, 0/1 Cats Eye Emerald, with its objective area outlined" width="480">

*Hovering a quest in the Barrens: its name and level, what's left to do, and its objective area lit.*

**Where to go.** Your target is your corpse while you're a ghost, else the quest you follow, else
your waypoint. **Click any icon** (left or right; your waypoint's own too): its tooltip grows into a small popup
with a row of buttons, Track and Path to (each Stop tracking or Stop pathing while it's what that icon has; each
names itself on hover). Either sets the game's waypoint at the icon, and the title and the quest pill go to it;
what you track is never grouped into a pill and shows at any zoom. A quest icon's Track and Path to follow the
quest, and a third button opens it in the quest log; your waypoint's own has Clear waypoint. The two are exclusive:
choosing one replaces the other. The popup stays till you pick, click off it or press Escape.
**Track** shows the way with Blizzard's gold arrow (Settings > Tracking > Track: Shows the arrow by default, or the
line Path to draws, without moving the map, or both), placed by the walk to the target (around cliffs, lava
and water): it stands along that way a short distance from you (96 px by default), pointing along it, so a
route that turns north first points north; it comes in as you near the target, settles beside its icon and fades
as the icon takes over. It eases round as the way changes, and your turning doesn't move it. Its size, opacity
and distance are in Settings > Tracking.
**Path to** draws the way you'd walk (round cliffs, mountains and water, over bridges and down ramps, not off drops
that hurt; docs/walk.md) as a thin, quiet gold dashed line that tints the ground under it, so it reads on snow and at
night alike. It rejoins the way a little ahead of you and slides along as you go, turning corners in rounded bends,
to a quest area's nearest edge; off the map, a gold arrow on the edge points the way.
At the minimap's size the map pans and zooms to keep you, the target and the way between in view, zooming in
steadily as you near it, as far as the map goes (the big map is left where you have it); pan or zoom yourself and it comes back once left alone, as Return to default does (Settings >
Tracking > Frame the way). The line's style (dotted, dashed, solid),
weight, colour, glow, breathing, opacity and outline are in Settings > Tracking > Line; how it follows you and its
shape in Settings > Route. Your corpse always gets the line,
and the view comes back to you.
**Arriving** finishes it: within 5 yards of the target (or inside a quest's area), the arrow and the line go,
and a waypoint (or the icon tracked on it) is cleared; a quest stays followed. Both stay through a /reload. While you follow a quest, the quest pill is its icon: hover it for the quest's
tooltip, click it for its popup; its `×` stops it. Clicking a quest's area follows it (Track).
Ctrl-click sets the game's waypoint (Ctrl-right-click clears
it), Shift-click opens chat with a `/way` line, and right-click off an icon offers both. While the map is off its default (you dragged it, flew to a zone or zoomed),
the gold reset arrow above the zoom buttons glides back to you (on the big map, back to you as it opened). The mode button (Blizzard's red expand) turns to
its condense on the big map. On the big map, right-click leads with what's there: zone, subzones, coordinates, level
range against yours, distance, quests, explored or not, and the landmarks nearby.

![A quest pathed to in Silverpine Forest: the dotted line on the small map from you to its pin](images/followed-quest-route.jpg)

*Path to a quest in Silverpine Forest: the dotted line on the small map, from you to the quest's
glowing pin.*

<img src="images/small-map-path.jpg" alt="The small map in Silverpine Forest with a dotted line from the player to a quest pin" width="500">

**Places and people.** Flight points, dungeon entrances, points of interest and graveyards (off until
you turn them on in the gear menu); party and
raid members in class colours; rares you've seen, remembered for every character on your account;
the rares and treasures the game shows now; your corpse and waypoint.

**Crowded icons.** Where icons overlap they group into a small pill of up to two icons (`+N` for
the rest, sized to its digits); click it for a grid of them all, each with its own tooltip and click
Quest icons are never grouped, and nothing groups at the minimap's size.

**Other addons.** World-map pins added through HereBeDragons (Questie, its own copy from 12.8 on, HandyNotes...) show on the
map with their own icons, tooltips and clicks, each addon a row in the gear's Other addons, over
Blizzard's blips so their tooltips work; only zoomed in to about two zones across (three on the big map). Their
minimap pins (GatherMate...) show around you. Nothing is drawn twice.

**The gear menu** (by the zone name): **Map**, the layers in one list with an "All" box on top and its n/total
in its name: zone labels; quests and quest areas; flight points, dungeons and raids, graveyards (off until you
turn them on) and points of interest; rares and treasures, and party and raid. **Tracking**: Blizzard's tracking
types, as Blizzard's own menu has them. **Keep tracking**: the tracker kept on (each tracking spell you know, or
Off). **Default zoom** (the small map only): one of Blizzard's minimap zooms, by the yards across (the default marked auto). **Other addons**: a row each for the addons whose pins show. Then Use Blizzard's minimap (while ours replaces
it) and Reset to defaults, then Settings.
**The AddOns button** (left of the gear, while MagicMap replaces the minimap, shown while you point at the map, in the look of an addon's minimap
button): the buttons the minimap's rim would hold, hidden with Blizzard's minimap (LibDBIcon's addon buttons, the
addon compartment's, other addons' rim buttons, then Blizzard's calendar and clock), each a row with its icon that
clicks it (right-click too) and shows its tooltip.
**Mail.** While MagicMap replaces the minimap, Blizzard's new-mail indicator (and the crafting-order one) sits at the
map's top right, as on Blizzard's minimap: it shows while you have mail, and its tooltip says who from.

**Settings.** A window of its own (the gear's Settings, `/mm feel` or `/mm settings`, or Game menu >
Options > AddOns > MagicMap > Open MagicMap Settings), a sidebar of pages with the chosen one beside it (the last is
remembered), each page's settings under small headers. The client's own controls: sliders with their value beside
them and a step button either side, checkboxes, dropdowns, colour swatches with Custom… (the game's colour picker:
any colour). Every change applies at once. A setting changed from its default shows an undo mark (a click puts it
back), each page has its own Reset and there's Reset all at the bottom, each lit only while there's something to
reset; the switches (what MagicMap replaces, Follow you, the minimap button, the diagnostics) are left
as they are. A row that only matters while another setting is on (the outline's colour, the breath's pace) shows
only then; a row with more under it (Pins' families and types) has a plus that opens it. Hover a row for what it does and its default. Settings are account-wide.

| Page | Settings (default) |
| --- | --- |
| General | Window: Replace minimap, Replace world map (what the welcome chose), Buttons at rest (0%: the buttons show while you point at the map), Lock window (off: on, no dragging or resizing it), Reset window position, Minimap button (on). Movement: Follow you (on), Return to default (on: the small map glides back to you at the default zoom when left alone), Return after (3 s), Zoom per notch (+30%: where Blizzard's minimap has no zoom of its own), Default zoom (the one before Blizzard's closest: any of Blizzard's minimap zooms, by the yards across) |
| Map | Look: Ocean (on), Repair broken map art (on), Time of day (on; under it Strength 30%, Night darkening 25%). Names: Zone names (on; under it Zone levels, off: "Level 10-20" small under each zone's name, and under that Colour by difficulty, on: grey, green, yellow, orange or red for your level, as a quest's; Fade in, on; Your zone, on: the zone you're in has its name in a look of its own, under it its colour, Gold, its size, 100%, and its outline, as the other names; Glow on hover, on: a golden glow round the name of the zone you point at, and under it the glow's colour, Gold, and strength, 100%, and the name's size, 100%, and outline, as the other names, meanwhile), Subzone names (on; also the gear's two rows), Zone names size (100%; under it their opacity, 95%, their colour, Parchment, and their outline, Thin of None, Thin and Thick), Subzone names size (80%; under it their opacity, 45%). You: Your marker (100%). Indoors: Indoor dimming (65%), Indoor auto-zoom (on) |
| Header | The line above the map. At rest (Local time, Zone), On hover (Coordinates, Zone), each chosen and ordered from Zone, Subzone, Coordinates, Tracked target, Distance to target, Local time, Server time (each time led by the day or night picture). Format: Clock (as Blizzard's clock / 24-hour / 12-hour; shown while a time is chosen) |
| Pins | Show pins (on; under it Pin opacity 100%, On the big map, Zoomed in from), Pin size (120%). By type: each family (Quests, Rares & treasures, Party, Places, Addons, Other) shown or not, and opened (+) its Size (Pin size's; Party's 100%, its own) and Opacity (Pin opacity's); each pin type under its family, with its icon drawn as on the map: shown or not, and opened its Size, Opacity, Icon (Blizzard's other art for it, today's by default) and Group (whether it may stand in a group's pill); Graveyards and Landmarks off until turned on; under Addons, each addon with world pins (Questie...). The gear's Map rows are these same switches. Each follows the level above until set; its undo hands it back. Grouping: Group icons (on; under it Distance, Reach, Smallest group, Icons in a pill, Pill backing, Open group backing). Resources: Keep tracking (your gathering tracker) |
| Quests | Quest pill: Shows (off / what you track), Says (Objective progress, Distance; chosen and ordered from those, Name and Time to arrive), Progress bar (on), Bar opacity (60%), Bar colour (Gold), Backing (35%), Size (90%). On the map: Names on big map (off), Names on small map (off). Areas: Followed quest (100%), Other quests (100%): how strongly their areas are drawn |
| Tracking | Shows (Arrow; or Line, Arrow and line). Arrow: Size (105%), Opacity (100%), Distance (96 px). Line: Style (dashed; under it Glow off, Breathing off and its pace 1.8 s, Outline off and its colour Dark), Weight (1.4 px), Colour (Gold), Opacity (65%). Target: Glow (on; under it Glow size 200%, Glow opacity 100%), Frame the way (on) |
| Route | By you: Gap at you (12 px), Leave the way you face (off; under it Curve length 130 yd). Following: Join the way (30 yd), Skip ahead (off), Find a new way after (100 yd). Shape: Corner rounding (70 yd), Cut across bumps (10 yd), Room to go round (1.5) |
| Advanced | The fine tuning. Pill layout: Height (20 px), Padding (4 px), Icon size (10 px), Icon spacing (2.3 px); Text size (9), Text spacing (5 px), Close spacing (5.4 px), Close opacity (35%); Border size (45%), Border opacity (85%). Quest areas' raw numbers: the followed quest's and the others' Fill, Edge, Edge width; under the cursor Fill lift, Edge. City tints: each capital (Stormwind City, Ironforge, Darnassus, Orgrimmar, Thunder Bluff, Undercity) on: a colour over the whole map while it shows that city, under the quest areas, names and pins, eased in and out (under it Colour, Opacity, Blend (Multiply, or Wash, Glow) and Brightness, each city starting on its own look: Undercity a cold dim blue, Ironforge forge amber, Orgrimmar a warm dust, Darnassus violet, Stormwind a light blue, Thunder Bluff a light gold). Zone tints: Eastern Kingdoms and Kalimdor, each on, a closed list of its zones under it, each zone off; on, its tint while the view's centre is over that zone (the same four settings under it, some zones starting on a look of their own: Duskwood, Felwood, the Plaguelands...). Debug info in title. Reports in chat: Record 10 seconds; Compare with other addons; Memory breakdown (each also a `/mm` command) |

## Commands

| Command (`/mm` or `/magicmap`) | Does |
| --- | --- |
| `/mm` | MagicMap or Blizzard's minimap |
| `/mm follow` | Follow you, or stop |
| `/mm map <name or id>`, `/mm zone <name>` | Show a map (alone: list them); fly to a zone |
| `/mm reset` | Back to its default spot and size, at the screen's top right |
| `/mm tint` | The time-of-day light here and now; `tint time 22:30` shows another hour's |
| `/mm layers`, `/mm layer <name>` | What's drawn; show or hide one layer |
| `/mm icon` | The minimap button |
| `/mm minimap ours`, `/mm minimap blizzard` | Who has the minimap while our map is shown |
| `/mm feel`, `/mm settings`, `/mm welcome` | The settings window; the first-run welcome again |
| `/mm mark <note>` | Note something for the bug report (saved at `/reload` or logout) |
| `/mm landmarks`, `/mm indoor`, `/mm overlay` | Rares remembered; the building and room you're in, as you move (again: off); where Blizzard's Minimap sits over the map |
| `/mm help` | Every command, the diagnostics too (`perf`, `errors`, `check`...) |


## Limits in detail

- **WoW Forever only** (installed under `World of Warcraft/_forever_/`), the client build `Data/` was
  generated from, 1.60.1.71139 (a patch means regenerating).
- **Blizzard's blips** show only around you, as far as Blizzard's Minimap sees (about 230 yards at its widest),
  and not on the big map or while a path's line is drawn. If a game update changes the minimap's zoom sizes, or
  putting the blips over the map fails, MagicMap says so once in chat and leaves Blizzard's minimap as it was
  (`/mm overlay` for details).
- **In combat**, M opens Blizzard's world map: ours can't open then. A click from the AddOns button's menu and a
  quest's Open in quest log wait for combat to end (chat says so), and other addons' pins neither come nor go until
  then (the ones on the map stay): the game blocks addons from some things in combat and blames MagicMap for what
  another addon's code, or Blizzard's map, does when MagicMap started it.
- **Indoors** only buildings with Blizzard's indoor minimap pictures get them; elsewhere the terrain.
- **Instances** that hide your position show Blizzard's own minimap, ground and all.
- **Rotate Minimap**: MagicMap stays north up, and other addons' minimap pins hide while it's on.
- **Other minimap addons** (SexyMap, square-minimap addons) may conflict. While FarmHud has the
  minimap, MagicMap leaves it to FarmHud.
- **enUS** names only; no routes beyond walking; no per-character profiles


