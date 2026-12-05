# Emberdeep - Level Notes

All numbers come from `levels.json` (generation) and `game-design.md` (stats). Grid: 46 x 25 tiles of 20 px on every floor. Enemy and item names match the design exactly. "Measured" figures are averages over 100 seeds (floor contents) or 60 bot runs (turns, HP lost); see `VERIFY.md`.

## Player power baseline

| Floor reached | Typical melee | Spells known | Healing on hand |
|---|---|---|---|
| 1 | 2 (Chipped Sword) | Ember Bolt, Shadow Step | 10 HP + guaranteed Mend Wounds (+5) + regen 1 per 25 turns |
| 2 | 2-3 (Longsword or Warhammer on the floor) | + Frost Ward (tome guaranteed) | + about 1 unknown healing potion |
| 3 | 2-3 | + Mending Light (tome guaranteed) | + 3 HP per 4 MP |
| 4 | 3 or a special weapon | all 4 | as above |
| 5 | 3 | all 4 | as above |

## Floor 1 - Flooded Cellars

- **Teaches:** moving, bump attacks, the red `!` intent marker, auto pickup, stairs. Only Grave Rats live here, so a careless move costs 1 HP, never the run.
- **Enemy power vs. player:** budget 4 = 4 Grave Rats (3 HP, 1 damage), 12 enemy HP in total, against a knight with 10 HP, 2 damage per swing and 2 Ember Bolts in the tank. Striking first kills a rat in 2 swings and costs at most 1 bite. Measured: 2.2 HP lost on average, 60/60 bot runs cleared it.
- **Torch vs. oil:** start 300, 2 Oil Flasks (+160). Measured about 80 turns to the stairs; a full clear takes about 150. The knight leaves with more oil than it arrived with.
- **Twist:** a guaranteed Potion of Mend Wounds lies on the floor, unidentified, so the first gamble on an unknown potion can be a safe one.

## Floor 2 - Ossuary

- **Teaches:** spells. Warded Wisps ignore steel until magic breaks the ward, so Ember Bolt (4) then a sword swing is the core combo. The Tome of Frost Ward is guaranteed here.
- **Enemy power vs. player:** budget 10 with at least one Wisp: measured 3.6 rats and 3.2 Wisps (5 HP), about 27 enemy HP. The player gains one weapon from {Longsword, Warhammer} and Frost Ward. Measured 2.5 HP lost.
- **Torch vs. oil:** 2 Oil Flasks (+160). Waiting for MP (+1 MP, -1 Torch) becomes a real trade-off for the first time.
- **Twist:** enemy count jumps from 4 to about 7; packs of wisps punish a melee-only habit.

## Floor 3 - Sunken Chapel

- **Teaches:** MP management. Mana Leeches drain 2 MP with each bite, so the player learns to keep 3 MP banked for an emergency bolt, or to kill leeches before they reach melee. The Tome of Mending Light is guaranteed. Two Rune Traps preview the hazard.
- **Enemy power vs. player:** budget 12, HP +1 on every enemy: measured 3.7 leeches (5 HP), 1.6 wisps (6 HP), 1.4 rats (4 HP), about 34 enemy HP against melee 2-3. Measured 4.3 HP lost.
- **Torch vs. oil:** 2 Oil Flasks (+160) for the floor with the most rooms (7 to 9).
- **Twist:** more rooms and loop corridors, so leeches can arrive from two sides.

## Floor 4 - Ember Forge

- **Teaches:** positioning. Gargoyle Sentries never move but lock a row or column and fire 4 damage along it on their next turn; the lane glows orange the turn before. Six Rune Traps pulse on a 3-turn cycle (bright = fires after your next action) and also hurt enemies, so luring is rewarded.
- **Enemy power vs. player:** budget 15, HP +1 and damage +1 (bites now deal 2): measured 2.7 Gargoyles (7 HP, armor 1) plus 4.2 mixed foes, about 39 enemy HP with armor. Rust scrolls and the Rapier earn their keep. Measured 6.2 HP lost; 10 of 60 bot runs died here.
- **Torch vs. oil:** only 1 Oil Flask (+80). Full-clearing is no longer free.
- **Twist:** traps and lanes turn open rooms into puzzles.

## Floor 5 - Heart Sanctum

- **Teaches:** everything. The Heart Warden (24 HP, armor 1) winds up a 5x5 slam for 2 turns (red area, countdown 2 then 1), then is Staggered for 3 turns with no armor: dodge, then punish. The Heartflame altar sits in the farthest room, ringed by Cinder Seals that fall only when the Warden dies, unless the knight Shadow Steps straight onto the altar.
- **Enemy power vs. player:** budget 12, HP +2, damage +1: measured 5 escorts (Wisps, Leeches, Gargoyles) plus the Warden, about 59 enemy HP. Measured 11.2 HP lost (healing included); 8 of 60 bot runs died here.
- **Torch vs. oil:** 1 Oil Flask (+80). The sanctum is the shortest walk if the player goes straight for the altar.
- **Twist:** two win paths: slay the Warden (safer, slower) or the Shadow Step bypass (4 MP, risky when Gargoyles cover the altar).

## Torch budget over a run

| | Floor 1 | Floor 2 | Floor 3 | Floor 4 | Floor 5 | Total |
|---|---|---|---|---|---|---|
| Oil Flasks | 2 | 2 | 2 | 1 | 1 | 8 (+640) |
| Torch available so far (300 start + oil) | 460 | 620 | 780 | 860 | 940 | 940 |
| Measured turns, direct play | 79 | 84 | 94 | 86 | 79 | about 420 |
| Estimated turns, full clear | 150 | 180 | 200 | 190 | 120 | about 840 |

A direct player finishes with 200+ Torch to spare; a player who full-clears every floor and rests for HP runs dry around Floor 4 or 5, where darkness (radius 2, 1 HP per 5 turns, no regen) starts to bite.

## Fairness

| Rule | Value | Where enforced |
|---|---|---|
| No enemy near the start | Chebyshev distance >= 7 (`fairness.minEnemyDistance`), checked for every spawn including the Warden. Measured minimum over 330 seeds x 5 floors: 7 | `spawnEnemy` in `tryGen` |
| Exit reachable | 8-way flood fill from the start; stairs must be reached; on Floor 5 a tile beside the seal ring must be reached (seals as walls) and the altar reached with seals open; otherwise regenerate (`seed|floorN|attempt`, up to 80 attempts). Measured: 0 failures over 330 seeds | `tryGen` |
| Exit not trivial | exit room centre at least 20 steps from the start | `tryGen` |
| Max single hit | `floor(0.4 x maxHp)` = 4 (`fairness.maxHitFraction`). Measured max over 60 bot runs: 4 | `hurtPlayer` cap |
| Heavy attacks telegraphed | Gargoyle bolt (3-4): lane shaded 1 turn ahead; Warden slam (4): 5x5 area shaded 2 turns ahead | enemy AI |
| Guaranteed healing | Potion of Mend Wounds on Floor 1 (`fairness.guaranteedMendFloor`) | `guaranteedItems` plus a safety check |
| Gargoyles never block paths | placed on room-interior tiles only, never corridors or doorways | `spawnEnemy` |
| Traps not at the start | at least 3 tiles from the start (`fairness.trapMinDistance`), never on the exit, items or enemies, rooms only | trap placement |
| No unknown item kills | Thunderclap self-damage stops at 1 HP; all other bad effects deal no damage | item effects |
| Darkness never instant | at 0 Torch: 1 HP per 5 turns | end of turn |
