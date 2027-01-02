"""Static Lucia appearance compiler for game 1.0.2.1. One job at a time."""
from i18n import phrase, term
import os
from build_offline import *
import build_offline as lib
from creator_preset import compose_controls
from creator_index import read_donor

EXPECTED={"activities_PSIN":"359ab8361f1a989c090f9c42ef78c832339c9adad1fcebd45abe6e2ad1f5fdef","model_PSIN":"8423d936c6512085753ce670f3c35c28234527308011227ffd5bfd6aa03d47aa","items_PSIN":"f0c954f4b1ba5a59b90bfbdba4ab1cbc900955f78deb3d57b3308d33d67c1217","rig_PSIN":"94d724ab2863aed537a2f2f098fbe2294ef7021851d2fa0f8522686853429a50","metapeds_PSIN":"3f4ea7be260b7f8a00768a445f5ece554a961e11cd5c5c5916e4918cdb6c2a43"}
KITS['compat_0587a010']=0x587a010
KITS['jason_PRD0']=0x63fe010
SOURCES['metapeds_PSIN']=('packs.rpf',0x11d1ff000)
ORIGINAL_SIZES['metapeds_PSIN']=0x14c548
PROP=0xbd5fc
LUT={0xd3dd051d:0x6b0ca890,0x29a6278b:0x5e18be56,0x22a15897:0x95072ac5,0x0493f95d:0x31167f3d,
     0x9d40f390:0x63c708e9,0xe3213548:0x328e127b,0x595dfcfc:0x9e4709a0,0x4f23a9d1:0x11f4b2bd,
     0x4eec8703:0x7d3e30da,0x60b2aa8f:0x71d41a06,0x7a9cf563:0xb869946c}


SHARED=0x29a6278b
PRESERVE={k:0x91913001+i for i,k in enumerate((0xd76e68c3,0xaaca11b0,0x5305781b,0x2e50b2e8,SHARED))}
PALETTE=0x44e21c90
SLOT_EYE=0x91913010
SLOT_LIP=0x91913011
HEAD_TYPES={0x424f80a0,0x9f7ce58f,0x2b7f9bc8}
TINT={0x72c83830,0x776b20b8}
def bind_game(install):
    base=Path(install).resolve()
    if not all((base/k).is_file() and (base/k).stat().st_size==n for k,n in [('packs.rpf',4798213264),('anim.rpf',4407626384)]):
        raise ValueError('请选择含 packs.rpf 和 anim.rpf 的 1.0.2.1 游戏目录。仅支持匹配的原始资源。')
    lib.game=base
    return base

