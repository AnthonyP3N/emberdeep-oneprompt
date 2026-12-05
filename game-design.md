# Emberdeep - Game Design Document

Version 1.0 (solo build). Every number the code needs is in a table below; `game/index.html` mirrors these tables in its `ENEMY`, `SPELL`, `WEAPON`, `POTION`, `SCROLL` and `TUNE` constants, and `levels.json` holds every generation parameter.

## 1. Pitch

A lone, battered knight carries the last lamp of a dying order down through five floors of a ruined, cursed keep. At the bottom burns the Heartflame, guttering to nothing; if it goes out, the curse floods the land. Every step costs lamp oil, every floor hides stranger things, and the Heart Warden stands between the knight and the flame.

Emberdeep is a small, deep, turn-based roguelike: one action is one turn, every heavy blow is telegraphed, unknown potions and scrolls must be gambled on, and a run takes 5 to 15 minutes.

## 2. Core loop

1. **Explore** the floor; field of view reveals rooms, memory keeps what you saw.
2. **Fight** by bumping into enemies, casting spells (1 to 4) and using the terrain; read intent markers and telegraphs.
3. **Collect** potions, scrolls, weapons, tomes and Oil Flasks (auto pickup).
4. **Gamble** on unknown items to identify them; use them for tactics.
5. **Descend** with `>` before the Torch runs dry. On Floor 5, defeat or slip past the Heart Warden and relight the Heartflame.
6. **Die or win**, read the summary, press `R` and go again.

## 3. Controls

| Key | Action |
|---|---|
| Arrows, WASD, or vi-keys `h j k l` | move / attack in 4 directions |
| `y u b n` | move / attack diagonally (y up-left, u up-right, b down-left, n down-right) |
| `Space` or `.` | wait one turn (focus: +1 MP) |
| `1` `2` `3` `4` | select spell, then aim; `Enter` or same key casts; `Esc` or right-click cancels |
| `I` or `E` | open inventory; then a number uses / equips that item; `T` then a potion number, then a direction, throws it |
| `T` | shortcut: open the inventory directly in throw mode |
| `>` or `Enter` | descend stairs / relight the Heartflame on Floor 5 |
| `?` | help overlay (any key closes it) |
| `M` | mute / unmute sound |
| `R` | new run (death and victory screens); `Shift+R` mid-run |

Title screen: type letters and digits to edit the seed, `Backspace` deletes, `Enter` begins, `?` opens help. Items are picked up automatically by stepping on them.

## 4. State machine

| State | Entered when | Accepts | Leaves to |
|---|---|---|---|
| `TITLE` | page load | seed typing, `Enter`, `?` | `PLAYER_INPUT` (new run) |
| `PLAYER_INPUT` | run starts, animations end, enemy turn ends | all play keys; inventory and help are modal sub-panels of this state | `TARGETING`, `ANIMATING`, `ENEMY_TURN`, `TRANSITION`, `VICTORY`, `TITLE` is never re-entered |
| `TARGETING` | spell key with enough MP, or throw chosen | direction keys (aim / throw), `Enter` or same key (cast), `Esc` or right-click (cancel, free) | `PLAYER_INPUT` (cancel), `ANIMATING` (cast / throw) |
| `ANIMATING` | a turn produced a blocking animation (beam, throw, lunge, stone bolt) | nothing: keyboard input is ignored | `ENEMY_TURN` or `PLAYER_INPUT` |
| `ENEMY_TURN` | the player spent a turn | nothing | `ANIMATING`, `PLAYER_INPUT`, `GAME_OVER` |
| `TRANSITION` | descended stairs | `Enter` skips | `PLAYER_INPUT` |
| `GAME_OVER` | HP reached 0 | `R`, `M` | `PLAYER_INPUT` (new run) |
| `VICTORY` | Heartflame relit | `R`, `M` | `PLAYER_INPUT` (new run) |

Rules: game state changes only when a turn resolves. Animations are cosmetic and never longer than 250 ms. Nothing moves while the player does nothing (no idle animation of map entities; the low-HP heartbeat is sound only). Test-hook calls resolve `ANIMATING`, `ENEMY_TURN` and `TRANSITION` instantly.

