
import json, os
BASE='/data/local/tmp/audio_conv'
m=json.load(open(BASE+'/map.json'))
lines=[]
tot_in=tot_out=0
for n,(s,d) in m.items():
    if not os.path.exists(d): raise SystemExit('missing '+d)
    lines.append(n+'|'+d)
    tot_in+=os.path.getsize(s); tot_out+=os.path.getsize(d)
open('/data/local/tmp/ruyue_patch/bulk.txt','w',encoding='utf-8').write('\n'.join(lines)+'\n')
print('bulk entries', len(lines), 'in MB', tot_in//1048576, 'out MB', tot_out//1048576)