def configure(info,profile):
    global DONOR,DS,DI,DV,PROFILE,LOOKS,MAKE,TONE,LASH,BROW,PARTS,ATTACH,CONTROL,NOTES,SCENES
    DONOR=read_donor(lib.game,info['offset'])
    DS,DI,DV=indexkit(DONOR)
    PROFILE=profile.copy()
    NOTES=list(profile.get('unmapped',[]))
    var=info['variation']
    pieces=parts(DONOR,var)[0]
    classes=defaultdict(list)
    for h in pieces:
        if h in DI:classes[u32(DONOR,DI[h]+24)].append(h)
    def choose(kind,label,required=True):
        values=list(dict.fromkeys(classes.get(kind,())))
        if len(values)>1:raise ValueError(phrase('原型有多套{0}，暂时不能安全合并。', term(label)))
        if values:return values[0]
        if required:raise ValueError(phrase('此原型缺少可独立导入的{0}部件。', term(label)))
        return None
    def parent(key):
        h=u32(DONOR,DI[key]+4)
        if not h or h not in DI:raise ValueError(phrase('原型部件 {0} 缺少父级定义。', fmt(key)))
        return h
    head=choose(0x378ad10c,'头部',False)
    if not head:
        possible=[h for h in pieces if h in DI and not u32(DONOR,DI[h]+24) and u32(DONOR,DI[h]+4)==0xa3bfa046 and tags(DONOR,DS,DI[h]+40).get('2d497cdb')==['f68e1ec3']]
        if len(possible)!=1:raise ValueError('此原型的头部继承结构暂不支持。')
        head=possible[0]
        temp=bytearray(DONOR)
        put32(temp,DI[head]+24,0x378ad10c)
        DONOR=bytes(temp)
    eyes=choose(EYE_KIND,'眼睛')
    upper=choose(0x3817131d,'上身')
    lower=choose(0x44925bfd,'下身')
    eyelash=choose(0x83a664e7,'睫毛')
    brow=choose(0x7c50ad43,'眉毛')
    if parent(head)!=0xa3bfa046 or parent(parent(eyes))!=EYE_ROOT or parent(upper)!=0xb52b167e or parent(lower)!=0x8b28959c:
        raise ValueError('此原型和露西亚的头部、眼睛或身体骨架不兼容。未生成半成品。')
    PARTS={0x202cc73f:head,EYE_PARENT:parent(eyes),EYES:eyes,0x492eee75:upper,0x07d27af3:lower}
    lib.PARTS=PARTS
    LOOKS=dict(zip(tuple(PRESERVE)[:4],(parent(eyelash),parent(brow),eyelash,brow)))
    MAKE={k:v for k,v in [(SLOT_EYE,choose(0x424f80a0,'眼妆',False)),(SLOT_LIP,choose(0x9f7ce58f,'唇妆',False))] if v}
    TONE=choose(0x2b7f9bc8,'肤色参考',False)
    LASH=choose(0xbb5a1e47,'睫毛色',False)
    BROW=choose(0xbc5d1108,'眉色',False)
    if not MAKE:NOTES.append('原型没有独立眼妆或唇妆。')
    SCENES=payload(getpso(*SOURCES['model_PSIN']))
    itemdb=payload(getpso(*SOURCES['items_PSIN']));tt,ii,vi=tables(itemdb)
    for key,label in [(TONE,'原型肤色参考'),(LASH,'原型睫毛色'),(BROW,'原型眉色')]:
        if key and (key not in ii or entry(itemdb,tt,ii[key])!=entry(DONOR,DS,DI[key])):
            NOTES.append(phrase('{0}缺少匹配的常驻记录，保留游戏默认值。', term(label)))
            if key==TONE:TONE=None
            elif key==LASH:LASH=None
            else:BROW=None
    ATTACH=[*MAKE]+([TONE] if TONE else [])
    LASH=LASH or 0x72c83830
    BROW=BROW or 0x776b20b8
    for key in list(LOOKS.values())+list(MAKE.values())+list(PARTS.values()):
        i=DI[key]
        if u16(DONOR,i+80) or u32(DONOR,i+8)>1:
            raise ValueError(phrase('该原型含特殊多层部件 {0}，暂不支持。', fmt(key)))
        if u32(DONOR,i+8) and key not in MAKE.values():
            try:plain_asset(DONOR,DS,i)
            except AssertionError:raise ValueError(phrase('部件 {0} 依赖未支持的嵌套资源。', fmt(key))) from None
    for k,n in [(0x202cc73f,5),(0xdde93772,5),(0x9b098d4e,3),(0x492eee75,3),(0x07d27af3,3)]:
        tag=tags(DONOR,DS,DI[PARTS[k]]+40)
        if not 1<=len(tag)<=n or any(len(x)!=1 for x in tag.values()):
            raise ValueError('该原型的头部或躯干结构不在当前支持范围内，未修改任何游戏文件。')
    size=PROFILE.get('size')
    if size is None:
        size=.942
        NOTES.append('文件未记录身高，沿用露西亚的 0.942。')
    if not isinstance(size,(int,float)) or isinstance(size,bool) or not math.isfinite(size) or not .5<=size<=1.5:
        raise ValueError('身高数值超出当前可验证范围。')
    PROFILE['size']=round(float(size),6)
    params,msg=compose_controls(DONOR,var,profile,payload(pso_native()))
    NOTES.extend(msg)
    CONTROL={k:round(struct.unpack('<f',struct.pack('<f',v))[0],6) for k,v in params.items()}
    if not 1<=len(CONTROL)<=80:raise ValueError('没有可用的原生身材预设，无法安全生成替换包。')
    eye_item=entry(DONOR,DS,DI[eyes])
    eye_base=entry(DONOR,DS,DI[parent(eyes)])
    return {'channels':CONTROL.copy(),'size':PROFILE['size'],'notes':NOTES[:],'makeup':list(MAKE),
            'inherit_eyes':inherited_eye(eye_item,eye_base)!=eye_item,
            'manual':len(set(profile['body'])&set(CONTROL)), 'head':fmt(head),'eyes':fmt(eyes)}

