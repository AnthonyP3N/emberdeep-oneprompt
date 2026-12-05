import sys, json, os
sys.path.insert(0, os.path.dirname(__file__))
from harness import static_checks, Session, network_requests

st = static_checks(); print('static', st['node_check'], st['math_random'], st['ascii_bad'], st['js_lines'])
s = Session()
A = lambda a: s.js('a => GAME_TEST.act(a)', a)
P = lambda k: s.js('k => (GAME_TEST.press(k), GAME_TEST.state())', k)

def open_dir(st):
    t = st['map']['tiles']; x, y = st['player']['x'], st['player']['y']
    for dx, dy in [(1,0),(-1,0),(0,1),(0,-1)]:
        if t[y+dy][x+dx] != '#': return dx, dy

st = s.js("GAME_TEST.newRun('SPELL1')")
# wait: +1 MP, -1 torch
mp0, tr0 = st['mp'], st['resource']
st = A({'type': 'wait'}); print('wait mp', mp0, '->', st['mp'], 'torch', tr0, '->', st['resource'])
# melee +2 MP
s.js('GAME_TEST.debug.setMp(0)')
dx, dy = open_dir(st); p = st['player']
s.js("([x,y]) => GAME_TEST.debug.place('Grave Rat', x, y)", [p['x']+dx, p['y']+dy])
st = A({'type': 'move', 'dx': dx, 'dy': dy}); print('melee mp', st['mp'], st['log'][-2:])
# targeting preview and cancel
s.js('GAME_TEST.debug.setMp(10)'); st0 = s.state()
st = P('1'); print('press 1 ->', st['screen'], st['targeting'])
st = P('Escape'); print('esc ->', st['screen'], 'mp', st['mp'], 'turn same', st['turn'] == st0['turn'])
st = P('2'); print('press 2 ->', st['screen'], st['targeting'])
st = P('Escape'); print('esc ->', st['screen'], 'mp', st['mp'], 'turn same', st['turn'] == st0['turn'])
# cast via keyboard: 1 then Enter
st = P('1'); st = P('Enter'); print('cast bolt', st['screen'], 'mp', st['mp'], 'turn', st['turn'] - st0['turn'], st['log'][-2:])
# shadow step via hook to the farthest valid tile in some direction
st = s.state(); mp = st['mp']
for d in [(1,0),(-1,0),(0,1),(0,-1),(1,1),(-1,-1),(1,-1),(-1,1)]:
    r = A({'type': 'cast', 'spell': 2, 'dx': d[0], 'dy': d[1]})
    if r['lastAction']['ok']: break
print('shadow step', r['lastAction'], 'mp', mp, '->', r['mp'], 'pos', st['player'], '->', r['player'])
# items: disguises differ per seed
names = []
for seed in ['IDA', 'IDB']:
    s.js('s => GAME_TEST.newRun(s)', seed)
    s.js("GAME_TEST.debug.give('Potion of Mend Wounds')"); s.js("GAME_TEST.debug.give('Scroll of Haste')")
    names.append([i['name'] for i in s.state()['inventory']])
print('disguises', names)
# identify by drinking; all 8 effects at 1 HP never kill
deaths = []
for k in ['Mend Wounds','Mana Surge','Stoneskin','Confusion']:
    s.js("GAME_TEST.newRun('SAFE1')"); s.js('GAME_TEST.debug.setHp(1)')
    s.js('n => GAME_TEST.debug.give(n)', 'Potion of ' + k)
    st = A({'type': 'use', 'slot': 1})
    deaths.append((k, st['hp'], st['screen'], st['inventory'], [l for l in st['log'] if 'IDENTIFIED' in l]))
for k in ['Clairvoyance','Haste','Thunderclap','Rust']:
    s.js("GAME_TEST.newRun('SAFE1')"); s.js('GAME_TEST.debug.setHp(1)')
    s.js('n => GAME_TEST.debug.give(n)', 'Scroll of ' + k)
    st = A({'type': 'use', 'slot': 1})
    deaths.append((k, st['hp'], st['screen'], [l for l in st['log'] if 'IDENTIFIED' in l]))
for d in deaths: print('use', d)
# pickup does not identify; throw identifies, stops at first enemy
st = s.js("GAME_TEST.newRun('THROW1')")
s.js("GAME_TEST.debug.give('Potion of Stoneskin')"); s.js("GAME_TEST.debug.give('Potion of Stoneskin')")
print('after pickup known?', s.state()['inventory'])
t = st['map']['tiles']; x, y = st['player']['x'], st['player']['y']
# find a direction with 3 open tiles
for dx, dy in [(1,0),(-1,0),(0,1),(0,-1),(1,1),(-1,1),(1,-1),(-1,-1)]:
    if all(t[y+dy*i][x+dx*i] not in '#' for i in range(1,4)): break
s.js("([x,y]) => GAME_TEST.debug.place('Grave Rat', x, y)", [x+dx*2, y+dy*2])
s.js("([x,y]) => GAME_TEST.debug.place('Mana Leech', x, y)", [x+dx*3, y+dy*3])
st = A({'type': 'throw', 'slot': 1, 'dx': dx, 'dy': dy})
print('throw', st['lastAction'], [i for i in st['inventory']], [e for e in st['enemies'] if e['type'] != 'x'][:3])
# throw at wall
for dx2, dy2 in [(1,0),(-1,0),(0,1),(0,-1)]:
    if t[y+dy2][x+dx2] == '#': break
st = A({'type': 'throw', 'slot': 1, 'dx': dx2, 'dy': dy2}); print('throw wall', st['lastAction'])
# keyboard throw: I, T, 1, direction
s.js("GAME_TEST.debug.give('Potion of Confusion')")
for k in ['i', 't', '1']: st = P(k)
print('throw aim screen', st['screen'], st['targeting'])
st = P('ArrowRight'); print('throw done', st['screen'], st['lastAction'], st['log'][-2:])
# torch: drain, oil, darkness
st = s.js("GAME_TEST.newRun('DARK1')")
s.js('GAME_TEST.debug.setTorch(1)')
st = A({'type': 'wait'}); print('torch', st['resource'], 'fov radius', st['fov']['radius'])
hps = []
for i in range(10):
    st = A({'type': 'wait'}); hps.append(st['hp'])
print('dark hp over 10 waits', hps)
s.js("GAME_TEST.debug.give('Oil Flask')"); st = s.state(); print('oil ->', st['resource'], st['fov']['radius'])
print('errors', s.errors, 'net', network_requests(s.requests))
s.close()
