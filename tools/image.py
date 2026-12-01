#!/usr/bin/env python3
"""Validate legacy Android boot images and transplant a TWRP ramdisk onto the A136B stock frame."""
import argparse, gzip, hashlib, json, lzma, struct, subprocess, tarfile, io
from pathlib import Path
LIMIT=41943040
MARK=b'SEANDROIDENFORCE'
PARTS=('kernel','ramdisk','second','dtbo','dtb')
def align(n,p): return (n+p-1)//p*p
def u32(b,o): return struct.unpack_from('<I',b,o)[0]
def parse(b):
    if b[:8]!=b'ANDROID!' or len(b)<1660: raise ValueError('not a legacy Android boot image')
    v,p=u32(b,40),u32(b,36)
    if v not in (0,1,2) or p not in (2048,4096,8192,16384): raise ValueError('unsupported header/page')
    sizes=[u32(b,8),u32(b,16),u32(b,24),u32(b,1632) if v>=1 else 0,u32(b,1648) if v==2 else 0]
    off=p; parts={}
    for name,n in zip(PARTS,sizes):
        if name=='dtbo' and n and struct.unpack_from('<Q',b,1636)[0]!=off: raise ValueError('invalid recovery DTBO offset')
        if off+n>len(b): raise ValueError('truncated '+name)
        parts[name]=b[off:off+n]; off+=align(n,p)
    if off>len(b): raise ValueError('truncated padding')
    return v,p,b[:p],parts,b[off:]
def raw_ramdisk(b):
    if b[:2]==b'\x1f\x8b': return gzip.decompress(b)
    if b[:4] in (b'\x02\x21\x4c\x18',b'\x04\x22\x4d\x18'): return subprocess.run(['lz4','-dc'],input=b,stdout=subprocess.PIPE,check=True).stdout
    if b[:6]==b'\xfd7zXZ\0' or b[:3]==b'\x5d\0\0': return lzma.decompress(b)
    if b[:6] in (b'070701',b'070702'): return b
    raise ValueError('unsupported ramdisk compression')
def cpio(raw):
    i=0; entries={}
    while i+110<=len(raw) and raw[i:i+6] in (b'070701',b'070702'):
        f=[int(raw[i+6+8*j:i+14+8*j],16) for j in range(13)]
        n=f[11]; sz=f[6]; start=align(i+110+n,4)
        if n<1 or start+sz>len(raw): raise ValueError('invalid cpio entry')
        name=raw[i+110:i+110+n-1].decode('utf8').removeprefix('./')
        if name=='TRAILER!!!': return entries
        if name in entries: raise ValueError('duplicate cpio entry '+name)
        entries[name]=raw[start:start+sz]; i=align(start+sz,4)
    raise ValueError('cpio trailer missing')
def sha_id(parts,v):
    s=hashlib.sha1()
    for name in PARTS[:3+int(v>=1)+int(v>=2)]:
        b=parts[name]; s.update(b); s.update(struct.pack('<I',len(b)))
    return s.digest()+bytes(12)
def stock_check(b):
    v,p,h,s,tail=parse(b)
    if len(b)!=LIMIT or v!=2 or p!=2048 or h[48:64].split(b'\0')[0]!=b'SRPUH17A013': raise ValueError('not the supplied A136B recovery frame')
    if not tail.startswith(MARK) or not s['dtb'] or not s['dtbo'] or s['ramdisk'][:2]!=b'\x1f\x8b': raise ValueError('unexpected stock format')
    files=cpio(raw_ramdisk(s['ramdisk']))
    if files.get('system/bin/recovery',b'')[:5]!=b'\x7fELF\x01': raise ValueError('stock recovery is not ARM32')
    if b'SM-A136B' not in files.get('sepolicy_version',b''): raise ValueError('stock model not confirmed')
    return v,p,h,s,tail
def prepare(stock,tree):
    b=stock.read_bytes(); v,p,h,s,t=stock_check(b)
    d=tree/'prebuilt'; d.mkdir(parents=True,exist_ok=True)
    for name in ('kernel','dtb','dtbo'): (d/name).write_bytes(s[name])
    print(json.dumps({'model':'SM-A136B','firmware':'A136BXXSDDYK2','header':v,'page':p,'partition_bytes':len(b),'stock_sha256':hashlib.sha256(b).hexdigest(),'stock_parts':{k:len(x) for k,x in s.items()},'stock_id_matches_aosp':h[576:608]==sha_id(s,v)},indent=2))
def transplant(stock,built,check_twrp=True):
    v,p,h,s,tail=stock_check(stock); _,_,_,t,_=parse(built)
    raw=raw_ramdisk(t['ramdisk']); entries=cpio(raw)
    if entries.get('system/bin/recovery',b'')[:5]!=b'\x7fELF\x01': raise ValueError('built recovery not ELF32')
    if check_twrp and (not any('twrp' in n.lower() for n in entries) or not any(n in entries for n in ('system/etc/recovery.fstab','etc/recovery.fstab'))): raise ValueError('missing TWRP files or fstab')
    if 'init' not in entries: raise ValueError('missing init')
    s['ramdisk']=gzip.compress(raw,compresslevel=9,mtime=0)
    hdr=bytearray(h); struct.pack_into('<I',hdr,16,len(s['ramdisk']))
    struct.pack_into('<Q',hdr,1636,p+sum(align(len(s[k]),p) for k in PARTS[:3]))
    hdr[576:608]=sha_id(s,v)
    out=bytes(hdr)+b''.join(s[k]+bytes(-len(s[k])%p) for k in PARTS)+MARK
    if len(out)>LIMIT: raise ValueError(f'image {len(out)} exceeds recovery partition {LIMIT}')
    nv,np,nh,ns,nt=parse(out)
    assert ns==s and nt==MARK and nh[576:608]==sha_id(ns,nv)
    assert raw_ramdisk(ns['ramdisk'])==raw
    return out

def package(stock,built,out):
    data=transplant(stock.read_bytes(),built.read_bytes()); out.mkdir(parents=True,exist_ok=True)
    (out/'recovery.img').write_bytes(data)
    tar=out/'TWRP_A136B_AP.tar'
    with tarfile.open(tar,'w',format=tarfile.USTAR_FORMAT) as f:
        info=tarfile.TarInfo('recovery.img'); info.size=len(data); info.mode=0o644; f.addfile(info,io.BytesIO(data))
    with tarfile.open(tar) as f: assert f.getnames()==['recovery.img'] and f.extractfile('recovery.img').read()==data
    (out/'SHA256SUMS.txt').write_text(''.join(hashlib.sha256(x.read_bytes()).hexdigest()+'  '+x.name+'\n' for x in (out/'recovery.img',tar)))
    print(f'Validated recovery: {len(data)} / {LIMIT} bytes; recovery-only tar')
if __name__=='__main__':
    ap=argparse.ArgumentParser(); sub=ap.add_subparsers(dest='cmd',required=True)
    a=sub.add_parser('prepare'); a.add_argument('stock',type=Path); a.add_argument('tree',type=Path)
    a=sub.add_parser('package'); a.add_argument('stock',type=Path); a.add_argument('built',type=Path); a.add_argument('out',type=Path)
    args=ap.parse_args()
    if args.cmd=='prepare': prepare(args.stock,args.tree)
    else: package(args.stock,args.built,args.out)
