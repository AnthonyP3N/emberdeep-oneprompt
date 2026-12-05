import sys, os, json, statistics
sys.path.insert(0, os.path.dirname(__file__))
from harness import Session, network_requests
N = int(sys.argv[1]) if len(sys.argv) > 1 else 30
bot = open(os.path.join(os.path.dirname(__file__), 'bot.js')).read()
s = Session()
res = []
for i in range(N):
    res.append(s.js(bot, 'BOT' + str(i * 31 + 7)))
wins = sum(r['won'] for r in res)
f1 = sum(1 for r in res if r['floor'] >= 2 or r['won'])
print('runs', N, 'wins', wins, 'cleared F1', f1, 'maxHit', max(r['maxHit'] for r in res))
print('deaths by floor', {f: sum(1 for r in res if r['died'] and r['floor'] == f) for f in range(1, 6)})
print('causes', sorted({r['died'] for r in res if r['died']}))
for f in range(1, 6):
    rows = [r['perFloor'][str(f)] for r in res if str(f) in r['perFloor']]
    if rows:
        print('floor', f, 'n', len(rows), 'avg turns', round(statistics.mean(x['turns'] for x in rows)), 'avg dmg', round(statistics.mean(x['dmg'] for x in rows), 1), 'avg torch left', round(statistics.mean(x['torch'] for x in rows)))
print('win turns', sorted(r['turns'] for r in res if r['won']))
json.dump(res, open(os.path.join(os.path.dirname(__file__), 'bot_results.json'), 'w'), indent=1)
print('errors', s.errors[:5], 'net', network_requests(s.requests))
s.close()
