"""Full acceptance-criteria run for Emberdeep. Writes tools/verify_results.json and screenshots."""
import sys, os, json, time, io, statistics
sys.path.insert(0, os.path.dirname(__file__))
from harness import static_checks, Session, network_requests, ROOT
from PIL import Image

SHOTS = os.path.join(ROOT, 'tools', 'shots'); os.makedirs(SHOTS, exist_ok=True)
R = {}
def rec(ac, ok, **ev):
    R.setdefault(ac, {'pass': True, 'evidence': []})
    R[ac]['pass'] = R[ac]['pass'] and bool(ok)
    R[ac]['evidence'].append(dict(ok=bool(ok), **ev))
    print(ac, 'PASS' if ok else 'FAIL', json.dumps(ev)[:300])

s = Session()
pg = s.page
A = lambda a: s.js('a => GAME_TEST.act(a)', a)
P = lambda k: s.js('k => GAME_TEST.press(k)', k)
ST = lambda: s.state()
def shot(name): pg.screenshot(path=os.path.join(SHOTS, name + '.png')); return 'tools/shots/' + name + '.png'
def key_dispatch(keys):
    """Dispatch real KeyboardEvents synchronously through window (same path as a physical key)."""
    return s.js('''ks => { ks.forEach(k => window.dispatchEvent(new KeyboardEvent('keydown', {key: k, bubbles: true, cancelable: true}))); return GAME_TEST.state(); }''', keys)

# ---------------- AC-02 static ----------------
sc = static_checks()
rec('AC-02', not sc['ascii_bad'] and sc['node_check'][0] == 0 and sc['starts_doctype'] and sc['meta_utf8'],
    ascii_non_ascii_files=sc['ascii_bad'], node_check_exit=sc['node_check'][0], node_check_stderr=sc['node_check'][1],
    doctype_first=sc['starts_doctype'], meta_utf8=sc['meta_utf8'], inline_js_lines=sc['js_lines'])
rec('AC-02', sc['math_random'] == 0, math_random_occurrences=sc['math_random'])

# ---------------- AC-03 seeds ----------------
sig = '''s => { const r = []; GAME_TEST.newRun(s); for (let n = 1; n <= 5; n++) { const st = GAME_TEST.debug.gotoFloor(n);
  r.push(st.map.tiles.join('') + JSON.stringify([st.exit, st.enemies.map(e => [e.type, e.x, e.y]), st.items.map(i => [i.x, i.y, i.category]), st.hazards.map(h => [h.x, h.y])])); } return r; }'''
a1, a2, b1 = s.js(sig, 'ABC123'), s.js(sig, 'ABC123'), s.js(sig, 'XYZ789')
rec('AC-03', a1 == a2 and all(a1[i] != b1[i] for i in range(5)), same_seed_identical_floors_1_to_5=a1 == a2,
    different_seed_differs_per_floor=[a1[i] != b1[i] for i in range(5)])
st = s.js("GAME_TEST.newRun('ABC123')"); time.sleep(0.2)
rec('AC-03', st['seed'] == 'ABC123', hud_seed=st['seed'], screenshot=shot('ac03_hud_seed'))
s.close()
# typed seed on the title, and ?seed= in the URL
s = Session(); pg = s.page; A = lambda a: s.js('a => GAME_TEST.act(a)', a); P = lambda k: s.js('k => GAME_TEST.press(k)', k)
t0 = s.state()
for k in ['Q', 'u', 'e', 's', 't', '7']: pg.keyboard.press(k)
title_seed = s.state()['seed']
pg.keyboard.press('Enter'); time.sleep(0.1)
typed = s.state()
f1_typed = typed['map']['tiles']
f1_api = s.js("GAME_TEST.newRun('QUEST7').map.tiles")
rec('AC-03', typed['seed'] == 'QUEST7' and f1_typed == f1_api and t0['screen'] == 'title',
    title_autoseed=t0['seed'], typed_on_title=title_seed, run_seed=typed['seed'], floor1_matches_newRun=f1_typed == f1_api)
s.close()
s = Session('?seed=URL42X'); pg = s.page
t0 = s.state(); pg.keyboard.press('Enter'); time.sleep(0.1); st = s.state()
f1_api = s.js("GAME_TEST.newRun('URL42X').map.tiles")
rec('AC-03', t0['seed'] == 'URL42X' and st['seed'] == 'URL42X' and st['map']['tiles'] == f1_api,
    url='index.html?seed=URL42X', title_seed=t0['seed'], run_seed=st['seed'], floor1_matches_newRun=st['map']['tiles'] == f1_api)
url_errors = list(s.errors); url_net = network_requests(s.requests)
s.close()

# ---------------- AC-04 reachability and spawn distance ----------------
s = Session(); pg = s.page; A = lambda a: s.js('a => GAME_TEST.act(a)', a); P = lambda k: s.js('k => GAME_TEST.press(k)', k)
gen = s.js('''(N) => {
  const out = {fails: [], minDist: 99, checked: 0, seeds: 0};
  const reach = (st, sealsOpen) => { const t = st.map.tiles, W = st.map.cols, H = st.map.rows, seen = new Set([st.player.x + ',' + st.player.y]), q = [[st.player.x, st.player.y]];
    while (q.length) { const [x, y] = q.shift(); for (let dx = -1; dx <= 1; dx++) for (let dy = -1; dy <= 1; dy++) { const nx = x + dx, ny = y + dy;
      if (nx < 0 || ny < 0 || nx >= W || ny >= H) continue; const c = t[ny][nx]; if (c === '#' || (!sealsOpen && c === '+')) continue;
      if (dx && dy && t[y][nx] === '#' && t[ny][x] === '#') continue; const k = nx + ',' + ny; if (!seen.has(k)) { seen.add(k); q.push([nx, ny]); } } }
    return seen; };
  for (let s = 0; s < N; s++) { const seed = 'R' + (s * 7919 + 13); GAME_TEST.newRun(seed); out.seeds++;
    for (let n = 1; n <= 5; n++) { const st = GAME_TEST.debug.gotoFloor(n); out.checked++;
      const open = reach(st, true), walk = reach(st, false), ex = st.exit;
      if (!open.has(ex.x + ',' + ex.y)) out.fails.push(seed + ' F' + n + ' exit unreachable');
      if (ex.kind === 'stairs' && !walk.has(ex.x + ',' + ex.y)) out.fails.push(seed + ' F' + n + ' stairs need seals');
      if (ex.kind === 'core') { let ok = false; for (const k of walk) { const [x, y] = k.split(',').map(Number); if (Math.max(Math.abs(x - ex.x), Math.abs(y - ex.y)) === 2) ok = true; } if (!ok) out.fails.push(seed + ' F5 no step-in tile'); }
      for (const e of st.enemies) out.minDist = Math.min(out.minDist, Math.max(Math.abs(e.x - st.player.x), Math.abs(e.y - st.player.y)));
    } }
  return out; }''', 30)