def set_body(raw):
    full=append_float_preset(raw,ALT,CONTROL)
    current=bytearray(preset_table(encode_rig(raw,full)))
    ix=preset_index(current)
    q=ix[STOCK]
    for k,v in LUT.items():
        if k==SHARED:continue
        pos=ix[v]
        current[pos+16:pos+48]=current[q+16:q+48]
        assert rig(current,pos)==CONTROL
    return bytes(current)
def tint(k):
    return LASH if k==0x72c83830 else BROW if k==0x776b20b8 else k

def set_height(d):
    assert d[0xbd4c0:0xbd4cc]==struct.pack('<QI',0x6b13b6b43f959856,0xe472b687)
    assert [i for i in range(64,len(d),384) if u32(d,i+8)==0xe472b687]==[0xbd4c0]
    assert d[PROP:PROP+4]==struct.pack('<f',.942)
    assert d[PROP+384:PROP+388]==struct.pack('<f',1.027)
    return d[:PROP]+struct.pack('<f',PROFILE['size'])+d[PROP+4:]


def change_activities(data):
    t=pt(data)
    info=global_views(data)
    keys=[int(key,16) for key in info]
    start=[]
    out=bytearray(data)
    for key in keys:
        root=mkref(data,t,key+16)
        p=next(q for q in range(root,root+40*u16(data,key+24),40) if u32(data,q)==0x3db5f65a)
        assert u16(data,p+24)==u16(data,p+26)==24
        start.append(p)
    first,second=map(lambda p:mkref(data,t,p+16),start[:2])
    assert first==0x5e018 and second==0x5e338
    assert all(data[mkref(data,t,p+16):mkref(data,t,p+16)+192]==data[first:first+192] for p in start)
    items=list(struct.iter_unpack('<II',data[first:first+192]))
    assert items==sorted(items) and all(q==0 for k,q in items)
    append=ATTACH
    items=sorted([(tint(k),q) for k,q in items]+[(k,0) for k in append])
    assert len(set(items))==len(items)==24+len(ATTACH)
    # Keep the adjacent list and every other actor's bytes intact.
    nextrow=0x44b8
    follow=mkref(data,t,nextrow+16)
    assert follow==first+192 and u16(data,nextrow+24)==4
    assert data.count(data[nextrow+16:nextrow+24])==1
    out[second:second+32]=data[follow:follow+32]
    set_ref(out,nextrow+16,encoded_ref(t,second))
    out[first:first+len(items)*8]=b''.join(struct.pack('<II',*pair) for pair in items)
    for row in start:
        set_ref(out,row+16,encoded_ref(t,first))
        struct.pack_into('<HH',out,row+24,len(items),len(items))
    for i in range(0x4130,0x42b0,32):
        loc=mkref(data,t,i+16)
        for q in range(loc,loc+40*u16(data,i+24),40):
            if q in start:continue
            p=mkref(data,t,q+16)
            x=mkref(out,t,q+16)
            size=u16(data,q+24)*8
            assert data[p:p+size]==out[x:x+size]
    return bytes(out)

def npc(data,off,aliases=PRESERVE):
    whole=data+kit(off)[len(data):]
    t,ix,vx=indexkit(whole)
    new=bytearray(whole)
    for k,i in ix.items():
        if k in aliases:put32(new,i,aliases[k])
        p=u32(whole,i+4)
        if p in aliases:put32(new,i+4,aliases[p])
    for k,i in vx.items():
        n,r=arr(whole,t,i+56)
        for p in range(r,r+8*n,8):
            if u32(whole,p) in aliases:put32(new,p,aliases[u32(whole,p)])
    assert all(p32(k) not in new for k in aliases)
    assert whole[len(data):]==new[len(data):]
    return bytes(new[:len(data)])

def frozen(dct):
    return tuple(sorted((k,tuple(x)) for k,x in dct.items()))