Turn order after a player action that spends a turn: (1) turn counter +1; (2) Torch -1, darkness damage check, regeneration check; (3) player status timers tick; (4) FOV refresh, enemies in view wake, death check; (5) enemy phase (skipped on alternate turns while Hasted); (6) Rune Traps fire; (7) FOV refresh and death check. Descending also counts as a turn (turn +1, Torch -1) but has no enemy phase.

## 5. Resources (final values)

| Meter | Start / max | Gain | Loss |
|---|---|---|---|
| HP (Vitality) | 10 / 10 | Mend Wounds +5, Mending Light +3, Bloodthorn Blade +1 per kill, torch warmth +1 every 25 turns while Torch > 0 | enemy hits, Rune Traps, Thunderclap self-hit (never below 1), 0 Torch (1 per 5 turns) |
| MP (Mana) | 6 / 10 | +2 per melee hit that lands (deals damage), +1 per wait, Mana Surge +5 | spell costs, Mana Leech bites (-2) |
| Torch | 300 / 300 | Oil Flask +80 (capped at 300) | 1 per turn, waiting included |

**Darkness:** at Torch 0 the field of view shrinks from radius 7 to radius 2, regeneration stops and the knight loses 1 HP every 5 turns spent at 0 (cause of death: "the darkness"). Picking up an Oil Flask ends darkness at once.

## 6. Combat formulas

| Rule | Formula |
|---|---|
| Melee damage | `max(1, weaponDmg - rust)`, then `max(1, dmg - armor)` unless the weapon is the Rapier or the target is Staggered or Rusted; Rapier crit (25%) doubles it and shows `CRIT!` |
| Landed hit | a melee hit that deals at least 1 damage; gives +2 MP. A blade passing through a Warded Wisp is not a landed hit |
| Magic damage | Ember Bolt, Frost Ward, Thunderclap, thrown Mana Surge: flat, ignores armor, breaks Wisp wards |
| Incoming damage | `amount - 1` while Stoneskin is active (min 0), then capped at `floor(0.4 x maxHp)` = 4 |
| Heavy attack | any enemy attack that can deal 3 or more; always telegraphed at least 1 turn ahead on its exact tiles |
| Stun / Petrify | the enemy skips its next N turns; cancels a Gargoyle's aimed lane. The Heart Warden is immune to stun, petrify and confusion |
| Random rolls | Warhammer stun, Rapier crit, confusion directions use the seeded combat stream; `Math.random` is never used |

## 7. Spells

The knight starts with Ember Bolt and Shadow Step. Frost Ward and Mending Light are learned by picking up their tomes (guaranteed on Floors 2 and 3).

| Key | Spell | Tier | Cost | Targeting | Effect |
|---|---|---|---|---|---|
| 1 | Ember Bolt | MUST (start) | 3 MP | direction (8), preview line | bolt flies up to 6 tiles, stops at walls, 4 magic damage to the first enemy hit |
| 2 | Shadow Step | MUST (start) | 4 MP | cursor; valid tiles highlighted | teleport to a visible, empty, walkable tile within 4 (Chebyshev). Can cross Cinder Seals |
| 3 | Frost Ward | SHOULD | 5 MP | preview of the 8 adjacent tiles | 3 magic damage to every adjacent enemy and stun 2 turns |
| 4 | Mending Light | SHOULD | 4 MP | preview of the knight's tile | restore 3 HP |

Pressing a spell key with too little MP prints a message and spends nothing. In `TARGETING`, `Esc` or right-click cancels with no MP and no turn spent. Ember Bolt starts aimed at the nearest visible enemy on one of the 8 lines, otherwise at the last direction used (or the first open direction if that one faces a wall). Shadow Step's cursor starts on the farthest valid tile along the last direction used (so `2`, `2` blinks forward), and the movement keys move it; every valid landing tile is tinted, the cursor is green when valid and red when not. Casting on an invalid tile keeps you in `TARGETING` and spends nothing.

## 8. Enemies

