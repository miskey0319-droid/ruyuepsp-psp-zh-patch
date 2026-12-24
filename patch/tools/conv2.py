
import json, os, subprocess, time
from concurrent.futures import ThreadPoolExecutor
BASE='/data/local/tmp/audio_conv'
m=json.load(open(BASE+'/map.json'))
items=[(n,v[0],v[1]) for n,v in m.items()]
todo=[(n,s,d) for (n,s,d) in items if not (os.path.exists(d) and os.path.getsize(d)>200)]
# the 10 sample outputs exist already
print('todo', len(todo), flush=True)
def conv(it):
    n,s,d=it
    r=subprocess.run(['ffmpeg','-y','-hide_banner','-loglevel','error','-i',s,'-ac','1','-ar','22050','-c:a','libvorbis','-q:a','4',d],capture_output=True)
    if r.returncode!=0 or not os.path.exists(d) or os.path.getsize(d)<100:
        return (n,'FAIL', r.stderr.decode('utf-8','replace')[:200])
    return (n,'OK','')
t0=time.time(); done=0; fails=[]
with ThreadPoolExecutor(8) as ex:
    for n,st,err in ex.map(conv, todo, chunksize=8):
        done+=1
        if st!='OK': fails.append((n,err))
        if done%200==0: print(done, round(time.time()-t0,1), flush=True)
print('DONE', done, 'fails', len(fails), 'sec', round(time.time()-t0,1), flush=True)
for f in fails[:10]: print('FAIL', f, flush=True)
