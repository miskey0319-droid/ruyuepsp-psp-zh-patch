
import struct, zlib, os, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
G='/storage/emulated/0/Android/data/org.ppsspp.ppsspp/files/PSP/GAME/ruyuepsp'
BASE='/data/local/tmp/audio_conv'
os.makedirs(BASE+'/in', exist_ok=True); os.makedirs(BASE+'/out', exist_ok=True)
f=open(G+'/data.xp3.bak','rb'); f.read(11); off=struct.unpack('<Q',f.read(8))[0]
f.seek(off); fv=f.read(1)[0]
cz,uz=struct.unpack('<QQ',f.read(16)); raw=zlib.decompress(f.read(cz))
pos=0; ents={}
while pos+12<=len(raw):
    tag=raw[pos:pos+4]; clen=struct.unpack_from('<Q',raw,pos+4)[0]
    body=raw[pos+12:pos+12+clen]; pos+=12+clen
    if tag!=b'File': continue
    sp=0; name=''; segs=[]
    while sp+12<=len(body):
        st=body[sp:sp+4]; sl=struct.unpack_from('<Q',body,sp+4)[0]
        sb=body[sp+12:sp+12+sl]; sp+=12+sl
        if st==b'info':
            flags,orig,pack,nl=struct.unpack_from('<IQQH',sb,0); name=sb[22:22+nl*2].decode('utf-16le')
        elif st==b'segm':
            for o in range(0,len(sb)-27,28):
                sf,so,sor,spk=struct.unpack_from('<IQQQ',sb,o); segs.append((sf,so,sor,spk))
    ents[name]=segs
def read(name):
    out=b''
    for sf,so,sor,spk in ents[name]:
        f.seek(so); b=f.read(spk)
        if sf&7: b=zlib.decompress(b)
        out+=b
    return out
names=[n for n in ents if n.lower().endswith('.ogg') and (n.startswith('voice\\') or n.startswith('sound\\') or n.startswith('se\\'))]
print('targets', len(names), flush=True)
import json
mapping={}
for i,n in enumerate(names):
    src=BASE+'/in/%d.ogg'%i; dst=BASE+'/out/%d.ogg'%i
    open(src,'wb').write(read(n))
    mapping[n]=(src,dst)
json.dump(mapping, open(BASE+'/map.json','w'))
print('extracted', flush=True)
# timing sample
t0=time.time()
for i in range(10):
    n=names[i]; src,dst=mapping[n]
    subprocess.run(['ffmpeg','-y','-hide_banner','-loglevel','error','-i',src,'-ac','1','-ar','22050','-c:a','libvorbis','-q:a','4',dst],check=True)
print('10 files in %.2fs'%(time.time()-t0), flush=True)