Floor bonuses for non-boss enemies (from `levels.json`): HP +0, +0, +1, +1, +2 and damage +0, +0, +0, +1, +1 on Floors 1 to 5. So on Floors 4 and 5 rats, wisps and leeches bite for 2 and Gargoyle bolts hit for 4 (exactly the 40% cap).

| Enemy | Look | HP | Damage | Armor | First floor | Spawn cost | AI rule | Telegraph / intent |
|---|---|---|---|---|---|---|---|---|
| Grave Rat | brown rat, pink tail | 3 | 1 bite (2 on F4-5) | 0 | 1 | 1 | sleeps until it sees you, then walks toward you every turn and bites when adjacent | red `!` above it when it will bite next turn; yellow chevron while hunting; grey `z` while asleep |
| Warded Wisp | pale blue flame in a ward ring | 5 | 1 touch (2 on F4-5) | 0 | 2 | 2 | as the rat, but takes no melee damage until any magic damage breaks its ward (ring vanishes) | same markers; ward ring drawn while warded |
| Mana Leech | violet segmented worm | 4 | 1 bite (2 on F4-5) + drains 2 MP | 0 | 3 | 2 | as the rat; every bite drains 2 MP | same markers |
| Gargoyle Sentry | grey winged stone block | 6 | 3 stone bolt (4 on F4-5, where it lives) | 1 | 4 | 3 | never moves. When you are visible in its row or column within 8 with a clear line, it locks that lane; on its next turn it fires along the lane and hits the first creature on it; then 2 turns of cooldown | the whole lane is shaded orange the turn before it fires; `!` above it |
| Heart Warden | black-and-crimson armored colossus | 24 | 4 slam on every tile within 2 | 1 (0 while Staggered) | 5 | boss | sleeps until it sees you; walks 1 tile every other turn; when you are within 2 it winds up for 2 turns, then slams the marked 5x5 area; then it is Staggered for 3 turns (no action, armor 0). Immune to stun, petrify and confusion | the 5x5 slam area is shaded red with a countdown (2, 1) the moment the wind-up starts |

Light attacks (1 or 2 damage) are shown by the `!` intent marker. Every attack of 3 or more is a telegraphed heavy attack.

## 9. Unidentified items

Two categories, eight effects. Potion colors and scroll titles are shuffled per seed (seeded stream `seed|ident`): 4 of 8 colors (Ochre, Cobalt, Bile, Crimson, Violet, Ashen, Amber, Teal) and 4 two-word titles from a syllable pool.

### Murky Potions (drink with the number key, or throw)

| Effect | Weight | Kind | Drink | Thrown at an enemy (niche use) |
|---|---|---|---|---|
| Mend Wounds | 3 | good | +5 HP | heals the target 5 |
| Mana Surge | 3 | good | +5 MP | 2 magic damage, breaks a ward |
| Stoneskin | 2 | good | incoming damage -1 for 20 turns | petrifies the target for 3 turns |
| Confusion | 2 | risky | your moves go in a random direction for 5 turns | the target staggers randomly for 6 turns |

### Unmarked Scrolls (read with the number key)

| Effect | Weight | Kind | Read |
|---|---|---|---|
| Clairvoyance | 3 | good | reveals the whole floor layout, the exit and all items |
| Haste | 2 | good | 10 turns during which enemies act only every other turn |
| Thunderclap | 2 | risky | 3 magic damage and ward break to every adjacent enemy; you take 1 damage (never below 1 HP); wakes every enemy within 10 tiles (niche: clears a surround, unwards Wisps) |
| Rust | 2 | risky | your weapon deals 1 less for 30 turns (min 1); every enemy within 2 tiles loses its armor for good (niche: strips Gargoyle and Warden armor) |

### Identification rules (exact)

| Action | Identifies? |
|---|---|
| Drinking a potion | yes, always |
| Reading a scroll | yes, always |
| Throwing a potion | yes, always (the splash and fumes give it away), whether it hits an enemy, a wall or the floor |
| Picking up, walking over, seeing, carrying | no |
| Equipping a weapon, reading a tome, picking up oil | not applicable (always known) |