class Pools:
    def __init__(self,data,table,definitions,out):
        self.data,self.t,self.ix,self.out=data,table,definitions,out
        self.tagmap=defaultdict(list)
        self.assets=defaultdict(list)
        self.words={}
        self.used=set()
        for k,i in definitions.items():
            n,r=arr(data,table,i+8)
            if n:self.assets[data[r:r+n*184]].append(i)
            maps=tags(data,table,i+40)
            self.tagmap[frozen(maps)].append(i)
            q=mkref(data,table,i+48)
            for l,(key,words) in enumerate(maps.items()):
                j=q+24*l
                assert u32(data,j)==int(key,16)
                if len(words)>1 or mkref(data,table,j+16)//65536>33:
                    self.words[tuple(words)]=data[j+8:j+24]
    def borrow(self,collection,length,offset):
        data,bt=self.data,self.t
        for key,owners in collection.items():
            if len(owners)<2 or len(key)!=length:continue
            fixed=owners[0]
            for i in owners[1:]:
                if i in self.used:continue
                q=mkref(data,bt,i+offset)
                if i//65536==11:continue
                if offset==16 and q//65536!=51:continue
                if not q or q==mkref(data,bt,fixed+offset):continue
                if data.count(data[i+offset:i+offset+8])!=1:continue
                if offset==48:
                    if any(u32(data,r+8)!=1 or u32(data,r+12)!=1 or
                           data.count(data[r+16:r+24])!=1 for r in range(q,q+24*length,24)):continue
                self.used.add(i)
                self.out[i+offset:i+offset+8]=data[fixed+offset:fixed+offset+8]
                return q
        raise ValueError(('no area',length,offset))
    def write_tags(self,row,dct):
        out=self.out
        same=self.tagmap.get(frozen(dct))
        if same:
            row[40:64]=self.data[same[0]+40:same[0]+64]
            return
        loc=self.borrow(self.tagmap,len(dct),48)
        set_ref(row,48,encoded_ref(self.t,loc))
        struct.pack_into('<HH',row,56,len(dct),len(dct))
        for n,(name,vals) in enumerate(sorted(dct.items())):
            j=loc+n*24
            put32(out,j,int(name,16))
            if tuple(vals) in self.words:out[j+8:j+24]=self.words[tuple(vals)]
            else:put32(out,mkref(out,self.t,j+16),int(vals[0],16))
    def make(self,k,src,parent,updated=None):
        pos=DI[src]
        row=bytearray(DONOR[pos:pos+88])
        assert not u16(row,80)
        put32(row,0,k)
        put32(row,4,parent)
        info=entry(DONOR,DS,pos)
        asset=info[2]
        if asset:
            if asset in self.assets:
                p=self.assets[asset][0]
                row[8:24]=self.data[p+8:p+24]
            else:
                assert len(asset)==184 and plain_asset(DONOR,DS,pos)==asset
                spare=self.borrow(self.assets,184,16)
                self.out[spare:spare+184]=asset
                set_ref(row,16,encoded_ref(self.t,spare))
        self.write_tags(row,updated if updated is not None else info[3])
        return row



def decorated_tags(src):
    extra=entry(DONOR,DS,DI[src])[3].copy()
    role=SLOT_EYE if src==LOOKS[0x5305781b] else SLOT_LIP if src==LOOKS[0x2e50b2e8] else 0
    if role in MAKE:
        face=entry(DONOR,DS,DI[MAKE[role]])[3]
        for name in ('bc242c1e','d9f1087b'):
            if name in face:extra[name]=face[name]
    return extra
def body_redirect(raw,tt,ix,out):
    p=ix[SHARED]
    ta=tags(raw,tt,p+40)
    assert ta['36313cc7']==[fmt(LUT[SHARED])]
    first=mkref(raw,tt,p+48)
    j=next(n for n in range(first,first+24*len(ta),24) if u32(raw,n)==0x36313cc7)
    assert raw.count(raw[j+16:j+24])==1
    put32(out,mkref(raw,tt,j+16),STOCK)

