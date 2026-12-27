import json,sys
# preview times: for every beat a few moments (after each line start and near the end)
c=json.load(open(sys.argv[1]+'/cues.json'));B=[b for s in c['sections'] for b in s['beats']]
out=[]
for i,b in enumerate(B):
    e=B[i+1]['start'] if i+1<len(B) else c['duration']
    L=b['lines'];ts=[(l['start']+l['end'])/2+.3 for l in L] if len(L)>1 else [b['start']+(e-b['start'])*.45]
    ts.append(e-.25)
    for t in ts[-4:] if len(ts)>4 else ts: out.append(f'{t:.2f}')
print(' '.join(out))