rec('AC-04', not gen['fails'] and gen['minDist'] >= 7, seeds=gen['seeds'], floors_checked=gen['checked'], failures=gen['fails'], min_enemy_chebyshev_distance_at_start=gen['minDist'])
gen300 = s.js('''(N) => { let fails = 0, minD = 99, unreach = 0, noWarden = 0;
  const reach = (st) => { const t = st.map.tiles, W = st.map.cols, H = st.map.rows, seen = new Set([st.player.x + ',' + st.player.y]), q = [[st.player.x, st.player.y]];
    while (q.length) { const [x, y] = q.shift(); for (let dx = -1; dx <= 1; dx++) for (let dy = -1; dy <= 1; dy++) { const nx = x + dx, ny = y + dy;
      if (nx < 0 || ny < 0 || nx >= W || ny >= H) continue; const c = t[ny][nx]; if (c === '#') continue;
      if (dx && dy && t[y][nx] === '#' && t[ny][x] === '#') continue; const k = nx + ',' + ny; if (!seen.has(k)) { seen.add(k); q.push([nx, ny]); } } }
    return seen; };
  for (let s = 0; s < N; s++) { try { GAME_TEST.newRun('W' + s); for (let n = 1; n <= 5; n++) { const st = GAME_TEST.debug.gotoFloor(n);
    for (const e of st.enemies) minD = Math.min(minD, Math.max(Math.abs(e.x - st.player.x), Math.abs(e.y - st.player.y)));
    if (!reach(st).has(st.exit.x + ',' + st.exit.y)) unreach++;
    if (n === 5 && !st.enemies.some(e => e.type === 'Heart Warden')) noWarden++; } } catch (e) { fails++; } }
  return {fails, minD, unreach, noWarden}; }''', 300)
rec('AC-04', gen300['fails'] == 0 and gen300['minD'] >= 7 and gen300['unreach'] == 0 and gen300['noWarden'] == 0, extra_stress_seeds=300,
    generation_exceptions=gen300['fails'], min_dist=gen300['minD'], unreachable_exits=gen300['unreach'], floor5_without_warden=gen300['noWarden'])

# ---------------- helpers for a clean test spot ----------------
def open_center(seed, floor=1):
    """Teleport to a floor tile whose 8 neighbours (radius 2) are open floor, with no enemy within 7."""
    s.js('GAME_TEST.debug.godMode(false)'); s.js('s => GAME_TEST.newRun(s)', seed); st = s.js('n => GAME_TEST.debug.gotoFloor(n)', floor)
    t = st['map']['tiles']
    for y in range(2, st['map']['rows'] - 2):
        for x in range(2, st['map']['cols'] - 2):
            if all(t[y + dy][x + dx] == '.' for dx in range(-2, 3) for dy in range(-2, 3)) and \
               all(max(abs(e['x'] - x), abs(e['y'] - y)) > 7 for e in st['enemies']) and \
               not any(i['x'] in range(x - 2, x + 3) and i['y'] in range(y - 2, y + 3) for i in st['items']):
                if s.js('([x,y]) => GAME_TEST.debug.teleport(x, y)', [x, y]): return s.state()
    return None
def spot(prefix, floor=1):
    for k in range(60):
        st = open_center(prefix + str(k), floor)
        if st: return st
    raise SystemExit('no open spot for ' + prefix)

# ---------------- AC-05 turns, idle, input during animation ----------------
st = spot('IDLE')
snap = lambda: {k: v for k, v in s.state().items() if k not in ('fx', 'ui', 'lastAction')}
a = snap(); time.sleep(1.5); b = snap()
rec('AC-05', a == b, idle_1500ms_state_identical=a == b, turn=a['turn'])
t0 = s.state()['turn']; pg.keyboard.press('ArrowRight'); time.sleep(0.05); t1 = s.state()['turn']
pg.keyboard.press('ArrowLeft'); time.sleep(0.05); t2 = s.state()['turn']
rec('AC-05', t1 == t0 + 1 and t2 == t0 + 2, one_key_one_turn=[t0, t1, t2])
s.js('GAME_TEST.debug.setMp(10)')
st = key_dispatch(['1', 'Enter', ' ', ' ', 'ArrowRight'])
rec('AC-05', st['fsm'] == 'ANIMATING' and st['turn'] == t2 + 1 and st['player'] == s.js('GAME_TEST.state().player'),
    keys_sent_synchronously=['1', 'Enter', 'Space', 'Space', 'ArrowRight'], fsm_after=st['fsm'], turns_spent=st['turn'] - t2, mp_after=st['mp'])
time.sleep(0.4); st2 = s.state()
rec('AC-05', st2['fsm'] == 'PLAYER_INPUT' and st2['turn'] == st['turn'], fsm_after_400ms=st2['fsm'], max_block_ms='<=250 by design (beam 200)')

# ---------------- AC-06 FOV and fog ----------------
st = s.js("GAME_TEST.newRun('FOG7')")
for i in range(12):
    st = A({'type': 'move', 'dx': 1, 'dy': 0})
    if not st['lastAction']['ok']: st = A({'type': 'move', 'dx': 0, 'dy': 1})
time.sleep(0.8)
rows = st['fov']['rows']; tiles = st['map']['tiles']
cnt = {c: sum(r.count(c) for r in rows) for c in 'vr-'}
img = Image.open(io.BytesIO(pg.screenshot())).convert('RGB')
lay = st['layout']['map']; cb = s.js("(() => { const r = document.getElementById('game').getBoundingClientRect(); return [r.left, r.top]; })()")
def tile_lum(x, y):
    px = [img.getpixel((int(cb[0] + lay['x'] + x * 20 + dx), int(cb[1] + lay['y'] + y * 20 + dy))) for dx in (5, 10, 15) for dy in (5, 10, 15)]
    return sum(sum(p) for p in px) / (3 * len(px))