def eye_looks(data):
    table,ix,vx=tables(data)
    out=bytearray(data)
    pools=Pools(data,table,ix,out)
    newrows=[]
    for key,alias0 in PRESERVE.items():
        p=ix[key];r=bytearray(data[p:p+88])
        put32(r,0,alias0)
        parent=u32(r,4)
        if parent in PRESERVE:put32(r,4,PRESERVE[parent])
        if key==SHARED:
            # Retain the original preset in the NPC's private record.
            tags0=tags(data,table,p+40)
            refs=pools.tagmap.pop(frozen(tags0))
            pools.words.pop(tuple(tags0['36313cc7']),None)
            pools.write_tags(r,tags0)
            pools.tagmap[frozen(tags0)]=refs
        newrows.append(r)
    body_redirect(data,table,ix,out)
    for key,src in LOOKS.items():
        parent=u32(DONOR,DI[src]+4)
        if parent in LOOKS.values():parent=next(k for k,v in LOOKS.items() if v==parent)
        assert parent in ix
        row=pools.make(key,src,parent,decorated_tags(src))
        out[ix[key]:ix[key]+88]=row
    for key,src in MAKE.items():
        assert key not in ix and key not in vx
        newrows.append(pools.make(key,src,0))
    for key in (TONE,LASH,BROW):
        if not key or key not in DI:continue
        assert entry(data,table,ix[key])==entry(DONOR,DS,DI[key])
    reuse_words(data,table,out)
    return regroup(bytes(out),newrows)

def reuse_words(data,table,out):
    # The duplicated original 7-word suitability list now has another owner.
    # Its old backing cells are unused after tag interning.
    slots=set(range(0x1fad54,0x1fad70,4))
    reloc={}
    refs=[]
    for name,n,o in table:
        if name!=0x100:continue
        for r in range(o,o+n,24):
            num=u32(out,r+8)
            dst=mkref(out,table,r+16)
            if dst<0x1fad70 and dst+4*num>0x1fad54:
                slots.difference_update(range(dst,dst+4*num,4))
            if dst//65536==32 and num==1 and u32(out,dst)!=u32(data,dst):
                refs.append((r,dst,u32(out,dst)))
    for cell in slots:
        assert not out.count(struct.pack('<Q',encoded_ref(table,cell)))
    for r,dst,val in refs:
        if val not in reloc:
            if not slots:raise ValueError('妆容颜色表没有足够的专属空间。')
            addr=min(slots);slots.remove(addr)
            reloc[val]=addr
            put32(out,addr,val)
        set_ref(out,r+16,encoded_ref(table,reloc[val]))
        out[dst:dst+4]=data[dst:dst+4]
    assert out[32*65536:33*65536]==data[32*65536:33*65536]


def list3(d,t,i,k,primary):
    pairs=direct_list(d,t,i)
    if k in [0x91912001,0x7674be54]:
        pairs=[(PRESERVE.get(h,h),p) for h,p in pairs]
    if k in primary or k==0x3a30a5f3:
        pairs=[(tint(h),p) for h,p in pairs]
        pairs=[(h,p) for h,p in pairs if h not in {0xcd4ec2e1,0xe273557a,0xade284b5,0xd2f0c8dc,0xf11308d5,0x6e06857a,0x10db4714,0xebe7c1e6,0x998e97a4}]
    if k in (0x0bf1ad68,0xd5a7889f,0x04ae0608):
        pairs.extend((h,PALETTE) for h in ATTACH)
    return pairs

