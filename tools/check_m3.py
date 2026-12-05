import sys, json, os, time
sys.path.insert(0, os.path.dirname(__file__))
from harness import static_checks, Session, network_requests

st = static_checks(); print('static', st['node_check'], st['math_random'], st['ascii_bad'], st['js_lines'])
s = Session()
A = lambda a: s.js('a => GAME_TEST.act(a)', a)

def open_room(seed='ENEMY1', floor=1, need=3):
    """Run until we stand somewhere with `need` open tiles to the right on one row."""
    s.js('s => GAME_TEST.newRun(s)', seed)
    st = s.js('n => GAME_TEST.debug.gotoFloor(n)', floor)
    s.js('GAME_TEST.debug.godMode(false)')
    # kill / remove all enemies for a clean test: move them far by teleport is not possible; use a fresh floor-1 start (no enemies within 6)
    return st

def line_dir(st, n):
    t = st['map']['tiles']; x, y = st['player']['x'], st['player']['y']
    for dx, dy in [(1,0),(-1,0),(0,1),(0,-1)]:
        if all(0 <= y+dy*i < len(t) and 0 <= x+dx*i < len(t[0]) and t[y+dy*i][x+dx*i] == '.' for i in range(1, n+1)):
            return dx, dy
    return None

def find_spot(seed, floor, n):
    for k in range(40):
        st = open_room(seed + str(k), floor)
        d = line_dir(st, n)
        if d: return st, d
    raise SystemExit('no spot')

# --- Grave Rat walks toward the player
st, (dx, dy) = find_spot('RAT', 1, 4)
p = st['player']
s.js("([x,y]) => GAME_TEST.debug.place('Grave Rat', x, y)", [p['x']+dx*4, p['y']+dy*4])
st = A({'type': 'wait'}); r = [e for e in st['enemies'] if e['type']=='Grave Rat' and abs(e['x']-p['x'])+abs(e['y']-p['y'])<=4]
print('rat after 1 wait at distance', max(abs(r[0]['x']-p['x']), abs(r[0]['y']-p['y'])))

# --- Warded Wisp ignores melee until a spell hits
st, (dx, dy) = find_spot('WISP', 2, 2)
p = st['player']; s.js('GAME_TEST.debug.setMp(10)')
s.js("([x,y]) => GAME_TEST.debug.place('Warded Wisp', x, y)", [p['x']+dx, p['y']+dy])
w = lambda st: [e for e in st['enemies'] if e['type']=='Warded Wisp' and e['x']==p['x']+dx and e['y']==p['y']+dy]
st = A({'type': 'move', 'dx': dx, 'dy': dy}); print('wisp after melee hp', w(st)[0]['hp'], 'mp', st['mp'], st['log'][-3])
st = A({'type': 'cast', 'spell': 1, 'dx': dx, 'dy': dy}); print('wisp after bolt', w(st), [l for l in st['log'] if 'ward' in l][-1:])
st = A({'type': 'move', 'dx': dx, 'dy': dy}); print('wisp after 2nd melee', w(st), st['log'][-3:])

# --- Mana Leech drains 2 MP per bite
st, (dx, dy) = find_spot('LEECH', 3, 2)
p = st['player']; s.js('GAME_TEST.debug.setMp(8)')
s.js("([x,y]) => GAME_TEST.debug.place('Mana Leech', x, y)", [p['x']+dx, p['y']+dy])
st = A({'type': 'wait'}); print('leech: mp 8 +1 wait ->', st['mp'], 'hp', st['hp'], st['log'][-1])

# --- Gargoyle: stationary, telegraphs lane, fires next turn; dodge works
st, (dx, dy) = find_spot('GARG', 4, 5)
p = st['player']
s.js("([x,y]) => GAME_TEST.debug.place('Gargoyle Sentry', x, y)", [p['x']+dx*5, p['y']+dy*5])
hp0 = st['hp']
st = A({'type': 'wait'}); g = [e for e in st['enemies'] if e['type']=='Gargoyle Sentry' and e['x']==p['x']+dx*5][0]
tele = s.js("() => { const st = GAME_TEST.state(); return st.telegraphs; }")
print('garg locked lane:', tele, 'hp', st['hp'])
st = A({'type': 'wait'}); print('stay in lane -> hp', hp0, '->', st['hp'], st['log'][-1])
print('garg still at its post?', any(e['type']=='Gargoyle Sentry' and (e['x'],e['y'])==(g['x'],g['y']) for e in st['enemies']))
# dodge: wait for cooldown, re-lock, then step out
for i in range(4):
    st = A({'type': 'wait'})
    if s.js('() => GAME_TEST.state().telegraphs.length'): break
pdx, pdy = (dy, dx)  # perpendicular
hpb = st['hp']
stp = A({'type': 'move', 'dx': pdx, 'dy': pdy})
if not stp['lastAction']['ok']: stp = A({'type': 'move', 'dx': -pdx, 'dy': -pdy})
print('dodge: moved', stp['lastAction']['ok'], 'hp', hpb, '->', stp['hp'], stp['log'][-3:])