On identification the kind is known for the rest of the run, every carried and floor item of that kind shows its true name, the log prints `IDENTIFIED! The <disguise> is <effect>.`, `IDENTIFIED!` floats over the knight and the identify chime plays. No unknown item can kill on use: the only self-damage (Thunderclap) never lowers HP below 1. Test hook: `rules = {throwIdentifies: true, hasThrow: true}`.

Other pickups (always known): Oil Flask (+80 Torch, used at once), Tome of Frost Ward and Tome of Mending Light (spell learned at once), weapons (go to the pack; use to equip, the old weapon returns to the pack). The pack holds 9 slots; identical potions, scrolls and weapons stack.

## 10. Weapons

| Weapon | Tier | Damage | Special | Found on |
|---|---|---|---|---|
| Chipped Sword | start | 2 | none | starting weapon |
| Longsword | SHOULD | 3 | balanced | Floor 2 table, Floor 4 table |
| Warhammer | SHOULD | 2 | 30% chance to stun 1 turn | Floor 2 table, Floor 3 table |
| Rapier | COULD | 2 | 25% crit (x2), ignores armor | Floor 3 table, Floor 4 table |
| Bloodthorn Blade | COULD | 2 | +1 HP on every kill | Floor 4 table |

## 11. Hazard

| Hazard | Tier | Cycle | Effect |
|---|---|---|---|
| Rune Trap | SHOULD | 3 turns: dim, glowing (fires after your next action), fire | 2 damage to any creature standing on it when it fires; enemies do not avoid them (niche: lure foes) |

## 12. Floors and the Heartflame

| Floor | Name | Exit | Enemy pool |
|---|---|---|---|
| 1 | Flooded Cellars | stairs | Grave Rat |
| 2 | Ossuary | stairs | Grave Rat, Warded Wisp |
| 3 | Sunken Chapel | stairs | Grave Rat, Warded Wisp, Mana Leech |
| 4 | Ember Forge | stairs | Grave Rat, Warded Wisp, Mana Leech, Gargoyle Sentry |
| 5 | Heart Sanctum | Heartflame altar (core) | Warded Wisp, Mana Leech, Gargoyle Sentry + Heart Warden |

**Heartflame rule.** The altar sits in the middle of the farthest room, ringed by 8 Cinder Seal tiles. Seals are transparent but cannot be walked through while the Heart Warden lives; they crumble when it dies. Shadow Step can land on the altar over the seals. Standing on the altar and pressing `>` (or `Enter`) relights the Heartflame and wins the run. In the test hook map, seals are `+`, the altar is `*`, stairs are `>`, Rune Traps are `^`, walls `#`, floor `.`.

## 13. Generation goals

- Seeded PRNG: mulberry32 fed by an FNV-1a string hash. Streams: `seed|floorN|attempt` (map, enemies, items, traps), `seed|ident` (disguises), `seed|combat` (rolls during play). Floors never depend on player actions, so the same seed always gives the same 5 floors.
- Rooms: random non-overlapping rectangles (1 wall gap) from `levels.json`, sorted left to right and chained with L-shaped corridors, plus a few extra loop corridors.
- Start in the first room; exit in the room with the greatest walking distance from the start (Floor 5: largest such room at least 5x5).
- Flood fill (8-way, seals treated as walls) must reach the exit (Floor 5: a tile next to the seal ring, and the altar itself once seals are open) or the floor is regenerated with the next attempt number (up to 80). The exit room centre must also be at least 20 steps from the start. Items and enemies are placed only on reached tiles.
- Fairness: no enemy within Chebyshev distance 6 of the start (minimum 7), Gargoyles only on room-interior tiles (never in corridors or doorways), traps never within 2 of the start or on the exit, a guaranteed Potion of Mend Wounds on Floor 1.

## 14. Difficulty curve

Budget, bonuses and item counts come from `levels.json`; the enemy counts and total enemy HP are averages measured over 100 seeds.

