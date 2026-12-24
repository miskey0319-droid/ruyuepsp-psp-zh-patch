
import struct, zlib, os, io, sys
from PIL import Image
G='/storage/emulated/0/Android/data/org.ppsspp.ppsspp/files/PSP/GAME/ruyuepsp'
EXTRA='/data/local/tmp/ruyue_patch/extra'
os.makedirs(EXTRA, exist_ok=True)
f=open(G+'/data.xp3','rb'); f.read(11); off=struct.unpack('<Q',f.read(8))[0]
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
pfx=('bgimage\\','bgimage_l\\','evimage\\','evimage_l\\')
names=[n for n in ents if n.endswith('.png') and n.startswith(pfx)]
print('targets',len(names), flush=True)
extra_lines=[]; drop_lines=[]; keep=[]; tb=0; ta=0; n=0
for name in names:
    data=read(name)
    im=Image.open(io.BytesIO(data))
    if im.mode=='RGBA':
        amin=im.getchannel('A').getextrema()[0]
    else: amin=255
    if amin < 250:
        keep.append((name,amin)); continue
    fn='%04d.jpg'%n; n+=1
    outp=os.path.join(EXTRA,fn)
    im.convert('RGB').save(outp,'JPEG',quality=90)
    jname=name[:-4]+'.jpg'
    extra_lines.append(jname+'|'+fn)
    drop_lines.append(name)
    tb+=len(data); ta+=os.path.getsize(outp)
print('converted',len(extra_lines),'kept_png',len(keep),'before MB',tb//1048576,'after MB',ta//1048576, flush=True)
print('kept sample',keep[:10], flush=True)
open('/data/local/tmp/ruyue_patch/extra.txt','w',encoding='utf-8').write('\n'.join(extra_lines)+'\n')
open('/data/local/tmp/ruyue_patch/drop.txt','w',encoding='utf-8').write('\n'.join(drop_lines)+'\n')
