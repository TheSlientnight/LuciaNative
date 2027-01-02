"""Original resource table tools, derived from the independently tested R3 builder.
The caller sets game to its own local 1.0.2.1 installation before any resource reads.
No per-user settings or copies of game assets are embedded.
"""
from pathlib import Path
from collections import defaultdict
import re,struct,zlib,collections,json,hashlib,sys,math
game=None
if not __debug__: raise RuntimeError("本工具需要启用 Python 断言")
def block(f):
 start=f.tell()
 dec=zlib.decompressobj()
 buf=dec.decompress(f.read(512*1024),4*1024*1024)
 if not dec.eof:raise ValueError('incomplete')
 f.seek(-len(dec.unused_data),1)
 f.seek((f.tell()+15)//16*16)
 return buf
def pso_native():
 with (game/'anim.rpf').open('rb') as f:
  f.seek(0x106153000)
  d=block(f)
  assert d[:4]==b'PSIN'
  while len(d)<struct.unpack_from('>I',d,4)[0]:d+=block(f)
  return d
def u32(a,pos):return struct.unpack_from('<I',a,pos)[0]
def p32(n):return struct.pack('<I',n)
def u16(a,pos):return struct.unpack_from('<H',a,pos)[0]
def ptr(a,pos):return u32(a,pos)-0x50000000
def loadkit(f,off):
 # Read the complete PRD0, including item tables placed beyond the directory.
 if __package__:
  from .creator_index import _read_kit
 else:
  from creator_index import _read_kit
 f.seek(off)
 return bytes(_read_kit(f,off,f.read(20)[16:20]==b'0DRP'))

def btabl(d):
 t=ptr(d,0x38)
 return [(u32(d,t+i*16),u32(d,t+i*16+4),ptr(d,t+i*16+8)) for i in range(u16(d,0x4c))]
def kit(a):
 with (game/'packs.rpf').open('rb') as f:return loadkit(f,a)
def getpso(part,off):
 with (game/part).open('rb') as f:
  f.seek(off)
  d=bytearray(block(f))
  assert d[:4]==b'PSIN'
  total=struct.unpack_from('>I',d,4)[0]
  if total>96000000:raise ValueError('too big')
  while len(d)<total:d.extend(block(f))
  return d

def pt(d):
 b=8;a=0;h=[]
 while d[b+8:b+16]==b'\xaa'*8 and b<32000:
  n,s=struct.unpack_from('<II',d,b);h.append((n,s,a));a+=(s+15)&~15;b+=16
 assert abs(a+(b+15)//16*16-struct.unpack_from('>I',d,4)[0])<=16
 return [(n,s,a+(b+15)//16*16) for n,s,a in h]
def mkref(d,t,i):
 ref=struct.unpack_from('<Q',d,i)[0]
 if not ref:return 0
 return t[(ref&0xfff)-1][2]+(ref>>20)
def modvars(d,hash):
 pos=d.index(p32(hash));t=pt(d)
 q=mkref(d,t,pos+16)
 return [struct.unpack_from('<II20xf',d,q+32*i) for i in range(u32(d,pos+8))]

def arr(d,b,site):
 n=u32(d,site)
 if n==0:return 0,0
 ref=struct.unpack_from('<Q',d,site+8)[0]
 return n,b[(ref&0xfffff)-1][2]+(ref>>20)

def indexkit(d):
 b=btabl(d)
 def idx(k,st):return {u32(d,j):j for nm,size,off in b if nm==k for j in range(off,off+size,st)}
 return b,idx(0xf795e8ba,88),idx(0xa9d57751,80)
def parts(d,look):
 b,it,vs=indexkit(d);ids=[];nested=[]
 def one(v):
  if v in vs and v not in nested:
   nested.append(v)
   n,r=arr(d,b,vs[v]+56)
   for k in range(n):
    i=u32(d,r+8*k)
    if i in it:ids.append(i)
    elif i in vs:one(i)
    else:ids.append(i)
 one(look)
 return ids,nested
def fmt(a):return '%08x'%a

def tags(d,t,pos):
 n=u16(d,pos+16);i=mkref(d,t,pos+8)
 return {fmt(u32(d,m)):[fmt(u32(d,e*4+mkref(d,t,m+16))) for e in range(u32(d,m+8))] for m in range(i,i+24*n,24)}

def preset_index(u):
 t=pt(u)
 heads=mkref(u,t,0x98)
 buckets=u32(u,0x90)
 return {u32(u,p):p for j in range(buckets) for pos in [heads+j*784] for i in range(16) if u[pos+i]!=128 for p in [pos+16+i*48]}
def rig(u,i):
 t=pt(u)
 n,r=arr(u,t,i+32)
 return {fmt(u32(u,h)):round(struct.unpack_from('<f',u,h+16)[0],6) for h in range(r,r+32*n,32) if u32(u,h+4)==0x1856a200}


def put32(buf,pos,v):struct.pack_into('<I',buf,pos,v)

def payload(raw):
    n=struct.unpack_from('>I',raw,4)[0]
    assert raw[:4]==b'PSIN' and n<=len(raw)
    return bytes(raw[:n])
def index_items(bt,raw):
    return {u32(raw,j):j for nm,size,off in bt if nm==0xf795e8ba for j in range(off,off+size,88)}
def entry(buf,bt,pos):
    n,a=arr(buf,bt,pos+8)
    return (u32(buf,pos+4),bytes(buf[pos+24:pos+40]),bytes(buf[a:a+n*184]),
            tags(buf,bt,pos+40),bytes(buf[pos+64:pos+88]))
def plain_asset(buf,bt,pos):
    n,a=arr(buf,bt,pos+8)
    if n==0:return None
    assert n==1 and u32(buf,a)==0x44e21c90
    assert all(u32(buf,a+i)==int(i in [40,88,112,136,160]) for i in range(40,184,4))
    return bytes(buf[a:a+184])
def inherited_eye(child, parent):
    """Normalise only the empty base override seen in issue #3.

    Some kits put an all-null base asset on the selected eye item. Its
    parent owns the actual drawable. Use the native inheritance layout
    found on other variants, with this parent's own selector and tint.
    A zero-filled asset alone is insufficient evidence (Lucia has one too).
    """
    link, attrs, asset, labels, tail = child
    root, base_attrs, base_asset, base_labels, _ = parent
    if (root != EYE_ROOT or attrs != struct.pack('<4I', EYE_KIND, 0xfcef23e3, 0, 0)
            or base_attrs != struct.pack('<4I', EYE_KIND, 0, 0xffffff, 0)
            or len(asset) != 184 or asset[:8] != struct.pack('<Q', 0x44e21c90)
            or any(asset[8:40]) or len(base_asset) != 184
            or base_asset[:8] != asset[:8] or not any(base_asset[8:16])
            or labels != {'2d497cdb': ['f68e1ec3']}
            or base_labels.get('2d497cdb') != labels['2d497cdb']
            or base_labels.get('3a57a0fc') != ['6d155a1b']
            or base_labels.get('a9473ab4') != ['ea24b45e']
            or base_labels.get('2a8cdb1d') != base_labels['a9473ab4']):
        return child
    inherited = {k: base_labels[k] for k in ('2d497cdb', '3a57a0fc', 'a9473ab4')}
    return link, attrs[:8] + base_attrs[8:], b'', inherited, tail


def patch_parts(raw,bt,src,private,stock_eyes=False):
    # All 32-bit ids stay in their original slots. Every stored pointer is local.
    it=index_items(bt,raw)
    sb,si,_=indexkit(src)
    head=0x202cc73f
    eye=EYE_PARENT
    pupil=EYES
    upper=0x492eee75
    lower=0x07d27af3
    preset=0x9d40f390
    assert {i for i,pos in it.items() if u32(raw,pos+4)==head}=={0x144e6ee3}
    assert {i for i,pos in it.items() if u32(raw,pos+4)==eye}=={pupil}
    assert u32(raw,it[head]+4)==u32(src,si[PARTS[0x202cc73f]]+4)==0xa3bfa046
    assert u32(raw,it[eye]+4)==u32(src,si[PARTS[0xdde93772]]+4)==0xc850c527
    result=bytearray(raw)
    def pos(k):return mkref(raw,bt,it[k]+48)
    def tg(k):return tags(raw,bt,it[k]+40)
    # Pack singleton tag arrays in their original, bounded pool. The two
    # neighbours change addresses only. All other semantics are checked below.
    adjacent=0x343c3d48
    single=0xcd0b9b15 if pos(0xcd0b9b15)+24==pos(pupil) else 0x7c13f016
    start=pos(adjacent)
    assert pos(upper)==start+3*24 and pos(single)+24==pos(pupil)
    # Resolve to values before relocating them into Lucia's bounded pools.
    # No pointers cross from the source kit into the generated tables.
    wanted={}
    for k in (head,eye,pupil,upper,lower):
        if stock_eyes and k in (eye,pupil):
            buf,table,org=raw,bt,it[k]
        else:
            buf,table,org=src,sb,si[PARTS[k]]
        assert not u16(buf,org+80)
        plain_asset(buf,table,org)
        wanted[k]=entry(buf,table,org)
    if not stock_eyes:
        wanted[pupil]=inherited_eye(wanted[pupil],wanted[eye])
    pool={head:pos(head),eye:start,pupil:pos(single),upper:pos(eye),adjacent:pos(head)+5*24,single:pos(head)+8*24}
    def cells(a,n):return set(range(a,a+n*24,24))
    free=set()
    for k in pool:
        old=tg(k)
        assert len(old)==u16(raw,it[k]+56) and all(len(v)==1 for v in old.values())
        free.update(cells(pos(k),len(old)))
    assert len(free)==21
    for k,a in pool.items():
        repl=wanted[k][3] if k in wanted else tg(k)
        use=cells(a,len(repl))
        assert use<=free and all(len(v)==1 for v in repl.values())
        free-=use
        block_id,off=next((j+1,o) for j,(t,s,o) in enumerate(bt) if t==0x100 and o<=a and a+len(repl)*24<=o+s)
        struct.pack_into('<QHH',result,it[k]+48,((a-off)<<20)|block_id,len(repl),len(repl))
        for j,(key,v) in enumerate(repl.items()):
            site=a+24*j
            assert u32(raw,site+8)==u32(raw,site+12)==1
            put32(result,site,int(key,16))
            put32(result,mkref(raw,bt,site+16),int(v[0],16))
        assert tags(result,bt,it[k]+40)==repl
    lowtags=wanted[lower][3]
    assert len(lowtags)==len(tg(lower))
    for l,(name,values) in enumerate(lowtags.items()):
        n=pos(lower)+24*l
        assert u32(raw,n+8)==1 and len(values)==1
        put32(result,n,int(name,16))
        put32(result,mkref(raw,bt,n+16),int(values[0],16))
    for k,(parent,attrs,asset,_,_) in wanted.items():
        dst=it[k]
        assert u32(raw,dst+24)==u32(attrs,0)
        assert not u16(raw,dst+80)
        if k!=pupil:put32(result,dst+4,parent)
        result[dst+24:dst+40]=attrs
        if not asset:result[dst+8:dst+24]=bytes(16)
        else:
            n,row=arr(raw,bt,dst+8)
            assert n==1
            result[row:row+184]=asset
    assert tg(preset)['36313cc7']==['63c708e9']
    a=pos(preset)
    site=next(p for p in range(a,a+len(tg(preset))*24,24) if u32(raw,p)==0x36313cc7)
    put32(result,mkref(raw,bt,site+16),private)
    assert tags(result,bt,it[preset]+40)==dict(tg(preset), **{'36313cc7':[fmt(private)]})
    assert len(result)==len(raw) and index_items(bt,result)==it
    for k,i in it.items():
        if k in wanted:
            e=entry(result,bt,i)
            donor=wanted[k]
            assert e[1:]==donor[1:] and e[0]==(eye if k==pupil else donor[0])
        elif k!=preset:
            assert entry(raw,bt,i)==entry(result,bt,i),fmt(k)
    return bytes(result)


def append_float_preset(u,key,fields):
    # Use the same array-only preset representation as other raw float sets.
    bt=pt(u)
    loc=8+16*(len(bt)-1)
    name,size,begin=bt[-1]
    assert name==0xe498d0f4 and begin+size==len(u)
    ix=preset_index(u)
    assert key not in ix
    slots=u32(u,0x90)
    base=mkref(u,bt,0x98)+((key>>7)%slots)*784
    cell=u.index(b'\x80',base,base+16)-base
    row=base+16+cell*48
    assert not any(u[row:row+48])
    new=bytearray(u)
    new[base+cell]=key & 127
    put32(new,0x94,len(ix)+1)
    put32(new,row,key)
    put32(new,row+8,key)
    struct.pack_into('<IIQ',new,row+32,len(fields),len(fields),(size<<20)|len(bt))
    for tag,value in sorted(fields.items()):
        assert math.isfinite(value)
        new.extend(struct.pack('<II8xf12x',int(tag,16),0x1856a200,value))
    assert len(new)-begin < 0x100000
    put32(new,loc+4,len(new)-begin)
    struct.pack_into('>I',new,4,len(new))
    check=preset_index(new)
    assert len(check)==len(ix)+1 and check[key]==row and rig(new,row)==fields
    assert all(check[k]==p and new[p:p+48]==u[p:p+48] for k,p in ix.items())
    assert new[begin:begin+size]==u[begin:]
    return bytes(new)
def global_views(ps):
    bt=pt(ps)
    entries={}
    for i in range(0x4150,0x42b0,64):
        assert u32(ps,i)==0xd058819f and u32(ps,i-32)==0x072b3ff4
        j=mkref(ps,bt,i+16)
        data={}
        for r in range(j,j+40*u16(ps,i+24),40):
            a=mkref(ps,bt,r+16)
            data[u32(ps,r)]=[u32(ps,h) for h in range(a,a+8*u16(ps,r+24),8)]
        entries[hex(i)]=data
    assert len(entries)==6
    assert entries['0x41d0'][0x1116fccb]==[0x94dc8fc6,0xb49856c4]
    anchors={0x9b098d4e,0x144e6ee3,0x492eee75,0x07d27af3,0x9d40f390}
    assert all(anchors<=set(d[0x3db5f65a]) for d in entries.values())
    return entries
def patch_looks(raw,patched,model,size):
    b,it,vs=indexkit(raw)
    old=modvars(model,0xe472b687)
    assert len(old)==272 and len(set(v for k,v,x in old))==271
    assert all(v in vs for _,v,_ in old)
    special=0x7a93453c
    assert parts(raw,special)[0]==[0x147c7e03,0x409eed4b]
    assert struct.unpack_from('<Q',raw,arr(raw,b,it[0xc28615a3]+8)[1]+8)[0]!=0xcabdb7bff241a3ec
    for base in (0x1c2a333b,0xb6693d58):
        assert struct.unpack_from('<Q',raw,arr(raw,b,it[base]+8)[1]+8)[0]==0xcabdb7bff241a3ec
    def direct(k):
        n,a=arr(raw,b,vs[k]+56)
        return list(struct.iter_unpack('<II',raw[a:a+n*8]))
    # Rebuild only the local variation include list. Do not replace clothes.
    rebuilt={v:direct(v) for v in vs}
    aliases={0xabc637da:0x144e6ee3,0xa4ee28a8:0x144e6ee3,0xcd0b9b15:0x9b098d4e}
    for v in set(v for k,v,sz in old if v!=special):
        existing,groups=parts(raw,v)
        items=[]
        has=0x9d40f390 in existing
        for item,pack in direct(v):
            if item in (0xdc01f3a7,0x6447f230):
                assert pack==0
                if has:continue
                item=0x9a87447a
                has=True
            items.append((aliases.get(item,item),pack))
        if not has:items.append((0x9a87447a,0))
        rebuilt[v]=items
    table=ptr(raw,0x38)
    vblock=next(i for i,(t,_,_) in enumerate(b) if t==0x67e54cb2)
    tail=next(i for i,(t,_,_) in enumerate(b) if t==0x104)
    _,sz,start=b[vblock]
    _,num,where=b[tail]
    assert where+num==table
    data=bytearray(patched)
    content=bytearray()
    for v in sorted(vs,key=lambda k:arr(raw,b,vs[k]+56)[1]):
        if not rebuilt[v]:continue
        struct.pack_into('<IIQ',data,vs[v]+56,len(rebuilt[v]),len(rebuilt[v]),(len(content)<<20)|(vblock+1))
        content.extend(b''.join(struct.pack('<II',i,q) for i,q in rebuilt[v]))
    grow=(len(content)-sz+15)&~15
    assert 0<grow<num
    # Keep all record addresses relative to their own block ids. Relocate one
    # small table to unused aligned space after the embedded metadata.
    blank=0xfe300
    assert blank+num<=len(raw) and not any(raw[blank:])
    data[blank:blank+num]=patched[where:where+num]
    data[start+sz:table]=bytes(table-start-sz)
    data[start+sz+grow:where+grow]=patched[start+sz:where]
    data[start:start+len(content)]=content
    put32(data,table+16*vblock+4,len(content))
    for j,(tag,n,a) in enumerate(b):
        if j==tail:target=blank
        elif start+sz<=a<where:target=a+grow
        else:continue
        put32(data,table+16*j+8,0x50000000+target)
        assert data[target:target+n]==patched[a:a+n]
    model2=bytearray(model)
    base=mkref(model,pt(model),model.index(p32(0xe472b687))+16)
    assert len(data)==len(raw)
    for k,i in vs.items():
        if struct.unpack_from('<f',raw,i+76)[0]==struct.unpack('<f',struct.pack('<f',0.942))[0]:
            struct.pack_into('<f',data,i+76,size)
    for j,(_,v,scale) in enumerate(old):
        if round(scale,5)==0.942:struct.pack_into('<f',model2,base+j*32+28,size)
    current=modvars(model2,0xe472b687)
    bb,ii,vv=indexkit(data)
    assert vv==vs and ii==it
    for j,(typ,amt,off) in enumerate(bb):
        if j!=vblock:assert data[off:off+amt]==patched[b[j][2]:b[j][2]+amt] or typ==0xa9d57751
    for v,i in vv.items():
        n,a=arr(data,bb,i+56)
        assert list(struct.iter_unpack('<II',data[a:a+n*8]))==rebuilt[v]
        assert tags(raw,b,i+8)==tags(data,bb,i+8)
    seen=[]
    for j,(k,v,scale) in enumerate(old):
        prior,chain=parts(raw,v)
        later,nested=parts(data,v)
        assert current[j][:2]==(k,v)
        assert round(current[j][2],6)==(size if round(scale,5)==0.942 else round(scale,6))
        if v==special:
            assert prior==later and chain==nested
            state='separate_drawable_no_body'
        else:
            assert 0x144e6ee3 in later and 0x9b098d4e in later and later.count(0x9d40f390)==1
            assert ({0x492eee75,0x07d27af3}<=set(later) or {0x6675a3a8,0x06bed6f8}<=set(later))
            exclude={0x9d40f390,0x22a15897,0xedec524e}
            assert [aliases.get(i,i) for i in prior if i not in exclude]==[i for i in later if i not in exclude]
            state='preset_path'
        seen.append(dict(slot=j,kit=fmt(k),variation=fmt(v),status=state,old_scale=round(scale,4),
                         new_scale=round(current[j][2],4),had_standard_shape=0x9d40f390 in prior))
    assert len([i for i in seen if i['status']=='preset_path'])==271
    assert {0x94dc8fc6,0xb49856c4}<=set(parts(data,0x27a2d14d)[0])
    return bytes(data),bytes(model2),seen

AIDS={key:0x91911001+j for j,key in enumerate((0x9b098d4e,0x144e6ee3,0x492eee75,0x07d27af3,0x202cc73f,0xdde93772,0x9d40f390))}
GROUPS={key:0x91912001+j for j,key in enumerate((0x3a30a5f3,0x0bf1ad68,0xee5ba3e6,0x9a87447a))}
PRIVATE={**AIDS,**GROUPS}
def alias(key):return PRIVATE.get(key,key)
def direct_list(buf,bt,i):
    n,a=arr(buf,bt,i+56)
    return list(struct.iter_unpack('<II',buf[a:a+n*8]))
def var_index(buf,bt):
    return {u32(buf,i):i for typ,sz,p in bt if typ==0xa9d57751 for i in range(p,p+sz,80)}
def localize(prd):
    b,it,vs=indexkit(prd)
    out=bytearray(prd)
    for key,id in AIDS.items():
        pos=it[key]
        put32(out,pos,id)
        put32(out,pos+4,alias(u32(prd,pos+4)))
    for v,i in vs.items():
        put32(out,i,alias(v))
        n,a=arr(prd,b,i+56)
        for j in range(a,a+n*8,8):
            put32(out,j,alias(u32(prd,j)))
    assert all(p32(k) not in out for k in PRIVATE)
    return bytes(out)

def isolated_database(raw,original,local,model,stock_only=False):
    # Build private rows while retaining the old database for all other actors.
    bt=pt(raw)
    original_items=index_items(bt,raw)
    variants=var_index(raw,bt)
    b,it,vs=indexkit(local)
    ob,_,ov=indexkit(original)
    segments=[bytearray(raw[o:o+n]) for kind,n,o in bt]
    root=segments[15]
    assert bt[15][0]==0x8dcb4cf5
    for i,t in ((3,0xf795e8ba),(7,0xa9d57751),(8,0x67e54cb2),(10,0x4a),(14,0x37e52277),(20,0x100)):
        assert bt[i][0]==t
    def add(i,data):
        offset=len(segments[i])
        segments[i].extend(data)
        assert len(segments[i])<=0x100000
        return (offset<<20)|(i+1)
    for old,new in AIDS.items():
        if stock_only and old!=BODY:
            start=original_items[old]
            row=bytearray(raw[start:start+88])
            put32(row,0,new)
            put32(row,4,alias(u32(row,4)))
            segments[3].extend(row)
            continue
        p=it[new]
        row=bytearray(local[p:p+88])
        assert u16(row,80)==0
        count,loc=arr(local,b,p+8)
        if count:
            assert count==1
            if old==0x9d40f390:
                assert entry(local,b,p)[2]==entry(raw,bt,original_items[old])[2]
                row[8:24]=raw[original_items[old]+8:original_items[old]+24]
            else:
                asset=plain_asset(local,b,p)
                struct.pack_into('<Q',row,16,add(14,asset))
        head=mkref(local,b,p+48)
        nodes=bytearray()
        for pos in range(head,head+24*u16(row,56),24):
            node=bytearray(local[pos:pos+24])
            at=mkref(local,b,pos+16)
            ref=add(10,local[at:at+4*u32(local,pos+8)])
            struct.pack_into('<Q',node,16,ref)
            nodes.extend(node)
        struct.pack_into('<Q',row,48,add(20,nodes))
        segments[3].extend(row)
    assert u32(root,8)==bt[3][1]//88
    struct.pack_into('<II',root,8,*([len(segments[3])//88]*2))
    tops=set(v for k,v,sc in modvars(model,0xe472b687))
    for v in sorted(tops|set(GROUPS)):
        pos=variants[v]
        assert direct_list(raw,bt,pos)==direct_list(original,ob,ov[v])
        start=pos-bt[7][2]
        r=bytearray(raw[pos:pos+80])
        new=alias(v)
        put32(r,0,new)
        lines=direct_list(local,b,vs[new])
        if lines!=direct_list(raw,bt,pos):
            ref=add(8,b''.join(struct.pack('<II',k,w) for k,w in lines))
            struct.pack_into('<IIQ',r,56,len(lines),len(lines),ref)
        r[76:80]=local[vs[new]+76:vs[new]+80]
        if v!=new:segments[7].extend(r)
        else:segments[7][start:start+80]=r
    assert u32(root,104)==bt[7][1]//80
    struct.pack_into('<II',root,104,*([len(segments[7])//80]*2))
    out=bytearray(raw[:bt[0][2]])
    for i,seg in enumerate(segments):
        put32(out,8+16*i+4,len(seg))
        out.extend(seg)
        pad=(-len(seg))%16
        _,n,o=bt[i]
        out.extend(raw[o+n:o+n+pad] if n==len(seg) else b'\x70'*pad)
    struct.pack_into('>I',out,4,len(out))
    table=pt(out)
    oi=index_items(table,out)
    vv=var_index(out,table)
    assert len(oi)==len(original_items)+len(AIDS)
    assert len(vv)==len(variants)+len(GROUPS)
    for key,i in original_items.items():
        assert entry(out,table,oi[key])==entry(raw,bt,i)
    for key in AIDS.values():
        if stock_only and key!=AIDS[BODY]:
            orig=entry(raw,bt,original_items[BACK[key]])
            assert entry(out,table,oi[key])==(alias(orig[0]),*orig[1:])
            continue
        assert entry(out,table,oi[key])==entry(local,b,it[key])
    for key,i in variants.items():
        if key not in tops:
            assert out[vv[key]:vv[key]+80]==raw[i:i+80]
            assert direct_list(out,table,vv[key])==direct_list(raw,bt,i)
    for key in tops|set(GROUPS.values()):
        assert direct_list(out,table,vv[key])==direct_list(local,b,vs[key])
    return bytes(out)


def digest(buf):return hashlib.sha256(buf).hexdigest()
SOURCES={'activities_PSIN':('packs.rpf',0x11cf55000),'model_PSIN':('packs.rpf',0x11cfbf000),'items_PSIN':('packs.rpf',0x11ccb2000),'rig_PSIN':('anim.rpf',0x106153000)}
# version 1.0.2.1, verified uncompressed lengths including the file trailers
ORIGINAL_SIZES = {'activities_PSIN':796120, 'model_PSIN':3229160, 'items_PSIN':11403656, 'rig_PSIN':2113392}
PSO_TAGS=(b'PSIN',b'LSCH',b'LENM',b'LSNS',b'LGID',b'LRSC',b'CHKS')
def unpack(name):
    archive,offset=SOURCES[name]
    size=ORIGINAL_SIZES[name]
    joined=bytearray()
    pages=[]
    with (game/archive).open('rb') as f:
        f.seek(offset)
        while len(joined)<size:
            begin=f.tell()
            want=min(65536,size-len(joined))
            head=f.read(2)
            f.seek(begin)
            page=None
            if head in (b'x\xda',b'x\x9c',b'x\x01',b'x\x5e'):
                obj=zlib.decompressobj()
                window=f.read(65536+80)
                try:
                    out=obj.decompress(window,want+1)
                    if len(out)==want and obj.eof:
                        used=len(window)-len(obj.unused_data)
                        if 0<used<=65536:
                            page=out
                            f.seek(begin+((used+15)&~15))
                except zlib.error: pass
            if page is None:
                f.seek(begin)
                page=f.read(want)
                used=want
                f.seek((f.tell()+15)&~15)
                assert len(page)==want
            pages.append((begin,used,len(page)))
            joined.extend(page)
    assert len(joined)==size
    return bytes(joined),pages
def checksum(raw):
    h=0x3fac7125
    assert raw[-20:-16]==b'CHKS'
    trailer=len(raw)-20
    data=bytearray(raw)
    data[-12:-4]=bytes(8)
    for v in memoryview(data).cast('b'):
        h=((h+v)*1025)&0xffffffff
        h^=h>>6
    h=(h*9)&0xffffffff
    h^=h>>11
    return (h*32769)&0xffffffff
def check_chunks(raw, full=True):
    offset=0
    chunks={}
    while offset<len(raw):
        name,n=struct.unpack_from('>4sI',raw,offset)
        assert 8<=n<=len(raw)-offset and name not in chunks,(name,n)
        chunks[name]=raw[offset:offset+n]
        offset+=n
    assert tuple(chunks)==PSO_TAGS, list(chunks)
    assert len(chunks[b'CHKS'])==20 and offset==len(raw)
    size,check,platform=struct.unpack_from('>III',raw,len(raw)-12)
    assert size==len(raw) and platform==0x7a707070
    if full:
        result=checksum(raw)
        assert check==result,(hex(check),hex(result))
    bt=pt(chunks[b'PSIN'])
    assert len(bt)>0 and all(off+sz<=len(chunks[b'PSIN']) for kind,sz,off in bt)
    return chunks
def rebuild(chunks,section):
    assert section[:4]==b'PSIN' and len(section)==int.from_bytes(section[4:8],'big')
    body=section+b''.join(chunks[k] for k in PSO_TAGS[1:])
    return body[:-12]+struct.pack('>II',len(body),checksum(body))+body[-4:]

def encoded_ref(bt,offset):
    for i,(_,n,a) in enumerate(bt):
        if a<=offset<a+n:return ((offset-a)<<20)|(i+1)
    raise ValueError(offset)

def set_ref(d,p,ref):
    struct.pack_into('<Q',d,p,ref)

def encode_rig(u,expanded):
    t=pt(u)
    ix=preset_index(u)
    rid=0x91910010
    lookup=preset_index(expanded)
    p=lookup[rid]
    assert rid not in ix and len(lookup)==len(ix)+1
    assert all(k in lookup and lookup[k]==i for k,i in ix.items())
    n,a=arr(expanded,pt(expanded),p+32)
    wanted=expanded[a:a+32*n]
    assert 1<=n<=80 and len(wanted)==32*n
    dupe=defaultdict(list)
    order=[]
    for key,i in ix.items():
        num,r=arr(u,t,i+32)
        if not num:continue
        packed=u[r:r+32*num]
        dupe[packed].append(r)
        order.append((r,i,packed))
    order.sort()
    assert sum(len(s[2]) for s in order)==t[-1][1]
    assert all(i+len(data)==j for (i,_,data),(j,_,_) in zip(order,order[1:]))
    options=[]
    for j,(begin,_,_) in enumerate(order):
        repeated=0
        finish=begin
        for end in range(j,len(order)):
            part,_,packed=order[end]
            finish=part+len(packed)
            if (finish-1)//65536!=begin//65536 or finish-begin>12288:break
            if len(dupe[packed])>1:repeated+=len(packed)
            if repeated>=len(wanted):
                outside={z:next((v for v in dupe[z] if not begin<=v<finish),None) for _,_,z in order[j:end+1]}
                need=sum(len(z) for z,k in outside.items() if k is None)
                if need+len(wanted)<=finish-begin:
                    options.append((finish-begin,j,end+1,finish,outside))
                    break
    amount,start,end,finish,outside=min(options,key=lambda r:r[:2])
    begin=order[start][0]
    dest=bytearray(expanded[:len(u)])
    dest[:t[0][2]]=u[:t[0][2]]
    dest[begin:finish]=bytes(finish-begin)
    cursor=begin
    for at,i,s in order[start:end]:
        if outside[s] is None:
            dest[cursor:cursor+len(s)]=s
            outside[s]=cursor
            cursor+=len(s)
        set_ref(dest,i+40,encoded_ref(t,outside[s]))
    assert cursor+len(wanted)<=finish
    dest[cursor:cursor+len(wanted)]=wanted
    set_ref(dest,p+40,encoded_ref(t,cursor))
    assert len(dest)==len(u) and preset_index(dest)==lookup
    for key,i in lookup.items():
        assert dest[i:i+40]==expanded[i:i+40]
        n1,a1=arr(dest,t,i+32)
        n2,a2=arr(expanded,pt(expanded),i+32)
        assert n1==n2 and dest[a1:a1+n1*32]==expanded[a2:a2+n2*32],fmt(key)

    return bytes(dest)

def encode_items(old,expanded):
    bt=pt(old)
    et=pt(expanded)
    itd=index_items(bt,old)
    newit=index_items(et,expanded)
    ov=var_index(old,bt)
    ev=var_index(expanded,et)
    assert set(newit)-set(itd)==set(AIDS.values())
    assert set(ev)-set(ov)==set(GROUPS.values())
    data=bytearray(old)
    assets=defaultdict(list)
    maps=defaultdict(list)
    def mapkey(d,t,p):
        return tuple((k,tuple(v)) for k,v in tags(d,t,p+40).items())
    for i in itd.values():
        n,a=arr(old,bt,i+8)
        if n:assets[old[a:a+184*n]].append(i)
        maps[mapkey(old,bt,i)].append(i)
    used=set()
    def borrow(pools,wanted,pointer,count,valid=lambda i:True):
        # Reuse a duplicate's space only if its array has a single owner.
        for value,owners in pools.items():
            if len(owners)<2 or len(value)!=wanted:continue
            keep=owners[0]
            for loc in owners[1:]:
                if loc in used or not valid(loc):continue
                where=mkref(old,bt,loc+pointer)
                if pointer==16 and where//65536!=51:continue
                ref=old[loc+pointer:loc+pointer+8]
                if old.count(ref)!=1:continue
                if mkref(old,bt,keep+pointer)==where:continue
                data[loc+pointer:loc+pointer+8]=old[keep+pointer:keep+pointer+8]
                used.add(loc)
                return where
        raise ValueError(('no matching array',wanted,pointer))
    def tag_pool(i):
        n=u16(old,i+56)
        q=mkref(old,bt,i+48)
        if n<1 or any(u32(old,r+8)!=1 or u32(old,r+12)!=1 for r in range(q,q+24*n,24)):return False
        return all(old.count(old[r+16:r+24])==1 for r in range(q,q+24*n,24))
    added=[]
    for key in AIDS.values():
        i=newit[key]
        copy=bytearray(expanded[i:i+88])
        assert u16(copy,80)==0
        num,addr=arr(expanded,et,i+8)
        if num:
            asset=expanded[addr:addr+num*184]
            if asset in assets:
                found=assets[asset][0]
                copy[8:24]=old[found+8:found+24]
            else:
                assert num==1
                plain_asset(expanded,et,i)
                spare=borrow(assets,184,16,1)
                data[spare:spare+184]=asset
                set_ref(copy,16,encoded_ref(bt,spare))
        mk=mapkey(expanded,et,i)
        if mk in maps:
            found=maps[mk][0]
            copy[40:64]=old[found+40:found+64]
        else:
            start=borrow(maps,len(mk),48,len(mk),tag_pool)
            set_ref(copy,48,encoded_ref(bt,start))
            for ordinal,(tag,words) in enumerate(mk):
                node=start+24*ordinal
                put32(data,node,int(tag,16))
                if len(words)==1:
                    pos=mkref(old,bt,node+16)
                    put32(data,pos,int(words[0],16))
                else:
                    assert key==alias(0x9d40f390) and len(words)==7
                    src=mkref(old,bt,itd[0x9d40f390]+48)+ordinal*24
                    assert u32(old,src)==int(tag,16)
                    data[node:node+24]=old[src:src+24]
        added.append(copy)
    seg=[data[o:o+n] for kind,n,o in bt]
    root=seg[15]
    assert bt[3][0]==0xf795e8ba and bt[7][0]==0xa9d57751 and bt[8][0]==0x67e54cb2
    seg[3].extend(b''.join(added))
    struct.pack_into('<II',root,8,*([len(seg[3])//88]*2))
    # Array contents are byte-identical to the expanded offline assembly.
    slots=sorted(ov,key=ov.get)+sorted(GROUPS.values(),key=ev.get)
    assert set(slots)==set(ev)
    rows={k:bytearray(expanded[ev[k]:ev[k]+80]) for k in slots}
    values=bytearray()
    aliases={}
    for k in sorted(slots,key=lambda z:arr(old,bt,ov[z]+56)[1] if z in ov else len(old)):
        n,addr=arr(expanded,et,ev[k]+56)
        if not n:continue
        part=expanded[addr:addr+8*n]
        if part not in aliases:
            aliases[part]=(len(values)<<20)|9
            values.extend(part)
        set_ref(rows[k],64,aliases[part])
    seg[7]=bytearray().join(rows[k] for k in slots)
    struct.pack_into('<II',root,104,*([len(slots)]*2))
    # Keep the next block at exactly its old position. Pad with valid,
    # unreferenced duplicate array cells, outside all declared list counts.
    roundup=lambda x:(x+15)&~15
    cap=bt[9][2]-bt[3][2]-sum(roundup(len(seg[i])) for i in range(3,8))

    assert 0<len(values)<=cap and cap%8==0
    values.extend(bytes(cap-len(values)))
    seg[8]=values
    out=bytearray(old[:bt[0][2]])
    for i,q in enumerate(seg):
        put32(out,8+16*i+4,len(q))
        out.extend(q)
        _,n,o=bt[i]
        left=(-len(q))%16
        out.extend(old[o+n:o+n+left] if len(q)==n else b'\x70'*left)
    assert len(out)==len(old)
    nt=pt(out)
    assert nt[9:]==bt[9:]
    it2=index_items(nt,out)
    vs2=var_index(out,nt)
    assert set(it2)==set(newit) and set(vs2)==set(ev)
    for k,i in it2.items():
        assert entry(out,nt,i)==entry(expanded,et,newit[k]),fmt(k)
    for k,i in vs2.items():
        assert direct_list(out,nt,i)==direct_list(expanded,et,ev[k]),fmt(k)
        assert out[i:i+64]==expanded[ev[k]:ev[k]+64] and out[i+72:i+80]==expanded[ev[k]+72:ev[k]+80]
    return bytes(out)


def fnv(raw):
    h=0xcbf29ce484222325
    for b in raw:h=((h^b)*0x100000001b3)&0xffffffffffffffff
    return h
def patches(where,count=23):
    found={}
    windows=defaultdict(list)
    base=where/'loose'/'Lucia919Native'/'patch'
    for f in sorted(base.rglob('*.bin')):
        assert f.parent.parent==base and f.parent.name in ('anim.rpf','packs.rpf')
        raw=f.read_bytes()
        magic,off,total,n,z,expected=struct.unpack_from('<8sQQIIQ',raw)
        assert magic==b'VPATCH01' and not z and 0<n==len(raw)-40
        archive=game/f.parent.name
        assert archive.stat().st_size==total and off+n<=total
        with archive.open('rb') as h:
            h.seek(off)
            orig=h.read(n)
        assert len(orig)==n and fnv(orig)==expected and orig!=raw[40:]
        assert not any(a<off+n and off<b for a,b in windows[archive.name])
        windows[archive.name].append((off,off+n))
        found[archive.name,off]=raw[40:]
    assert len(found)==count
    return found
def expand(stored,raw_size):
    if len(stored)==raw_size:return stored
    inflater=zlib.decompressobj()
    expanded=inflater.decompress(stored,raw_size+1)
    assert inflater.eof and not inflater.unused_data and not inflater.unconsumed_tail and len(expanded)==raw_size
    return expanded


STOCK=0x63c708e9
ALT=0x91910010
BODY=0x9d40f390
HEAD=0x144e6ee3
PARENT=0x202cc73f
EYES=0x9b098d4e
EYE_PARENT=0xdde93772
EYE_ROOT=0xc850c527
EYE_KIND=0xea24b45e
MAIN=0x63b7010
OTHERS=(0x2b71010,0x55ef010,0x6cae010)
KITS={'lucia_PRD0':MAIN,**{'compat_%08x'%k:k for k in OTHERS}}
BACK={b:a for a,b in PRIVATE.items()}
ROUTE={**PRIVATE,**BACK}
def route(k):
    return ROUTE.get(k,k)

def block_info(offset):
    with (game/'packs.rpf').open('rb') as f:
        f.seek(offset)
        chunk=f.read(512*1024)
    dec=zlib.decompressobj()
    raw=dec.decompress(chunk)
    assert dec.eof and raw==kit(offset)[:len(raw)]
    return raw,[(offset,len(chunk)-len(dec.unused_data),len(raw))]

def getpage(key):
    if key in KITS:return block_info(KITS[key])
    return unpack(key)
def archive(key):
    if key in KITS:return 'packs.rpf'
    return SOURCES[key][0]


def global_table(prev,keep_head=False):
    # Reuse R1's bounded pools, preserving the positions of existing item names.
    t=pt(prev)
    items=index_items(t,prev)
    looks=var_index(prev,t)
    assert len(items)==19835 and len(looks)==1429
    new=bytearray(prev)
    def exchange(index,src,dst,width):
        a,b=index[src],index[dst]
        new[a+4:a+width]=prev[b+4:b+width]
        new[b+4:b+width]=prev[a+4:a+width]
    for src,dst in AIDS.items():
        # Body items keep their own tag. Exchange the preset payloads directly.
        if src!=BODY:exchange(items,src,dst,88)
    # Both sets already name the right parts within each group. Their
    # references can stay in place, including the compact backing arrays.
    internal=set(GROUPS)|set(GROUPS.values())
    for src,dst in GROUPS.items():
        a,b=looks[src],looks[dst]
        new[a+76:a+80],new[b+76:b+80]=prev[b+76:b+80],prev[a+76:a+80]
    for key,p in items.items():
        parent=u32(new,p+4)
        if parent in ROUTE:
            assert key in ROUTE
            put32(new,p+4,route(parent))
    # Use a direct head definition. Expose it on the child key too.
    if not keep_head:
        new[items[HEAD]+4:items[HEAD]+88]=new[items[PARENT]+4:items[PARENT]+88]
    refs=set()
    for k,p in looks.items():
        if k in internal:continue
        n,r=arr(new,t,p+56)
        refs.update(range(r,r+n*8,8))
    for r in refs:
        put32(new,r,route(u32(prev,r)))
    assert index_items(t,new)==items and var_index(new,t)==looks
    for key,p in looks.items():
        assert direct_list(new,t,p)==[(route(k),w) for k,w in direct_list(prev,t,looks[route(key)])]
    return bytes(new)

def preset_table(prev):
    table=preset_index(prev)
    new=bytearray(prev)
    a,b=table[STOCK],table[ALT]
    assert u32(prev,a+8)==STOCK and u32(prev,b+8)==ALT
    new[a+16:a+48],new[b+16:b+48]=prev[b+16:b+48],prev[a+16:a+48]
    assert preset_index(new)==table and rig(new,a)==rig(prev,b) and rig(new,b)==rig(prev,a)
    return bytes(new)


def compatibility(off):
    orig=kit(off)
    t,ii,vs=indexkit(orig)
    new=bytearray(orig)
    for k,i in ii.items():
        put32(new,i,alias(k))
        put32(new,i+4,alias(u32(orig,i+4)))
    for k,i in vs.items():
        put32(new,i,alias(k))
        n,p=arr(orig,t,i+56)
        for v in range(p,p+n*8,8):put32(new,v,alias(u32(orig,v)))
    if BODY in ii:
        assert off==OTHERS[0] and orig.count(p32(STOCK))==1
        start=mkref(orig,t,ii[BODY]+48)
        q=next(i for i in range(start,start+24*u16(orig,ii[BODY]+56),24) if u32(orig,i)==0x36313cc7)
        slot=mkref(orig,t,q+16)
        assert u32(orig,slot)==STOCK
        put32(new,slot,ALT)
    assert all(p32(h) not in new for h in [*PRIVATE,STOCK])
    assert all(p32(h) not in orig for h in [*BACK,ALT])
    size=len(block_info(off)[0])
    assert new[size:]==orig[size:]
    assert {alias(k):v for k,v in ii.items()}==indexkit(new)[1]
    assert {alias(k):v for k,v in vs.items()}==indexkit(new)[2]
    return bytes(new[:size])


def tables(data):
    if data[:4]==b'PSIN':
        t=pt(data)
        return t,index_items(t,data),var_index(data,t)
    return indexkit(data)

def flatten(data,db,h,history=()):
    t,items,looks=db
    assert h not in history
    result=[]
    for k,pack in direct_list(data,t,looks[h]):
        if k in looks and k not in items:
            result.extend(flatten(data,db,k,history+(h,)))
        else:result.append((k,pack))
    return result

def preset_record(data,t,p):
    n,a=arr(data,t,p+16)
    m,b=arr(data,t,p+32)
    return (data[a:a+8*n],data[b:b+32*m])