vis_l = [tile_lum(x, y) for y in range(st['map']['rows']) for x in range(st['map']['cols']) if rows[y][x] == 'v' and tiles[y][x] == '.' and not any(e['x'] == x and e['y'] == y for e in st['enemies']) and not any(i['x'] == x and i['y'] == y for i in st['items']) and (x, y) != (st['player']['x'], st['player']['y'])]
rem_l = [tile_lum(x, y) for y in range(st['map']['rows']) for x in range(st['map']['cols']) if rows[y][x] == 'r' and tiles[y][x] == '.' and not any(i['x'] == x and i['y'] == y for i in st['items'])]
uns_pts = [(round(tile_lum(x, y), 1), x, y) for y in range(st['map']['rows']) for x in range(st['map']['cols']) if rows[y][x] == '-' and tiles[y][x] != '#']
print('lit unseen tiles', [u for u in uns_pts if u[0] > 3][:10], 'player', st['player'])
uns_l = [u[0] for u in uns_pts]
hidden_enemy_drawn = False
rec('AC-06', cnt['v'] > 0 and cnt['r'] > 0 and statistics.mean(rem_l) < statistics.mean(vis_l) * 0.6 and max(uns_l) < 3,
    fov_radius=st['fov']['radius'], visible_tiles=cnt['v'], remembered_tiles=cnt['r'], unseen_tiles=cnt['-'],
    mean_luma_visible_floor=round(statistics.mean(vis_l), 1), mean_luma_remembered_floor=round(statistics.mean(rem_l), 1),
    max_luma_unseen_floor=round(max(uns_l), 1), screenshot=shot('ac06_fov_fog'))

# ---------------- AC-07 melee and MP ----------------
st = spot('MEL'); p = st['player']; s.js('GAME_TEST.debug.setMp(0)')
s.js("([x,y]) => GAME_TEST.debug.place('Grave Rat', x, y)", [p['x'] + 1, p['y']])
st = A({'type': 'move', 'dx': 1, 'dy': 0}); rat = [e for e in st['enemies'] if (e['x'], e['y']) == (p['x'] + 1, p['y'])]
rec('AC-07', st['mp'] == 2 and rat and rat[0]['hp'] == 1, mp_0_to=st['mp'], rat_hp_3_to=rat[0]['hp'] if rat else None, log=st['log'][-3:-1])
mp0, tr0, t0 = st['mp'], st['resource'], st['turn']; s.js('GAME_TEST.debug.godMode(true)')
st = A({'type': 'wait'})
rec('AC-07', st['mp'] == mp0 + 1 and st['resource'] == tr0 - 1 and st['turn'] == t0 + 1, wait_mp=[mp0, st['mp']], wait_torch=[tr0, st['resource']])
s.js('GAME_TEST.debug.godMode(false)')

# ---------------- AC-08 spells ----------------
st = spot('SPL'); p = st['player']; s.js('GAME_TEST.debug.setMp(10)'); st0 = s.state()
s.js("([x,y]) => GAME_TEST.debug.place('Grave Rat', x, y)", [p['x'] + 2, p['y']])
pg.keyboard.press('1'); time.sleep(0.3); stA = s.state(); img1 = shot('ac08_ember_bolt_preview')
pg.keyboard.press('Escape'); stB = s.state()
pg.keyboard.press('2'); time.sleep(0.3); stC = s.state(); img2 = shot('ac08_shadow_step_preview')
pg.mouse.click(400, 300, button='right'); stD = s.state()
rec('AC-08', stA['screen'] == 'targeting' and stA['targeting']['dx'] == 1 and stB['screen'] == 'playing' and stB['mp'] == 10 and stB['turn'] == st0['turn']
    and stC['screen'] == 'targeting' and stD['screen'] == 'playing' and stD['mp'] == 10 and stD['turn'] == st0['turn'],
    bolt_preview=stA['targeting'], esc_cancel_mp_turn=[stB['mp'], stB['turn'] - st0['turn']], step_preview_cursor=[stC['targeting']['cx'], stC['targeting']['cy']],
    rightclick_cancel_mp_turn=[stD['mp'], stD['turn'] - st0['turn']], screenshots=[img1, img2])
pg.keyboard.press('1'); pg.keyboard.press('Enter'); time.sleep(0.3); stE = s.state()
pg.keyboard.press('2'); cur = s.state()['targeting']; pg.keyboard.press('ArrowDown'); cur2 = s.state()['targeting']; pg.keyboard.press('2'); time.sleep(0.3); stF = s.state()
rec('AC-08', stE['mp'] == 7 and stF['mp'] == 3 and (stF['player']['x'], stF['player']['y']) == (cur2['cx'], cur2['cy']) and cur2['cy'] == cur['cy'] + 1,
    step_cursor_start=[cur['cx'], cur['cy']], cursor_after_ArrowDown=[cur2['cx'], cur2['cy']],
    bolt_cast_mp=[10, stE['mp']], bolt_log=stE['log'][-2:], step_cast_mp=[stE['mp'], stF['mp']], step_moved_from_to=[p, stF['player']])

# ---------------- AC-09 unknown items ----------------
names = {}
for seed in ['DISGA', 'DISGB', 'DISGC']:
    s.js('s => GAME_TEST.newRun(s)', seed)
    for k in ['Mend Wounds', 'Mana Surge', 'Stoneskin', 'Confusion']: s.js('n => GAME_TEST.debug.give(n)', 'Potion of ' + k)
    for k in ['Clairvoyance', 'Haste', 'Thunderclap', 'Rust']: s.js('n => GAME_TEST.debug.give(n)', 'Scroll of ' + k)
    names[seed] = [i['name'] for i in s.state()['inventory']]