def regroup(data,rows,body_only=False):
    tab,ix,vx=tables(data)
    seg=[bytearray(data[o:o+n]) for _,n,o in tab]
    base=seg[15]
    seg[3]+=b''.join(rows)
    struct.pack_into('<II',base,8,*([len(seg[3])//88]*2))
    if body_only:
        pairs={k:direct_list(data,tab,i) for k,i in vx.items()}
        pairs[0x7674be54]=[(PRESERVE.get(h,h) if h==SHARED else h,p) for h,p in pairs[0x7674be54]]
    else:
        primary={v for h,v,s in modvars(SCENES,0xe472b687)}
        pairs={k:list3(data,tab,i,k,primary) for k,i in vx.items()}
    encoded={k:b''.join(struct.pack('<II',*z) for z in p) for k,p in pairs.items() if p}
    order=sorted(encoded,key=lambda k:arr(data,tab,vx[k]+56)[1])
    pool=bytearray()
    offsets={}
    def use(blob):
        j=pool.find(blob)
        while j!=-1 and j%8:j=pool.find(blob,j+1)
        if j!=-1:return j
        j=len(pool)
        if j and blob[:8]==pool[-8:]:
            pool.extend(blob[8:])
            return j-8
        pool.extend(blob)
        return j
    larger=bytearray()
    for k in order:
        if len(encoded[k])>=24:larger.extend(encoded[k]+b'\xff'*8)
    edges=defaultdict(list)
    for k in reversed(order):
        if len(encoded[k])>=16:edges[encoded[k][:8]].append(k)
    for k in order:
        if k in offsets:continue
        if len(encoded[k])<24 and encoded[k] in larger:continue
        offsets[k]=use(encoded[k])
        while len(pool)>0 and edges[bytes(pool[-8:])]:
            nxt=edges[bytes(pool[-8:])].pop()
            if nxt not in offsets:offsets[nxt]=use(encoded[nxt])
    for k in order:
        if k not in offsets:offsets[k]=use(encoded[k])
    for k,pos in offsets.items():
        start=vx[k]-tab[7][2]
        struct.pack_into('<IIQ',seg[7],start+56,len(pairs[k]),len(pairs[k]),(pos<<20)|9)
    cap=tab[9][2]-tab[3][2]-sum((len(z)+15)&~15 for z in seg[3:8])

    assert len(pool)<=cap
    seg[8]=pool+bytes(cap-len(pool))
    result=bytearray(data[:tab[0][2]])
    for b,s in enumerate(seg):
        put32(result,8+16*b+4,len(s))
        result+=s
        _,n,o=tab[b]
        pad=(-len(s))%16
        result+=(data[o+n:o+n+pad] if n==len(s) else b'\x70'*pad)
    assert len(result)==len(data)
    tb,ii,vv=tables(result)
    assert tb[9:]==tab[9:] and len(ii)==len(ix)+len(rows)
    for k,i in vv.items():assert direct_list(result,tb,i)==pairs[k]
    for k,i in ix.items():assert entry(result,tb,ii[k])==entry(data,tab,i)
    return compact_pages(bytes(result))

def compact_pages(raw):
    t,ii,vv=tables(raw)
    result=bytearray(raw)
    for page,records,delta in [(9,ii,40),(29,vv,8),(30,vv,8)]:
        used={}
        for key,site in records.items():
            if (site+delta+8)//65536!=page:continue
            w=site+delta
            sig=frozen(tags(raw,t,w))
            if sig not in used:used[sig]=w
            earlier=used[sig]
            result[w+8:w+16]=raw[earlier+8:earlier+16]
            assert tags(result,t,w)==tags(raw,t,w)
    return bytes(result)

def assemble(progress=print,stock_eyes=False):
    """Compile against raw stock tables. Do not read R1/R2/R3 artifacts."""
    full={}
    for key,expected in EXPECTED.items():
        raw,_=unpack(key)
        if digest(raw)!=expected:
            raise ValueError(phrase('游戏版本或原始资源不匹配，停止生成。{0}', key))
        full[key]=check_chunks(raw,False)
    progress('已核对五张原始资源表')
    stock=kit(MAIN)
    model=full['model_PSIN'][b'PSIN']
    catalog=full['items_PSIN'][b'PSIN']
    act=full['activities_PSIN'][b'PSIN']
    rigdata=full['rig_PSIN'][b'PSIN']
    size=PROFILE['size']
    # Use the same bounded native rows for all compatible source variants.
    base=patch_parts(stock,btabl(stock),DONOR,ALT,stock_eyes)
    look,model2,_=patch_looks(stock,base,model,size)
    tmp=localize(look)
    base2=patch_parts(stock,btabl(stock),DONOR,STOCK,stock_eyes)
    local,check_model,_=patch_looks(stock,base2,model,size)
    assert check_model==model2
    _,ix,_=indexkit(local)
    prd=bytearray(local)
    prd[ix[HEAD]+4:ix[HEAD]+88]=local[ix[PARENT]+4:ix[PARENT]+88]
    progress('已建立自控视角和同伴共用的头部及躯干')
    expanded=isolated_database(catalog,stock,tmp,model)
    instance=global_table(encode_items(catalog,expanded))
    result=eye_looks(instance)
    progress('已处理眉睫、妆容和共用部件')
    rig3=set_body(rigdata)
    sections={'items_PSIN':result,'activities_PSIN':change_activities(act),'model_PSIN':model2,
               'rig_PSIN':rig3,'metapeds_PSIN':set_height(full['metapeds_PSIN'][b'PSIN'])}
    changed={key:rebuild(full[key],data) for key,data in sections.items()}
    changed['lucia_PRD0']=bytes(prd)
    for key,off in KITS.items():
        if off==MAIN:continue
        data=compatibility(off) if off in OTHERS else block_info(off)[0]
        if off in (OTHERS[0],0x587a010):data=npc(data,off)
        changed[key]=data
    progress('已合成身高和各等级的身材数据')
    validate(changed,stock_eyes)
    return changed

def validate(changed,stock_eyes=False):
    """Resolve both direction keys and original outfit lists after conversion."""
    d=payload(changed['items_PSIN']);t,ii,vv=tables(d)
    raw=payload(getpage('items_PSIN')[0]);ot,oi,ov=tables(raw)
    local=changed['lucia_PRD0'];lt,li,lv=tables(local)
    fc=payload(changed['rig_PSIN']);idx=preset_index(fc)
    orig=payload(getpage('rig_PSIN')[0]);origix=preset_index(orig)
    assert len(idx)==len(origix)+1
    for h,i in origix.items():
        if h in set(LUT.values())-{LUT[SHARED]}:continue
        assert preset_record(orig,pt(orig),i)==preset_record(fc,pt(fc),idx[h])
    for k in LUT:
        tag=tags(d,t,ii[k]+40)
        h=int(tag['36313cc7'][0],16)
        assert rig(fc,idx[h])==CONTROL
    for k,src in {**PARTS,HEAD:PARTS[PARENT]}.items():
        current=entry(d,t,ii[k]);ref=entry(DONOR,DS,DI[src])
        if stock_eyes and k in (EYES,EYE_PARENT):
            ref=entry(raw,ot,oi[k])
        elif k==EYES:
            ref=inherited_eye(ref,entry(DONOR,DS,DI[PARTS[EYE_PARENT]]))
        assert current[1:]==ref[1:] and current[0]==(EYE_PARENT if k==EYES else ref[0])
        assert current==entry(local,lt,li[k])
    # Check the effective base drawable in both tables, independently of the
    # preview and before accepting a package read back from compressed blocks.
    for buf,table,index in ((d,t,ii),(local,lt,li)):
        child=entry(buf,table,index[EYES])
        parent=entry(buf,table,index[child[0]])
        assert parent[0]==EYE_ROOT and EYE_ROOT in index
        if not child[2]:
            assert len(parent[2])==184 and any(parent[2][8:16])
            assert u32(parent[2],0)==PALETTE
    for k,src in {**LOOKS,**MAKE}.items():
        current=entry(d,t,ii[k]);ref=entry(DONOR,DS,DI[src])
        assert current[1:3]==ref[1:3] and current[4]==ref[4] and current[3]==decorated_tags(src)
    for k,j in oi.items():
        if k in PRESERVE:
            origrow=entry(raw,ot,j)
            ref=entry(d,t,ii[PRESERVE[k]])
            assert ref[1:]==origrow[1:] and ref[0]==PRESERVE.get(origrow[0],origrow[0])
        elif k not in AIDS:
            assert entry(raw,ot,j)==entry(d,t,ii[k]),fmt(k)
    assert len(ii)==len(oi)+len(AIDS)+len(PRESERVE)+len(MAKE)
    m=payload(changed['model_PSIN'])
    count=0
    for typ,v,s in modvars(m,0xe472b687):
        pieces=flatten(d,(t,ii,vv),v)
        ids=[h for h,p in pieces]
        if v==0x7a93453c:
            assert ids==[0x147c7e03,0x409eed4b]
            continue
        assert all(ids.count(x)==1 for x in (HEAD,EYES,*ATTACH)) and BODY in ids
        assert (EYES,PALETTE) in pieces
        if typ==0x65ca734a:assert {0x94dc8fc6,0xb49856c4}<=set(ids)
        def relevant(pairs):
            return [(x,p) for x,p in pairs if x not in ii or u32(d,ii[x]+24) not in HEAD_TYPES|{0xbb5a1e47,0xbc5d1108}]
        assert relevant(pieces)==relevant(flatten(local,(lt,li,lv),v))
        count+=1
    assert count==271
    model=payload(changed['metapeds_PSIN'])
    assert model[PROP:PROP+4]==struct.pack('<f',PROFILE['size'])
    act=global_views(payload(changed['activities_PSIN']))
    for rec in act.values():
        assert {EYES,*ATTACH}<=set(rec[0x3db5f65a])
    assert len(act)==6



