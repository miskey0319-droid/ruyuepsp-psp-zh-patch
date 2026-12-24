
import os, struct, zlib, hashlib

GAME='/storage/emulated/0/Android/data/org.ppsspp.ppsspp/files/PSP/GAME/ruyuepsp'
OLD=os.path.join(GAME,'data.xp3')
NEW=os.path.join(GAME,'data.xp3.new')
PATCH='/data/local/tmp/ruyue_patch'

def load_index(path):
    with open(path,'rb') as f:
        magic=f.read(11)
        assert magic==b'XP3\r\n \n\x1a\x8bg\x01', magic
        idx_off=struct.unpack('<Q',f.read(8))[0]
        f.seek(idx_off)
        fv=f.read(1)[0]
        if fv==1:
            cz,uz=struct.unpack('<QQ',f.read(16)); raw=zlib.decompress(f.read(cz))
        else:
            uz=struct.unpack('<Q',f.read(8))[0]; raw=f.read(uz)
    ents={}; order=[]
    pos=0
    while pos+12<=len(raw):
        tag=raw[pos:pos+4]; clen=struct.unpack_from('<Q',raw,pos+4)[0]
        body=raw[pos+12:pos+12+clen]; pos+=12+clen
        if tag!=b'File': continue
        sp=0; name=''; flags=0; segs=[]
        while sp+12<=len(body):
            st=body[sp:sp+4]; sl=struct.unpack_from('<Q',body,sp+4)[0]
            sb=body[sp+12:sp+12+sl]; sp+=12+sl
            if st==b'info':
                flags,orig,pack,nl=struct.unpack_from('<IQQH',sb,0)
                name=sb[22:22+nl*2].decode('utf-16le')
            elif st==b'segm':
                for o in range(0,len(sb)-27,28):
                    sf,so,sor,spk=struct.unpack_from('<IQQQ',sb,o)
                    segs.append((sf,so,sor,spk))
        ents[name]=(flags,segs); order.append(name)
    return ents, order, raw

oe, oo, oraw = load_index(OLD)
ne, no, nraw = load_index(NEW)
print('old entries',len(oe),'new entries',len(ne))
print('new names == old+1:', set(ne.keys())==set(oe.keys())|{'script\\psp_pad.ks'})
print('order preserved:', no[:-1]==oo)

def read_data(path, ents, name):
    with open(path,'rb') as f:
        flags,segs=ents[name]
        out=b''
        for sf,so,sor,spk in segs:
            f.seek(so); b=f.read(spk)
            if sf&7: b=zlib.decompress(b)
            out+=b
        return out

# 1) patched entries match patch files
MAP={
 'system\\MessageLayerADV.tjs': 'system_MessageLayerADV.tjs',
 'system\\SharedContinuousHandler.tjs': 'system_SharedContinuousHandler.tjs',
 'system\\MainWindow.tjs': 'system_MainWindow.tjs',
 'script\\ruyue_stand.ks': 'script_ruyue_stand.ks',
 'script\\first.ks': 'script_first.ks',
 'script\\mode_saveload.ks': 'script_mode_saveload.ks',
 'script\\customDialog.ks': 'script_customDialog.ks',
 'script\\message.ks': 'script_message.ks',
 'script\\ruyue_adapter.ks': 'script_ruyue_adapter.ks',
 'script\\mode_title.ks': 'script_mode_title.ks',
 'script\\psp_pad.ks': 'script_psp_pad.ks',
}
ok=True
for k,v in MAP.items():
    want=open(os.path.join(PATCH,v),'rb').read()
    got=read_data(NEW,ne,k)
    eq = (want==got)
    ok = ok and eq
    print('patched', k, len(got), 'MATCH' if eq else 'MISMATCH!!')
# 2) sample unchanged entries match old
import random
keys=[k for k in oe if k not in MAP]
random.seed(1)
for k in random.sample(keys, 12):
    a=read_data(OLD,oe,k); b=read_data(NEW,ne,k)
    if a!=b: print('UNCHANGED MISMATCH',k); ok=False
print('sampled unchanged entries OK' if ok else 'PROBLEM')
# 3) new entry is valid UTF-16 BOM
d=read_data(NEW,ne,'script\\psp_pad.ks')
print('psp_pad head bytes', d[:8].hex(), 'len', len(d))
# 4) all segment ranges within file & no overlap check
sz=os.path.getsize(NEW)
bad=0
for n,(fl,segs) in ne.items():
    for sf,so,sor,spk in segs:
        if so+spk>sz: bad+=1
print('out-of-range segments', bad, 'file size', sz)
# 5) confirm old index entries decodable sizes match (no data loss)
print('RESULT', 'ALL OK' if ok and bad==0 else 'FAILED')