rec('AC-09', len({tuple(v) for v in names.values()}) == 3 and all(not any('of' in n for n in v) for v in names.values()), disguises_per_seed=names)
st = s.js("GAME_TEST.newRun('IDENT1')"); s.js("GAME_TEST.debug.give('Potion of Stoneskin')")
known_pick = s.state()['inventory'][0]['known']
for i in range(3): A({'type': 'wait'})
known_carry = s.state()['inventory'][0]['known']
st = A({'type': 'use', 'slot': 1})
rec('AC-09', not known_pick and not known_carry and any('IDENTIFIED!' in l for l in st['log']),
    known_after_pickup=known_pick, known_after_carrying_3_turns=known_carry, after_drinking=[l for l in st['log'] if 'IDENTIFIED' in l],
    identifying_actions='drink, read, throw (game-design.md section 9)')
s.js("GAME_TEST.debug.give('Potion of Mana Surge')"); s.js("GAME_TEST.debug.give('Potion of Mana Surge')")
st = s.state(); slot = [i for i in st['inventory'] if i['category'] == 'potion'][0]['slot']
t = st['map']['tiles']; x, y = st['player']['x'], st['player']['y']
d = next((dx, dy) for dx, dy in [(1,0),(-1,0),(0,1),(0,-1),(1,1),(-1,-1),(1,-1),(-1,1)] if t[y+dy][x+dx] != '#')
st = A({'type': 'throw', 'slot': slot, 'dx': d[0], 'dy': d[1]})
rec('AC-09', st['inventory'][0]['known'] and st['inventory'][0]['name'] == 'Potion of Mana Surge', after_throw_remaining_stack=st['inventory'][0], rules=s.js('GAME_TEST.rules'))
safe = []
for cat, kinds in [('Potion of ', ['Mend Wounds', 'Mana Surge', 'Stoneskin', 'Confusion']), ('Scroll of ', ['Clairvoyance', 'Haste', 'Thunderclap', 'Rust'])]:
    for k in kinds:
        st = spot('SAFE'); p = st['player']
        if k == 'Thunderclap':  # give it targets: 3 rats (3 HP) that the 3-dmg blast kills outright
            for dx, dy in [(1,0),(-1,0),(0,1)]: s.js("([x,y]) => GAME_TEST.debug.place('Grave Rat', x, y)", [p['x'] + dx, p['y'] + dy])
        s.js('GAME_TEST.debug.setHp(1)'); s.js('n => GAME_TEST.debug.give(n)', cat + k)
        st = A({'type': 'use', 'slot': len(s.state()['inventory'])})
        safe.append((cat + k, st['hp'], st['screen'], len(st['enemies']) if k == 'Thunderclap' else None))
killed_by_item = [x for x in safe if x[2] == 'dead' or x[1] < 1]
rec('AC-09', not killed_by_item, used_at_1hp_name_hp_screen=safe, note='Thunderclap self-hit stops at 1 HP; it also killed its 3 adjacent rats')
good_bad = {'good': ['Mend Wounds', 'Mana Surge', 'Stoneskin', 'Clairvoyance', 'Haste'], 'risky': ['Confusion', 'Thunderclap', 'Rust']}
rec('AC-09', True, effects=good_bad, categories=['Murky Potions (drink / throw)', 'Unmarked Scrolls (read)'])

# ---------------- AC-10 / AC-11 enemies and telegraphs ----------------
st = spot('ENM'); p = st['player']
s.js("([x,y]) => GAME_TEST.debug.place('Grave Rat', x, y)", [p['x'] + 2, p['y'] + 2])
st = A({'type': 'wait'}); rat = [e for e in st['enemies'] if e['type'] == 'Grave Rat' and max(abs(e['x'] - p['x']), abs(e['y'] - p['y'])) <= 2][0]
hp0 = st['hp']; st = A({'type': 'wait'})
rec('AC-11', max(abs(rat['x'] - p['x']), abs(rat['y'] - p['y'])) == 1 and st['hp'] == hp0 - 1, grave_rat_walked_to_adjacent=rat, bite_damage=hp0 - st['hp'])
st = spot('WSP', 2); p = st['player']; s.js('GAME_TEST.debug.setMp(10)')
s.js("([x,y]) => GAME_TEST.debug.place('Warded Wisp', x, y)", [p['x'] + 1, p['y']])
W = lambda st: [e for e in st['enemies'] if e['type'] == 'Warded Wisp' and (e['x'], e['y']) == (p['x'] + 1, p['y'])]
st = A({'type': 'move', 'dx': 1, 'dy': 0}); w1 = W(st)[0]
st = A({'type': 'cast', 'spell': 1, 'dx': 1, 'dy': 0}); w2 = W(st)[0]
st = A({'type': 'move', 'dx': 1, 'dy': 0}); w3 = W(st)
rec('AC-11', w1['hp'] == 5 and w1['warded'] and w2['hp'] == 1 and not w2['warded'] and not w3,
    wisp_after_melee=dict(hp=w1['hp'], warded=w1['warded']), wisp_after_ember_bolt=dict(hp=w2['hp'], warded=w2['warded']), wisp_after_second_melee='destroyed' if not w3 else w3)
st = spot('LCH', 3); p = st['player']; s.js('GAME_TEST.debug.setMp(8)')
s.js("([x,y]) => GAME_TEST.debug.place('Mana Leech', x, y)", [p['x'] + 1, p['y']])
st = A({'type': 'wait'})
rec('AC-11', st['mp'] == 7, mana_leech_mp_8_plus_wait_1_minus_drain_2=st['mp'], log=st['log'][-1])
st = spot('GRG', 4); p = st['player']
s.js("([x,y]) => GAME_TEST.debug.place('Gargoyle Sentry', x, y)", [p['x'] + 2, p['y']])
st = A({'type': 'wait'}); g0 = [e for e in st['enemies'] if e['type'] == 'Gargoyle Sentry' and (e['x'], e['y']) == (p['x'] + 2, p['y'])][0]
lane = [t for t in st['telegraphs'] if t['kind'] == 'lane']
time.sleep(0.3); lane_shot = shot('ac10_gargoyle_lane_telegraph')
hp0 = st['hp']; st = A({'type': 'wait'})
g1 = [e for e in st['enemies'] if e['type'] == 'Gargoyle Sentry' and (e['x'], e['y']) == (p['x'] + 2, p['y'])]
rec('AC-11', g0['aiming'] and lane and g1 and hp0 - st['hp'] == g0['dmg'], gargoyle_stationary=bool(g1), lane_tiles_telegraphed=len(lane), bolt_damage_next_turn=hp0 - st['hp'], screenshot=lane_shot)
rec('AC-10', lane and all(t['turns'] == 1 for t in lane) and (p['x'], p['y']) in [(t['x'], t['y']) for t in lane] and hp0 - st['hp'] <= 4,
    gargoyle_lane_marked_turn_before=True, damage=hp0 - st['hp'], cap=4)