| Floor | Budget | HP / dmg bonus | Typical enemies (measured) | Total enemy HP | Items (random + guaranteed) | Oil | Traps | Player power expected |
|---|---|---|---|---|---|---|---|---|
| 1 | 4 | +0 / +0 | 4 rats | 12 | 4 + Mend Wounds | 2 | 0 | Chipped Sword 2, 2 spells |
| 2 | 10 | +0 / +0 | 3.6 rats, 3.2 wisps | 27 | 4 + Tome of Frost Ward + 1 weapon | 2 | 0 | + Frost Ward, maybe Longsword |
| 3 | 12 | +1 / +0 | 3.7 leeches, 1.6 wisps, 1.4 rats | 34 | 4 + Tome of Mending Light + 1 weapon | 2 | 2 | 4 spells, 1-2 weapons |
| 4 | 15 | +1 / +1 | 2.7 gargoyles, 4.2 mixed | 39 | 4 + 1 weapon | 1 | 6 | identified kit |
| 5 | 12 + boss | +2 / +1 | 5 mixed + Heart Warden | 59 (Warden 24) | 3 | 1 | 4 | everything |

Enemy HP on a floor rises about fivefold (12 to 59) while the knight's base damage rises only from 2 to 3, and light-hit damage doubles on Floors 4 and 5: spells, items and positioning are required from Floor 3 on.

**Measured with a rule-abiding bot** (60 seeds, no god mode, explores without map knowledge, uses spells, dodges telegraphs, wins by the Shadow Step bypass): Floor 1 cleared in 60/60 runs; 42/60 wins; deaths only on Floor 4 (10) and Floor 5 (8); HP lost per floor 2.2, 2.5, 4.3, 6.2, 11.2; median winning run 426 turns (about 6 to 12 minutes at human pace); largest single hit 4. See `VERIFY.md` (AC-12, AC-21).

## 15. Juice (every effect ends by itself)

| Effect | Duration | Blocks input? | Notes |
|---|---|---|---|
| Floating numbers (`-3`, `+2 MP`, `IDENTIFIED!`, `CRIT!`) | 600 ms | no | rise 16 px and fade |
| Hit flash | 120 ms | no | white silhouette of the sprite |
| Screen shake | `min(250, 120 + 30 x dmg)` ms, amplitude `min(7, 2 + dmg)` px | no | decays linearly, exactly 0 at the end; map region only |
| Spell beam (Ember Bolt) | 200 ms | yes | |
| Shadow Step blink | 200 ms | yes | |
| Thrown potion flight | 180 ms | yes | |
| Stone bolt (Gargoyle) | 160 ms | yes | enemy phase |
| Frost ring / slam shockwave | 200 ms | no | |
| Lunge (knight) | 100 ms | yes | COULD |
| Recoil (struck enemy) | 120 ms | no | COULD |
| Particles (kills, identify, relight) | 400 ms | no | COULD |
| Floor transition (stairwell fade) | 900 ms | `Enter` skips | |
| Low-HP alarm | while HP <= 3 | no | static red vignette (COULD) + heartbeat sound every 1.1 s (SHOULD) |

Audio (Web Audio, synthesized, started on the first key press, `M` mutes): sword clash, spell, pickup, identify chime, low-HP heartbeat, hurt, descend, trap, death, victory.

## 16. Screen layout (CSS pixels)

| Region | Rect `{x, y, w, h}` | Contents |
|---|---|---|
| Canvas | 0, 0, 960, 680 | whole game |
| HUD strip | 0, 0, 960, 76 | row 1: HP, MP, Torch bars, floor name, seed, turn; row 2: spells 1 to 4 with costs, weapon, statuses, `? help`, mute state, targeting hints |
| Map | 20, 80, 920, 500 | 46 x 25 tiles of 20 px; only tiles, entities and effects; shake is clipped to this rect |
| Log | 0, 584, 960, 96 | last 4 messages, newest at the bottom |

The canvas is scaled by `devicePixelRatio` for sharpness; sprites are 10x10 pixel art cached on offscreen canvases (plus a white flash copy). Modal screens (title, help, inventory, death and victory summaries) are drawn on top; during normal play nothing but tiles, entities and effects is drawn over the map.

