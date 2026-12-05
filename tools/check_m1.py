import sys, time, json
sys.path.insert(0, __import__('os').path.dirname(__file__))
from harness import static_checks, Session, network_requests

print('static', json.dumps(static_checks()))
s = Session()
gen = s.js('''() => {
  const out = {fail: [], minDist: 99, seeds: 0, floorsSame: true, diff: false, attempts: 0};
  const sig = (seed) => { const r = []; GAME_TEST.newRun(seed); for (let n=1;n<=5;n++){ const st = GAME_TEST.debug.gotoFloor(n); r.push(st.map.tiles.join('|') + JSON.stringify(st.enemies.map(e=>[e.type,e.x,e.y]))); } return r.join('##'); };
  out.floorsSame = sig('ABC123') === sig('ABC123');
  out.diff = sig('ABC123') !== sig('XYZ789');
  for (let s = 0; s < 30; s++) {
    const seed = 'T' + s * 7919;
    GAME_TEST.newRun(seed);
    for (let n = 1; n <= 5; n++) {
      const st = GAME_TEST.debug.gotoFloor(n);
      const t = st.map.tiles, W = st.map.cols, H = st.map.rows;
      const seen = new Set([st.player.x + ',' + st.player.y]); const q = [[st.player.x, st.player.y]];
      while (q.length) { const [x, y] = q.shift(); for (let dx=-1;dx<=1;dx++) for (let dy=-1;dy<=1;dy++) { const nx=x+dx, ny=y+dy; if (nx<0||ny<0||nx>=W||ny>=H) continue; if (t[ny][nx]==='#') continue; if (dx&&dy&&t[y][nx]==='#'&&t[ny][x]==='#') continue; const k=nx+','+ny; if (!seen.has(k)) { seen.add(k); q.push([nx,ny]); } } }
      if (!seen.has(st.exit.x + ',' + st.exit.y)) out.fail.push(seed + ' F' + n + ' exit');
      for (const e of st.enemies) { const d = Math.max(Math.abs(e.x - st.player.x), Math.abs(e.y - st.player.y)); out.minDist = Math.min(out.minDist, d); }
      if (n === 5 && !st.enemies.some(e => e.type === 'Heart Warden')) out.fail.push(seed + ' no warden');
      if ((n === 5) !== (st.exit.kind === 'core')) out.fail.push(seed + ' exit kind');
    }
    out.seeds++;
  }
  return out;
}''')
print('gen', json.dumps(gen))
# one key = one turn, movement and melee
st = s.js("GAME_TEST.newRun('MOVE1')")
t0 = st['turn']
moved = None
for dx, dy in [(1,0),(-1,0),(0,1),(0,-1),(1,1),(-1,-1)]:
    r = s.js('a => GAME_TEST.act(a)', {'type': 'move', 'dx': dx, 'dy': dy})
    if r['lastAction']['ok']:
        moved = (dx, dy, r['turn'] - t0); break
print('move', moved)
p = s.state()['player']
ok = s.js("([x,y]) => GAME_TEST.debug.place('Grave Rat', x, y)", [p['x']+1, p['y']]) or s.js("([x,y]) => GAME_TEST.debug.place('Grave Rat', x, y)", [p['x']-1, p['y']])
print('placed', ok)
before = s.state()
rat = [e for e in before['enemies'] if abs(e['x']-p['x'])<=1 and abs(e['y']-p['y'])<=1][0]
r = s.js('a => GAME_TEST.act(a)', {'type': 'move', 'dx': rat['x']-p['x'], 'dy': rat['y']-p['y']})
print('melee log', r['log'][-3:], 'hp', r['hp'])
# death and restart
s.js('GAME_TEST.debug.setHp(1)')
for i in range(5):
    st = s.js("GAME_TEST.act({type:'wait'})")
    if st['screen'] == 'dead': break
print('after waits', st['screen'], st['cause'])
t = time.time(); st = s.js("(GAME_TEST.press('r'), GAME_TEST.state())"); dt = time.time() - t
print('restart', st['screen'], st['floor'], st['hp'], st['seed'], round(dt, 3))
# victory
s.js("GAME_TEST.newRun('WIN1')"); st = s.js('GAME_TEST.debug.gotoFloor(5)')
print('f5 exit', st['exit'])
time.sleep(0.3)
print('errors', s.errors, 'net', network_requests(s.requests))
s.close()