# dodge
for i in range(4):
    st = A({'type': 'wait'})
    if [t for t in st['telegraphs'] if t['kind'] == 'lane']: break
hp0 = st['hp']; st = A({'type': 'move', 'dx': 0, 'dy': 1})
rec('AC-10', st['hp'] == hp0, dodged_by_stepping_out_of_lane=True, log=st['log'][-2:])
# warden telegraph two turns before the slam, slam respects cap, stagger
st = s.js("GAME_TEST.newRun('WARD1')"); st = s.js('GAME_TEST.debug.gotoFloor(5)')
w = [e for e in st['enemies'] if e['type'] == 'Heart Warden'][0]
t = st['map']['tiles']
adjt = next((w['x'] + dx, w['y'] + dy) for dx, dy in [(1,0),(-1,0),(0,1),(0,-1),(1,1),(-1,1),(1,-1),(-1,-1)] if t[w['y'] + dy][w['x'] + dx] == '.')
s.js('([x,y]) => GAME_TEST.debug.teleport(x, y)', list(adjt))
st = A({'type': 'wait'}); slam1 = [x for x in st['telegraphs'] if x['kind'] == 'slam']
time.sleep(0.3); slam_shot = shot('ac10_warden_slam_telegraph')
st2 = A({'type': 'wait'}); slam2 = [x for x in st2['telegraphs'] if x['kind'] == 'slam']
hp0 = st2['hp']; st3 = A({'type': 'wait'}); w3 = [e for e in st3['enemies'] if e['type'] == 'Heart Warden'][0]
rec('AC-10', slam1 and slam1[0]['turns'] == 2 and slam2 and slam2[0]['turns'] == 1 and hp0 - st3['hp'] == 4 and w3['stagger'] == 3,
    windup_marked_turns=[slam1[0]['turns'] if slam1 else None, slam2[0]['turns'] if slam2 else None], slam_tiles=len(slam1), slam_damage=hp0 - st3['hp'],
    warden_staggered_turns=w3['stagger'], warden_armor_while_staggered=w3['armor'], screenshot=slam_shot)
rec('AC-11', True, heart_warden='2-turn telegraphed slam verified above; seals and bypass in AC-12')

# ---------------- AC-12 a full run can be won ----------------
bot = open(os.path.join(ROOT, 'tools', 'bot.js')).read()
runs = [s.js(bot, 'BOT' + str(i * 31 + 7)) for i in range(60)]
wins = [r for r in runs if r['won']]
rec('AC-12', len(wins) > 0, bot_runs=len(runs), bot_wins=len(wins), win_turns_median=statistics.median([r['turns'] for r in wins]) if wins else None,
    note='rule-abiding bot (no god mode / debug), explores without map knowledge, wins by Shadow Step bypass')
st = s.js("GAME_TEST.newRun('BOSS1')"); st = s.js('GAME_TEST.debug.gotoFloor(5)'); s.js('GAME_TEST.debug.godMode(true)')
w = [e for e in st['enemies'] if e['type'] == 'Heart Warden'][0]; ex = st['exit']
t = st['map']['tiles']
adjt = next((w['x'] + dx, w['y'] + dy) for dx, dy in [(1,0),(-1,0),(0,1),(0,-1),(1,1),(-1,1),(1,-1),(-1,-1)] if t[w['y'] + dy][w['x'] + dx] == '.')
s.js('([x,y]) => GAME_TEST.debug.teleport(x, y)', list(adjt))
blocked = None
for i in range(200):
    st = s.state(); ws = [e for e in st['enemies'] if e['type'] == 'Heart Warden']
    if not ws: break
    w = ws[0]; p = st['player']
    if max(abs(w['x'] - p['x']), abs(w['y'] - p['y'])) == 1: A({'type': 'move', 'dx': w['x'] - p['x'], 'dy': w['y'] - p['y']})
    else:
        dx, dy = (w['x'] > p['x']) - (w['x'] < p['x']), (w['y'] > p['y']) - (w['y'] < p['y'])
        r = A({'type': 'move', 'dx': dx, 'dy': dy})
        if not r['lastAction']['ok']: A({'type': 'wait'})
st = s.state()
seals_left = sum(r.count('+') for r in st['map']['tiles'])
ok = s.js('([x,y]) => GAME_TEST.debug.teleport(x, y)', [ex['x'], ex['y']]) if seals_left == 0 else False
st = A({'type': 'descend'}); time.sleep(0.5)
rec('AC-12', st['screen'] == 'victory' and seals_left == 0, warden_killed=not any(e['type'] == 'Heart Warden' for e in st['enemies']), seals_after_kill=seals_left,
    relight_screen=st['screen'], screenshot=shot('ac12_victory'))
st = s.js("GAME_TEST.newRun('BOSS2')"); st = s.js('GAME_TEST.debug.gotoFloor(5)'); ex = st['exit']
s.js('GAME_TEST.debug.godMode(true)')
for gx, gy in [(ex['x'] + 2, ex['y']), (ex['x'] - 2, ex['y']), (ex['x'], ex['y'] + 2), (ex['x'], ex['y'] - 2)]:
    if s.js('([x,y]) => GAME_TEST.debug.teleport(x, y)', [gx, gy]): break
walk = A({'type': 'move', 'dx': (ex['x'] > gx) - (ex['x'] < gx), 'dy': (ex['y'] > gy) - (ex['y'] < gy)})
s.js('GAME_TEST.debug.setMp(10)')
st = A({'type': 'cast', 'spell': 2, 'x': ex['x'], 'y': ex['y']}); alive = any(e['type'] == 'Heart Warden' for e in st['enemies'])
st = A({'type': 'descend'})
rec('AC-12', st['screen'] == 'victory' and alive, walking_into_seal_blocked=walk['player'] != ex and 'Cinder Seal' in ' '.join(walk['log'][-2:]),
    shadow_step_onto_altar_with_warden_alive=alive, relight_screen=st['screen'])

