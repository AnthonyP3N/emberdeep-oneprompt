// A careful-player bot for Emberdeep, run inside the page through window.GAME_TEST.
// No god mode or debug calls: it plays by the rules (it does read exit coordinates
// from state(), standing in for a player who explores efficiently).
(seed) => {
  const T = GAME_TEST;
  const cheb = (a, b, c, d) => Math.max(Math.abs(a - c), Math.abs(b - d));
  const D8 = [[0,-1],[1,0],[0,1],[-1,0],[1,-1],[1,1],[-1,1],[-1,-1]];
  let st = T.newRun(seed);
  const out = { seed, won: false, died: null, floor: 1, turns: 0, maxHit: 0, perFloor: {}, kills: 0 };
  let curFloor = 1, hpAtFloor = st.hp, turnAtFloor = 0, dmgOnFloor = 0, lastHp = st.hp;
  const rec = () => { out.perFloor[curFloor] = { turns: st.turn - turnAtFloor, dmg: dmgOnFloor, torch: st.resource }; };
  function passable(st, x, y) { const r = st.map.tiles[y]; return r && r[x] !== undefined && r[x] !== '#' && r[x] !== '+'; }
  const seenT = (st, x, y) => st.fov.rows[y][x] !== '-';
  function step(st, goals, avoid) {
    const W = st.map.cols, H = st.map.rows, p = st.player, key = (x, y) => x + ',' + y;
    const occ = new Set(st.enemies.filter(e => e.type === 'Gargoyle Sentry' && st.fov.rows[e.y][e.x] === 'v').map(e => key(e.x, e.y)));
    const prev = new Map([[key(p.x, p.y), null]]), q = [[p.x, p.y]];
    while (q.length) {
      const [x, y] = q.shift();
      if (goals.has(key(x, y)) && !(x === p.x && y === p.y)) {
        let cx = x, cy = y, pv, len = 1;
        while ((pv = prev.get(key(cx, cy))) && !(pv[0] === p.x && pv[1] === p.y)) { cx = pv[0]; cy = pv[1]; len++; }
        return [cx - p.x, cy - p.y, len];
      }
      for (const [dx, dy] of D8) {
        const nx = x + dx, ny = y + dy, k = key(nx, ny);
        if (nx < 0 || ny < 0 || nx >= W || ny >= H || prev.has(k) || !passable(st, nx, ny) || !seenT(st, nx, ny)) continue;
        if (dx && dy && st.map.tiles[y][nx] === '#' && st.map.tiles[ny][x] === '#') continue;
        if ((occ.has(k) || avoid.has(k)) && !goals.has(k)) continue;
        prev.set(k, [x, y]); q.push([nx, ny]);
      }
    }
    return null;
  }
  for (let i = 0; i < 4000; i++) {
    st = T.state();
    if (st.hp < lastHp) { dmgOnFloor += lastHp - st.hp; }
    lastHp = st.hp;
    if (st.floor !== curFloor) { rec(); curFloor = st.floor; turnAtFloor = st.turn; dmgOnFloor = 0; }
    if (st.screen === 'dead' || st.screen === 'victory') break;
    const p = st.player, key = (x, y) => x + ',' + y;
    const tl = new Set(st.telegraphs.map(t => key(t.x, t.y)));
    const hot = new Set(st.hazards.filter(h => h.firesAfterNextAction).map(h => key(h.x, h.y)));
    const traps = new Set(st.hazards.map(h => key(h.x, h.y)));
    const avoid = new Set([...tl, ...traps]);
    const vis = e => st.fov.rows[e.y][e.x] === 'v';
    const foes = st.enemies.filter(vis);
    const adj = foes.filter(e => cheb(e.x, e.y, p.x, p.y) === 1);
    const has = s => st.spells.some(x => x.slot === s);
    const act = a => T.act(a);
    // 1. step out of any telegraph or a trap about to fire
    if (tl.has(key(p.x, p.y)) || hot.has(key(p.x, p.y))) {
      const safe = D8.map(([dx, dy]) => [dx, dy]).filter(([dx, dy]) => passable(st, p.x + dx, p.y + dy) &&
        !avoid.has(key(p.x + dx, p.y + dy)) && !st.enemies.some(e => e.x === p.x + dx && e.y === p.y + dy));
      if (safe.length) { act({ type: 'move', dx: safe[0][0], dy: safe[0][1] }); continue; }
      const goals = new Set(); for (let y = 0; y < st.map.rows; y++) for (let x = 0; x < st.map.cols; x++) if (passable(st, x, y) && !avoid.has(key(x, y))) goals.add(key(x, y));
      const s2 = step(st, goals, new Set());
      if (s2) { act({ type: 'move', dx: s2[0], dy: s2[1] }); continue; }
    }
    // 2. heal when low
    if (st.hp <= 4) {
      const mend = st.inventory.find(it => it.name === 'Potion of Mend Wounds');
      if (mend) { act({ type: 'use', slot: mend.slot }); continue; }
      if (has(4) && st.mp >= 4) { act({ type: 'cast', spell: 4 }); continue; }
      const unk = st.inventory.find(it => it.category === 'potion' && !it.known);
      if (unk && st.hp <= 3) { act({ type: 'use', slot: unk.slot }); continue; }
    }
    // 3. melee / magic on adjacent foes
    if (adj.length) {
      adj.sort((a, b) => a.hp - b.hp);
      const e = adj.find(x => !x.warded && x.type !== 'Heart Warden') || adj[0];
      if (adj.length >= 2 && has(3) && st.mp >= 5) { act({ type: 'cast', spell: 3 }); continue; }
      if (e.warded) {
        if (st.mp >= 3) { act({ type: 'cast', spell: 1, dx: e.x - p.x, dy: e.y - p.y }); continue; }
        act({ type: 'wait' }); continue;
      }
      if (e.type === 'Heart Warden' && e.windup > 0) { /* handled by telegraph escape */ }
      act({ type: 'move', dx: e.x - p.x, dy: e.y - p.y }); continue;
    }
    // 4. Ember Bolt an aligned foe at range
    const aligned = foes.filter(e => { const dx = e.x - p.x, dy = e.y - p.y, d = cheb(e.x, e.y, p.x, p.y);
      return d >= 2 && d <= 6 && (dx === 0 || dy === 0 || Math.abs(dx) === Math.abs(dy)) && e.type !== 'Heart Warden'; });
    if (aligned.length && st.mp >= 3 && (aligned[0].warded || st.mp >= 6)) {
      const e = aligned[0]; act({ type: 'cast', spell: 1, dx: Math.sign(e.x - p.x), dy: Math.sign(e.y - p.y) });
      if (T.state().lastAction.ok) continue;
    }
    // 5. let awake hunters come to us (strike first)
    if (foes.some(e => e.awake && e.type !== 'Gargoyle Sentry' && e.type !== 'Heart Warden' && cheb(e.x, e.y, p.x, p.y) <= 3)) { act({ type: 'wait' }); continue; }
    // 6. equip a better weapon, read unknown scrolls when calm
    const better = st.inventory.find(it => it.category === 'weapon' && it.name === 'Longsword' && st.weapon !== 'Longsword');
    if (better) { act({ type: 'use', slot: better.slot }); continue; }
    const scroll = st.inventory.find(it => it.category === 'scroll' && !it.known);
    if (scroll && !foes.length) { act({ type: 'use', slot: scroll.slot }); continue; }
    // 7. Floor 5: Shadow Step bypass onto the altar
    if (st.exit.kind === 'core' && seenT(st, st.exit.x, st.exit.y) && st.enemies.some(e => e.type === 'Heart Warden')) {
      const ex = st.exit;
      if (cheb(p.x, p.y, ex.x, ex.y) === 2 && st.fov.rows[ex.y][ex.x] === 'v') {
        if (st.mp >= 4) { act({ type: 'cast', spell: 2, x: ex.x, y: ex.y }); continue; }
        act({ type: 'wait' }); continue;
      }
      const goals = new Set();
      for (let y = ex.y - 2; y <= ex.y + 2; y++) for (let x = ex.x - 2; x <= ex.x + 2; x++) if (cheb(x, y, ex.x, ex.y) === 2 && passable(st, x, y)) goals.add(key(x, y));
      const s3 = step(st, goals, avoid);
      if (s3) { act({ type: 'move', dx: s3[0], dy: s3[1] }); continue; }
    }
    const exitKnown = seenT(st, st.exit.x, st.exit.y);
    // 8. on the exit: descend / relight
    if (p.x === st.exit.x && p.y === st.exit.y) { act({ type: 'descend' }); continue; }
    // 9. grab nearby items, else head for the exit
    const full = st.inventory.length >= 9;
    const near = st.items.filter(it => seenT(st, it.x, it.y) && !(it.x === p.x && it.y === p.y) && (!full || it.category === 'oil' || it.category === 'tome'));
    let s4 = near.length ? step(st, new Set(near.map(it => key(it.x, it.y))), avoid) : null;
    if (s4 && s4[2] > 14) s4 = null;
    if (!s4 && exitKnown) s4 = step(st, new Set([key(st.exit.x, st.exit.y)]), avoid) || step(st, new Set([key(st.exit.x, st.exit.y)]), new Set());
    if (!s4) {
      const fr = new Set();
      for (let y = 1; y < st.map.rows - 1; y++) for (let x = 1; x < st.map.cols - 1; x++) {
        if (!seenT(st, x, y) || !passable(st, x, y)) continue;
        if (D8.some(([dx, dy]) => !seenT(st, x + dx, y + dy))) fr.add(key(x, y));
      }
      s4 = step(st, fr, avoid) || step(st, fr, new Set());
    }
    if (s4) { act({ type: 'move', dx: s4[0], dy: s4[1] }); continue; }
    act({ type: 'wait' });
  }
  st = T.state();
  rec();
  out.won = st.screen === 'victory'; out.died = st.screen === 'dead' ? st.cause : null;
  out.floor = st.floor; out.turns = st.turn; out.maxHit = st.maxHitTaken; out.kills = st.kills;
  return out;
}