# --- Heart Warden: 2-turn telegraph, slam 4, stagger; kill opens seals; relight wins
s.js("GAME_TEST.newRun('BOSS1')"); st = s.js('GAME_TEST.debug.gotoFloor(5)')
s.js('GAME_TEST.debug.godMode(true)')
wd = [e for e in st['enemies'] if e['type']=='Heart Warden'][0]; ex = st['exit']
print('warden', wd, 'exit', ex, 'seals', sum(r.count('+') for r in st['map']['tiles']))
# walk the knight next to the warden using BFS on the map
def path_to(st, gx, gy, adj=False):
    t = st['map']['tiles']; W, H = st['map']['cols'], st['map']['rows']
    sx, sy = st['player']['x'], st['player']['y']; prev = {(sx,sy): None}; q = [(sx,sy)]
    occ = set()
    while q:
        x, y = q.pop(0)
        if (adj and max(abs(x-gx), abs(y-gy)) == 1) or (x, y) == (gx, gy):
            out = []
            while prev[(x,y)]: px, py = prev[(x,y)]; out.append((x-px, y-py)); x, y = px, py
            return out[::-1]
        for ddx in (-1,0,1):
            for ddy in (-1,0,1):
                nx, ny = x+ddx, y+ddy
                if (ddx or ddy) and 0<=nx<W and 0<=ny<H and t[ny][nx] not in '#+' and (nx,ny) not in prev and (nx,ny) not in occ:
                    if ddx and ddy and t[y][nx]=='#' and t[ny][x]=='#': continue
                    prev[(nx,ny)] = (x,y); q.append((nx,ny))
    return None
seen_windup = None
for step in range(200):
    st = s.state(); wd = [e for e in st['enemies'] if e['type']=='Heart Warden']
    if not wd: break
    wd = wd[0]
    tl = st['telegraphs']
    sl = [t for t in tl if t['kind']=='slam']
    if sl and seen_windup is None: seen_windup = (st['turn'], len(sl), sl[0], wd)
    adjE = [e for e in st['enemies'] if max(abs(e['x']-st['player']['x']), abs(e['y']-st['player']['y'])) == 1]
    if adjE and adjE[0]['warded']:
        s.js('GAME_TEST.debug.setMp(10)')
        A({'type': 'cast', 'spell': 1, 'dx': adjE[0]['x']-st['player']['x'], 'dy': adjE[0]['y']-st['player']['y']})
    elif adjE:
        A({'type': 'move', 'dx': adjE[0]['x']-st['player']['x'], 'dy': adjE[0]['y']-st['player']['y']})
    else:
        pth = path_to(st, wd['x'], wd['y'], adj=True)
        A({'type': 'move', 'dx': pth[0][0], 'dy': pth[0][1]} if pth else {'type': 'wait'})
st = s.state()
print('first windup seen', seen_windup, 'player', st['player'], 'steps', step)
print('warden dead?', not any(e['type']=='Heart Warden' for e in st['enemies']), 'seals left', sum(r.count('+') for r in st['map']['tiles']), 'maxHit', st['maxHitTaken'])
pth = path_to(st, ex['x'], ex['y'])
for d in pth: st = A({'type': 'move', 'dx': d[0], 'dy': d[1]})
st = A({'type': 'descend'}); print('relight ->', st['screen'], st['log'][-1])

# --- Shadow Step bypass with the Warden alive
def goto(gx, gy, limit=300):
    for i in range(limit):
        st = s.state()
        if (st['player']['x'], st['player']['y']) == (gx, gy): return st
        adjE = [e for e in st['enemies'] if max(abs(e['x']-st['player']['x']), abs(e['y']-st['player']['y'])) == 1 and e['type'] != 'Heart Warden']
        if adjE and adjE[0]['warded']:
            s.js('GAME_TEST.debug.setMp(10)'); A({'type': 'cast', 'spell': 1, 'dx': adjE[0]['x']-st['player']['x'], 'dy': adjE[0]['y']-st['player']['y']}); continue
        if adjE:
            A({'type': 'move', 'dx': adjE[0]['x']-st['player']['x'], 'dy': adjE[0]['y']-st['player']['y']}); continue
        pth = path_to(st, gx, gy)
        if not pth: return st
        A({'type': 'move', 'dx': pth[0][0], 'dy': pth[0][1]})
    return s.state()
s.js("GAME_TEST.newRun('BOSS2')"); st = s.js('GAME_TEST.debug.gotoFloor(5)'); s.js('GAME_TEST.debug.godMode(true)')
ex = st['exit']
for gx, gy in [(ex['x']+2, ex['y']), (ex['x']-2, ex['y']), (ex['x'], ex['y']+2), (ex['x'], ex['y']-2)]:
    if st['map']['tiles'][gy][gx] in '.^':
        if s.js('([x,y]) => GAME_TEST.debug.teleport(x, y)', [gx, gy]): break
s.js('GAME_TEST.debug.setMp(10)')
st = A({'type': 'cast', 'spell': 2, 'x': ex['x'], 'y': ex['y']}); print('step onto altar', st['lastAction']['ok'], st['player'], ex, 'warden alive', any(e['type']=='Heart Warden' for e in st['enemies']))
st = A({'type': 'descend'}); print('bypass relight ->', st['screen'])
# --- Rune Trap cycle
for k in range(30):
    st = s.js('s => GAME_TEST.newRun(s)', 'TRAP' + str(k)); st = s.js('GAME_TEST.debug.gotoFloor(4)')
    if st['hazards']: break
tr = st['hazards'][0]; s.js('GAME_TEST.debug.godMode(false)')
print('trap', tr)
# --- weapons via give/use
s.js("GAME_TEST.newRun('WEAP1')")
for wpn in ['Longsword', 'Warhammer', 'Rapier', 'Bloodthorn Blade']:
    s.js('n => GAME_TEST.debug.give(n)', wpn)
inv = s.state()['inventory']; print('weapons in pack', [(i['slot'], i['name']) for i in inv])
st = A({'type': 'use', 'slot': 1}); print('equip ->', st['weapon'])
print('errors', s.errors, 'net', network_requests(s.requests))
s.close()