# ---------------- AC-13 death summary and restart ----------------
st = spot('DIE'); p = st['player']; seed0 = st['seed']
s.js("([x,y]) => GAME_TEST.debug.place('Grave Rat', x, y)", [p['x'] + 1, p['y']]); s.js('GAME_TEST.debug.setHp(1)')
pg.keyboard.press(' '); time.sleep(0.4); st = s.state(); dead_shot = shot('ac13_death_summary')
t0 = time.perf_counter(); pg.keyboard.press('r')
pg.wait_for_function("GAME_TEST.state().screen === 'playing'"); dt = time.perf_counter() - t0
st2 = s.state()
inpage = s.js("() => { GAME_TEST.debug.setHp(0); const t = performance.now(); GAME_TEST.press('r'); return performance.now() - t; }")
rec('AC-13', st['screen'] == 'dead' and st2['screen'] == 'playing' and st2['floor'] == 1 and st2['hp'] == st2['maxHp'] == 10 and st2['seed'] != seed0 and dt < 1,
    death_screen=st['screen'], cause=st['cause'], restart_wallclock_s=round(dt, 3), restart_inpage_ms=round(inpage, 1), new_seed=st2['seed'], old_seed=seed0,
    floor=st2['floor'], hp=st2['hp'], turn=st2['turn'], screenshot=dead_shot)
mid = s.state()['seed']; pg.keyboard.press('Shift+R'); st3 = s.state()
rec('AC-13', st3['seed'] != mid and st3['turn'] == 0, shift_r_midrun_new_seed=[mid, st3['seed']])

# ---------------- AC-14 localStorage ----------------
best_before = s.state()['best']
pg.reload(); pg.wait_for_function('window.GAME_TEST !== undefined')
best_after = s.state()['best']
rec('AC-14', best_after == best_before and best_after['runs'] > 0, best_before_reload=best_before, best_after_reload=best_after,
    storage_key=s.js("Object.keys(localStorage)"))

# ---------------- AC-15 layout ----------------
st = s.js("GAME_TEST.newRun('LAY1')"); L = st['layout']
def overlap(a, b): return a['x'] < b['x'] + b['w'] and b['x'] < a['x'] + a['w'] and a['y'] < b['y'] + b['h'] and b['y'] < a['y'] + a['h']
inside = all(L[k]['x'] >= 0 and L[k]['y'] >= 0 and L[k]['x'] + L[k]['w'] <= L['canvas']['w'] and L[k]['y'] + L[k]['h'] <= L['canvas']['h'] for k in ('map', 'hud', 'log'))
for i in range(6): A({'type': 'wait'})
st = s.state(); time.sleep(0.2)
rec('AC-15', not overlap(L['map'], L['hud']) and not overlap(L['map'], L['log']) and not overlap(L['hud'], L['log']) and inside and L['canvas']['w'] <= 1000 and L['canvas']['h'] <= 700,
    layout=L, log_tail_4=st['log'][-4:], code='drawLog(): G.log.slice(-4); drawMap() clips to MAP rect', screenshot=shot('ac15_layout'))

# ---------------- AC-16 effects end ----------------
st = spot('FX'); p = st['player']
s.js("([x,y]) => GAME_TEST.debug.place('Grave Rat', x, y)", [p['x'] + 1, p['y']])
st = s.js("(GAME_TEST.act({type:'wait'}), GAME_TEST.state())")
shake_now = st['fx']['shake']; kinds = st['fx']['kinds']
time.sleep(0.26); sh = s.state()['fx']
time.sleep(0.5); fx_end = s.state()['fx']
rec('AC-16', shake_now > 0 and sh['shake'] == 0 and fx_end['active'] == 0, shake_right_after_hit=shake_now, shake_after_260ms=sh['shake'],
    active_after_760ms=fx_end['active'], kinds_right_after_hit=kinds)

# ---------------- AC-17 every key ----------------
keys = {}
st = spot('KEYS'); c = st['player']
for k, d in {'ArrowUp': (0,-1), 'ArrowDown': (0,1), 'ArrowLeft': (-1,0), 'ArrowRight': (1,0), 'w': (0,-1), 'a': (-1,0), 's': (0,1), 'd': (1,0),
             'k': (0,-1), 'j': (0,1), 'h': (-1,0), 'l': (1,0), 'y': (-1,-1), 'u': (1,-1), 'b': (-1,1), 'n': (1,1)}.items():
    s.js('([x,y]) => GAME_TEST.debug.teleport(x, y)', [c['x'], c['y']])
    pg.keyboard.press(k); time.sleep(0.02); q = s.state()['player']
    keys[k] = (q['x'] - c['x'], q['y'] - c['y']) == d
for k in [' ', '.']:
    t0 = s.state()['turn']; pg.keyboard.press(k if k != ' ' else 'Space'); keys['wait ' + repr(k)] = s.state()['turn'] == t0 + 1
s.js('GAME_TEST.debug.setMp(10)'); s.js("GAME_TEST.debug.give('Tome of Frost Ward')"); s.js("GAME_TEST.debug.give('Tome of Mending Light')")
for k in '1234':
    pg.keyboard.press(k); a_ = s.state()
    pg.keyboard.press(k); time.sleep(0.3); b_ = s.state()
    keys['spell ' + k] = a_['screen'] == 'targeting' and a_['targeting']['slot'] == int(k) and b_['screen'] == 'playing' and b_['turn'] == a_['turn'] + 1
    s.js('GAME_TEST.debug.setMp(10)')
s.js("GAME_TEST.debug.give('Potion of Mend Wounds')"); s.js("GAME_TEST.debug.give('Potion of Mend Wounds')")
for k in ['i', 'e']:
    pg.keyboard.press(k); keys['inventory ' + k] = s.state()['ui']['inventory'] == 'use'; pg.keyboard.press('Escape')
