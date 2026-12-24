
import os, struct, zlib, sys, time

GAME='/storage/emulated/0/Android/data/org.ppsspp.ppsspp/files/PSP/GAME/ruyuepsp'
SRC=os.path.join(GAME,'data.xp3')
DST=os.path.join(GAME,'data.xp3.new')
PATCH='/data/local/tmp/ruyue_patch'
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
NEWFILE=('script\\psp_pad.ks','script_psp_pad.ks')

t0=time.time()
with open(SRC,'rb') as f:
    magic=f.read(11)
    assert magic==b'XP3\r\n \n\x1a\x8bg\x01', magic
    idx_off=struct.unpack('<Q',f.read(8))[0]
    f.seek(idx_off)
    fv=f.read(1)[0]
    if fv==1:
        cz,uz=struct.unpack('<QQ',f.read(16))
        raw=zlib.decompress(f.read(cz))
    elif fv==0:
        uz=struct.unpack('<Q',f.read(8))[0]
        raw=f.read(uz)
    else:
        raise SystemExit('bad index flag')
entries=[]
pos=0
while pos+12<=len(raw):
    tag=raw[pos:pos+4]; clen=struct.unpack_from('<Q',raw,pos+4)[0]
    body=raw[pos+12:pos+12+clen]; pos+=12+clen
    if tag!=b'File': continue
    sp=0; info=None; segs=[]; adlr=0
    while sp+12<=len(body):
        st=body[sp:sp+4]; sl=struct.unpack_from('<Q',body,sp+4)[0]
        sb=body[sp+12:sp+12+sl]; sp+=12+sl
        if st==b'info':
            flags,orig,pack,nl=struct.unpack_from('<IQQH',sb,0)
            nameb=sb[22:22+nl*2]
            info=(flags,orig,pack,nameb)
        elif st==b'segm':
            for o in range(0,len(sb)-27,28):
                sf,so,sor,spk=struct.unpack_from('<IQQQ',sb,o)
                segs.append((sf,so,sor,spk))
        elif st==b'adlr':
            adlr=struct.unpack_from('<I',sb,0)[0]
    entries.append((info,segs,adlr))
print('entries',len(entries), flush=True)

def chunk(tag, body):
    return tag + struct.pack('<Q',len(body)) + body

DROP=set()
_dp=os.path.join(PATCH,'drop.txt')
if os.path.exists(_dp):
    DROP=set(x.strip() for x in open(_dp) if x.strip())
pat={}
BULK={}
_bp=os.path.join(PATCH,'bulk.txt')
if os.path.exists(_bp):
    for _l in open(_bp):
        _l=_l.rstrip('\n')
        if '|' not in _l: continue
        _k,_v=_l.split('|',1)
        BULK[_k]=_v
for k,v in MAP.items():
    d=open(os.path.join(PATCH,v),'rb').read()
    assert d[:2]==b'\xff\xfe', v
    pat[k]=d

with open(SRC,'rb') as src, open(DST,'wb') as dst:
    dst.write(magic); dst.write(b'\0'*8)
    out_index=[]
    n_mod=0
    for i,(info,segs,adlr) in enumerate(entries):
        flags,orig,pack,nameb=info
        name=nameb.decode('utf-16le')
        if name in DROP: continue
        if name in pat:
            data=pat[name]; n_mod+=1
        elif name in BULK:
            data=open(BULK[name],'rb').read(); n_mod+=1
        elif flags & 0x80000000:
            raise SystemExit('encrypted unsupported: '+name)
        else:
            parts=[]
            for sf,so,sor,spk in segs:
                src.seek(so); b=src.read(spk)
                if sf & 7: b=zlib.decompress(b)
                parts.append(b)
            data=b''.join(parts)
        off=dst.tell()
        dst.write(data)
        n=len(data)
        infb=struct.pack('<IQQH',0,n,n,len(nameb)//2)+nameb
        segb=struct.pack('<IQQQ',0,off,n,n)
        adlrb=struct.pack('<I',adlr)
        body=chunk(b'info',infb)+chunk(b'segm',segb)+chunk(b'adlr',adlrb)
        out_index.append(chunk(b'File',body))
        if i%500==0: print('  ..',i, round(time.time()-t0,1), flush=True)
    print('modified entries replaced:',n_mod, flush=True)
    nm,fn=NEWFILE
    _existing=set(e[0][3].decode('utf-16le') for e in entries)
    if nm in _existing:
        nm=None
    if nm is not None:
        data=open(os.path.join(PATCH,fn),'rb').read()
        nameb=nm.encode('utf-16le')
        off=dst.tell(); dst.write(data); n=len(data)
        adlr=zlib.adler32(data)&0xffffffff
        infb=struct.pack('<IQQH',0,n,n,len(nameb)//2)+nameb
        segb=struct.pack('<IQQQ',0,off,n,n)
        body=chunk(b'info',infb)+chunk(b'segm',segb)+chunk(b'adlr',struct.pack('<I',adlr))
        out_index.append(chunk(b'File',body))
    # extra files (manifest extra/extra.txt)
    manif=os.path.join(PATCH,'extra.txt')
    _existnames=set(e[0][3].decode('utf-16le') for e in entries)
    if os.path.exists(manif):
        for line in open(manif).read().splitlines():
            line=line.strip()
            if not line or '|' not in line: continue
            xname, lfile = line.split('|',1)
            if xname in _existnames: continue
            fp=os.path.join(PATCH,'extra',lfile)
            data=open(fp,'rb').read()
            nameb=xname.encode('utf-16le')
            off=dst.tell(); dst.write(data); n=len(data)
            adlr=zlib.adler32(data)&0xffffffff
            infb=struct.pack('<IQQH',0,n,n,len(nameb)//2)+nameb
            segb=struct.pack('<IQQQ',0,off,n,n)
            body=chunk(b'info',infb)+chunk(b'segm',segb)+chunk(b'adlr',struct.pack('<I',adlr))
            out_index.append(chunk(b'File',body))
            print('extra added:', xname, n, flush=True)
    idx=b''.join(out_index)
    cz=zlib.compress(idx,6)
    new_off=dst.tell()
    dst.write(bytes([1])); dst.write(struct.pack('<QQ',len(cz),len(idx))); dst.write(cz)
    dst.seek(11); dst.write(struct.pack('<Q',new_off))
    dst.flush(); os.fsync(dst.fileno())
print('DONE', new_off, len(cz), len(idx), 'size', os.path.getsize(DST), 'sec', round(time.time()-t0,1), flush=True)