## 17. Persistence

localStorage key `emberdeep.best.v1` stores: deepest floor, best turns (fewest turns in a winning run), total kills, wins, runs, best seed (seed of the fastest win; before any win, seed of the deepest run). Updated on every descent and at every run end; shown on the title, death and victory screens. Access is wrapped in try/catch so a blocked storage never breaks the game.

## 18. Scope tiers kept or cut

| Tier | Item | Status |
|---|---|---|
| MUST | everything in the MUST row of the brief | kept |
| SHOULD | Frost Ward, Mending Light, Longsword, Warhammer, Rune Trap, floating numbers, hit flash, screen shake, floor transition, Web Audio SFX with mute | kept |
| COULD | Rapier, Bloodthorn Blade, particles, lunge and recoil, low-HP alarm | kept |
| COULD | second hazard, third item category, scrollable log | cut (budget) |

## 19. Assumptions

1. **Solo mode.** No `AGENTS.md` exists, so this is the solo build; deliverables sit in the working folder.
2. **Regeneration.** The brief lists no passive HP gain; with 10 HP and no regen, Floor 1 alone would cost a third of the run's health. A slow torch-warmth regen (+1 HP per 25 turns, only while Torch > 0) was added; it costs Torch, so the anti-grind rule still holds.
3. **Heavy attack** means any enemy attack of 3 or more damage; 1-2 damage bites use intent markers instead of tile telegraphs.
4. **"Bypassed with Shadow Step"** is modelled as the Cinder Seal ring: walking in needs the Warden dead, teleporting in does not. Flood-fill reachability treats seals as passable for the altar itself (they are removable) and as walls for everything else. In the test-hook map seals are `+` (not `#`) because they open during the run.
5. **Distance** for fairness and Shadow Step range is Chebyshev (king moves), the stricter reading for "within N tiles".
6. **Pickup action** in the test hook is free (no turn), because pickup is automatic on stepping.
7. **Throwing** uses an immediate direction key after choosing the potion (matching "T + direction"); the throw preview shows all 8 trajectories and where each would stop.
8. **Modal panels** (inventory, help, summaries) count as screens, not as map overlays.
9. **`M` on the title screen** types the letter M into the seed; mute works in every other screen.
10. **`R` on death or victory** starts a fresh auto-generated seed (not the URL seed). `?seed=` pre-fills the title seed; `Enter` starts it. Seeds keep the case they were given but hash case-insensitively, so `abc1` and `ABC1` give the same floors.
11. **Enemies wake** when they are inside the knight's field of view, so darkness (radius 2) also hides you.
12. **"Per-deck difficulty curve"** in the brief is read as "per-floor".
13. **Test hook extras.** Beyond the required fields, `state()` also returns `fsm`, `telegraphs`, `hazards`, `fov`, `status`, `weapon`, `targeting`, `ui`, `kills`, `maxHitTaken`, `cause`, `best` and `lastAction` (with throw landing data); `press()` returns the state; `debug` also has `teleport(x, y)` and `setTorch(n)`. Debug-assisted runs still count toward localStorage best stats.
14. **Floor 2 and later enemy bonuses** were raised after bot playtesting showed a 100% win rate with the first numbers (see section 14).

## Appendix A - Concept scoring

| # | Concept (one line) | Fun | Clarity | Buildability in one file | Total |
|---|---|---|---|---|---|
| 1 | **Emberdeep: Last Lamp** - descend 5 floors with a draining lamp, gamble on unknown potions and scrolls, slip past or slay the Warden to relight the Heartflame | 5 | 5 | 5 | 15 |
| 2 | **Cinderwatch** - carry a living ember upward while it attracts every monster; light braziers as checkpoints | 4 | 3 | 3 | 10 |
| 3 | **Ashen Vigil** - hold the dying Heartflame room against waves, scavenging adjacent cellars between waves | 3 | 4 | 4 | 11 |

Chosen: concept 1. It matches the brief's descent structure directly, makes the Torch meter the emotional centre (the lamp is the knight's life), and keeps every system in one turn loop.