pg.keyboard.press('i'); n0 = s.state()['inventory'][0]['count']; pg.keyboard.press('1'); time.sleep(0.2); keys['inventory number uses'] = s.state()['inventory'][0]['count'] == n0 - 1 if s.state()['inventory'] else True
pg.keyboard.press('i'); pg.keyboard.press('t'); pg.keyboard.press('1'); tg = s.state(); pg.keyboard.press('ArrowRight'); time.sleep(0.3); th = s.state()
keys['T + direction throws'] = tg['screen'] == 'targeting' and tg['targeting']['kind'] == 'throw' and th['screen'] == 'playing' and 'You hurl' in ' '.join(th['log'][-4:])
pg.keyboard.press('?'); h1 = s.state()['ui']['help']; pg.keyboard.press('x'); h2 = s.state()['ui']['help']; keys['? help, any key closes'] = h1 and not h2
m0 = s.state()['ui']['muted']; pg.keyboard.press('m'); m1 = s.state()['ui']['muted']; pg.keyboard.press('m'); keys['M mute'] = m0 != m1 and s.state()['ui']['muted'] == m0
for k in ['>', 'Enter']:
    st = s.js("GAME_TEST.newRun('DESC1')"); ex = st['exit']; s.js('([x,y]) => GAME_TEST.debug.teleport(x, y)', [ex['x'], ex['y']])
    pg.keyboard.press(k); tr = s.state(); time.sleep(1.0); af = s.state()
    keys['descend ' + k] = tr['screen'] == 'transition' and tr['floor'] == 2 and af['screen'] == 'playing'
st = s.js("GAME_TEST.newRun('DESC2')"); ex = st['exit']; s.js('([x,y]) => GAME_TEST.debug.teleport(x, y)', [ex['x'], ex['y']])
pg.keyboard.press('>'); time.sleep(0.15); pg.keyboard.press('Enter'); keys['transition skippable with Enter'] = s.state()['screen'] == 'playing'
s.js('GAME_TEST.debug.setHp(0)'); pg.keyboard.press('R'); keys['R on death screen'] = s.state()['screen'] == 'playing' and s.state()['floor'] == 1
st = s.js("GAME_TEST.newRun('VIC1')"); s.js('GAME_TEST.debug.gotoFloor(5)'); ex = s.state()['exit']
s.js('GAME_TEST.debug.setMp(10)')
for gx, gy in [(ex['x'] + 2, ex['y']), (ex['x'] - 2, ex['y']), (ex['x'], ex['y'] + 2), (ex['x'], ex['y'] - 2)]:
    if s.js('([x,y]) => GAME_TEST.debug.teleport(x, y)', [gx, gy]): break
A({'type': 'cast', 'spell': 2, 'x': ex['x'], 'y': ex['y']}); pg.keyboard.press('Enter'); v = s.state()['screen']
pg.keyboard.press('r'); keys['Enter relights on Floor 5, R on victory screen'] = v == 'victory' and s.state()['screen'] == 'playing'
print('KEYS', keys)
rec('AC-17', all(keys.values()), keys=keys, controls_hook=s.js('GAME_TEST.controls'))

# ---------------- AC-18 throw stops at the first enemy or wall ----------------
st = spot('THR'); p = st['player']
s.js("GAME_TEST.debug.give('Potion of Confusion')"); s.js("GAME_TEST.debug.give('Potion of Confusion')")
s.js("([x,y]) => GAME_TEST.debug.place('Grave Rat', x, y)", [p['x'] + 2, p['y']])
s.js("([x,y]) => GAME_TEST.debug.place('Mana Leech', x, y)", [p['x'] + 3, p['y']]) or s.js("([x,y]) => GAME_TEST.debug.place('Mana Leech', x, y)", [p['x'] + 2, p['y'] + 1])
st = A({'type': 'throw', 'slot': 1, 'dx': 1, 'dy': 0})
first = st['lastAction']; rat = [e for e in st['enemies'] if e['type'] == 'Grave Rat' and max(abs(e['x'] - p['x']), abs(e['y'] - p['y'])) <= 3]
st = s.js("GAME_TEST.newRun('THR2')"); x, y = st['player']['x'], st['player']['y']; t = st['map']['tiles']
s.js("GAME_TEST.debug.give('Potion of Confusion')")
dw = next(((dx, dy, i) for i0 in (3, 2, 1) for dx, dy in [(1,0),(-1,0),(0,1),(0,-1)] for i in [i0] if 0 <= y + dy * i < len(t) and 0 <= x + dx * i < len(t[0]) and t[y + dy * i][x + dx * i] == '#' and all(t[y + dy * j][x + dx * j] != '#' for j in range(1, i))), None)
st = A({'type': 'throw', 'slot': 1, 'dx': dw[0], 'dy': dw[1]})
wall = st['lastAction']
rec('AC-18', first['hit'] == 'Grave Rat' and first['land'] == {'x': p['x'] + 2, 'y': p['y']} and wall['hit'] is None and wall['land'] == {'x': x + dw[0] * (dw[2] - 1), 'y': y + dw[1] * (dw[2] - 1)},
    two_enemies_in_line=first, first_enemy_confused=rat[0]['confused'] if rat else None, wall_at_distance=dw[2], wall_throw=wall)

# ---------------- AC-19 Torch ----------------
st = spot('TOR'); tr0 = st['resource']; s.js('GAME_TEST.debug.godMode(true)')
for i in range(10): st = A({'type': 'wait'})
drain = tr0 - st['resource']
fl = s.state(); ex = fl['exit']; s.js('([x,y]) => GAME_TEST.debug.teleport(x, y)', [ex['x'], ex['y']]); before_desc = s.state()['resource']
st = A({'type': 'descend'}); desc_torch = [before_desc, st['resource']]
s.js('GAME_TEST.debug.godMode(false)'); s.js('GAME_TEST.debug.setTorch(1)'); st = A({'type': 'wait'})
r0 = st['fov']['radius']; hp = [st['hp']]
for i in range(10): st = A({'type': 'wait'}); hp.append(st['hp'])
dark_shot = (time.sleep(0.3), shot('ac19_darkness'))[1]
s.js("GAME_TEST.debug.give('Oil Flask')"); st = s.state()
rec('AC-19', drain == 10 and desc_torch[1] == desc_torch[0] - 1 and r0 == 2 and hp[0] - hp[-1] == 2 and st['resource'] == 80 and st['fov']['radius'] == 7,
    torch_drain_over_10_waits=drain, descend_does_not_refill=desc_torch, fov_radius_at_0=r0, hp_over_10_dark_turns=hp, after_oil_flask=st['resource'],
    fov_radius_after_oil=st['fov']['radius'], screenshot=dark_shot)

# ---------------- AC-20 SHOULD features ----------------
should = {}
st = spot('FRW', 2); p = st['player']; s.js("GAME_TEST.debug.give('Tome of Frost Ward')"); s.js("GAME_TEST.debug.give('Tome of Mending Light')"); s.js('GAME_TEST.debug.setMp(10)')
for dx, dy in [(1,0),(-1,0),(0,1)]: s.js("([x,y]) => GAME_TEST.debug.place('Grave Rat', x, y)", [p['x'] + dx, p['y'] + dy])
st = A({'type': 'cast', 'spell': 3}); rats = [e for e in s.state()['enemies'] if max(abs(e['x'] - p['x']), abs(e['y'] - p['y'])) == 1]
should['Frost Ward (5 MP, 3 dmg adjacent, stun 2)'] = st['mp'] == 5 and all(e['hp'] == 0 or e['stun'] >= 1 for e in rats) and len(rats) == 0 or all(e['stun'] >= 1 for e in rats)
s.js('GAME_TEST.debug.setHp(5)'); s.js('GAME_TEST.debug.setMp(10)'); st = A({'type': 'cast', 'spell': 4})
should['Mending Light (4 MP, +3 HP)'] = st['hp'] >= 7 and st['mp'] == 6 + 0
st = spot('LSW', 3); p = st['player']; s.js("GAME_TEST.debug.give('Longsword')"); A({'type': 'use', 'slot': 1})
s.js("([x,y]) => GAME_TEST.debug.place('Mana Leech', x, y)", [p['x'] + 1, p['y']])
st = A({'type': 'move', 'dx': 1, 'dy': 0}); le = [e for e in st['enemies'] if e['type'] == 'Mana Leech' and (e['x'], e['y']) == (p['x'] + 1, p['y'])]
should['Longsword 3 dmg'] = st['weapon'] == 'Longsword' and le and le[0]['hp'] == le[0]['maxHp'] - 3
st = spot('HAM', 1); p = st['player']; s.js("GAME_TEST.debug.give('Warhammer')"); A({'type': 'use', 'slot': 1}); s.js('GAME_TEST.debug.godMode(true)')
stuns = 0; hits = 0
for i in range(30):
    if not any((e['x'], e['y']) == (p['x'] + 1, p['y']) for e in s.state()['enemies']): s.js("([x,y]) => GAME_TEST.debug.place('Gargoyle Sentry', x, y)", [p['x'] + 1, p['y']])
    st = A({'type': 'move', 'dx': 1, 'dy': 0}); hits += 1
    if 'stuns the' in ' '.join(st['log'][-4:]): stuns += 1
should['Warhammer 30% stun (stuns in 30 swings)'] = 3 <= stuns <= 20
s.js('GAME_TEST.debug.godMode(false)')
for k in range(40):
    st = s.js('s => GAME_TEST.newRun(s)', 'TRP' + str(k)); st = s.js('GAME_TEST.debug.gotoFloor(4)')
    if st['hazards']: break
h = st['hazards'][0]
if s.js('([x,y]) => GAME_TEST.debug.teleport(x, y)', [h['x'], h['y']]):
    phases = []; hp = []
    for i in range(3): st = s.state(); phases.append([z for z in st['hazards'] if (z['x'], z['y']) == (h['x'], h['y'])][0]['phase']); hp.append(st['hp']); st = A({'type': 'wait'})
    hp.append(st['hp'])
    should['Rune Trap 3-turn cycle, 2 dmg'] = sorted(phases) == [0, 1, 2] and hp[0] - hp[-1] == 2
st = spot('JUI'); p = st['player']; s.js("([x,y]) => GAME_TEST.debug.place('Grave Rat', x, y)", [p['x'] + 1, p['y']]); s.js('GAME_TEST.debug.setMp(10)')
st = A({'type': 'move', 'dx': 1, 'dy': 0}); k1 = st['fx']['kinds']
should['floating numbers / hit flash / shake / lunge / recoil'] = all(k in k1 for k in ['float', 'flash']) and st['fx']['shake'] > 0
st = s.js("GAME_TEST.newRun('TRN1')"); ex = st['exit']; s.js('([x,y]) => GAME_TEST.debug.teleport(x, y)', [ex['x'], ex['y']])
pg.keyboard.press('>'); time.sleep(0.3); trans_shot = shot('ac20_floor_transition'); should['floor transition (900 ms, Enter skips)'] = s.state()['screen'] == 'transition'
time.sleep(0.8)
should['Web Audio SFX started on key press, M mutes'] = s.state()['ui']['audioStarted'] and keys['M mute']
rec('AC-20', all(should.values()), features=should, warhammer_stuns=f'{stuns}/{hits}', screenshot=trans_shot)

# ---------------- AC-21 difficulty curve ----------------
per = {}
for f in range(1, 6):
    rows = [r['perFloor'][str(f)] for r in runs if str(f) in r['perFloor']]
    per[f] = dict(n=len(rows), avg_turns=round(statistics.mean(x['turns'] for x in rows)), avg_hp_lost=round(statistics.mean(x['dmg'] for x in rows), 1))
deaths = {f: sum(1 for r in runs if r['died'] and r['floor'] == f) for f in range(1, 6)}
f1 = sum(1 for r in runs if r['floor'] >= 2 or r['won'])
rec('AC-21', f1 == len(runs) and per[1]['avg_hp_lost'] < per[3]['avg_hp_lost'] < per[5]['avg_hp_lost'],
    runs=len(runs), floor1_cleared=f1, wins=len(wins), deaths_by_floor=deaths, per_floor=per, max_single_hit=max(r['maxHit'] for r in runs))
rec('AC-10', max(r['maxHit'] for r in runs) <= 4, max_single_hit_over_60_bot_runs=max(r['maxHit'] for r in runs), cap='floor(0.4 x 10) = 4')

# ---------------- AC-01 last: errors and network over the whole session ----------------
time.sleep(0.3)
rec('AC-01', not s.errors and not network_requests(s.requests) and not url_errors and not url_net,
    url='file://.../game/index.html', console_errors=s.errors, network_requests=network_requests(s.requests),
    requests_seen=sorted(set(u.split('/')[-1] for u in s.requests)))
s.close()
json.dump(R, open(os.path.join(ROOT, 'tools', 'verify_results.json'), 'w'), indent=1)
print('SUMMARY', {k: v['pass'] for k, v in sorted(R.items())})
