"""Body-only update, without resolving any NPC model. Supports a stock install and R3."""
import json, math, re, struct
from pathlib import Path
import compiler as c
import creator_preset
import deploy
import exporter

WORLD='modmee_world_d058819f.txt'
CARD='Lucia.Body/1'
def is_world(path):
    p=Path(path)
    if p.is_symlink() or not p.is_file() or p.suffix.lower()!='.txt':return False
    with p.open('rb') as h:
        return h.read(92).decode('utf-8-sig','replace').startswith('# Modmee world ')

def snapshot(path):
    p=Path(path)
    if not is_world(p) or p.is_symlink() or p.stat().st_size>262144:raise ValueError('角色状态文件格式或大小不符。')
    return parse_snapshot(p.read_text('utf-8-sig'))

def parse_snapshot(text):
    if not isinstance(text,str) or len(text)>262144:
        raise ValueError('角色状态文件格式或大小不符。')
    lines=text.removeprefix('\ufeff').strip().splitlines()
    if not lines or lines[0].strip()!='# Modmee world 2 3495461279' or not re.fullmatch(r'# End \d+',lines[-1]):
        raise ValueError('需要完整的露西亚 world 2 身体状态文件，暂不接受杰森或未写完的文件。')
    vals={};size=None;items=[]
    for line in lines[1:]:
        parts=line.split()
        if not parts or parts[0].startswith('#'):continue
        if len(parts)==2 and parts[0]=='size' and size is None:
            size=float(parts[1]);continue
        if len(parts)==3 and re.fullmatch('[a-fA-F0-9]{8}',parts[1]):
            k=parts[1].lower()
            if parts[0]=='ctl' and k not in vals:
                val=float(parts[2])
                if not math.isfinite(val):raise ValueError('身体文件中存在无效值。')
                vals[k]=val;continue
            if parts[0]=='item' and re.fullmatch('[a-fA-F0-9]{8}',parts[2]):
                items.append(int(k,16));continue
        raise ValueError('身体文件包含重复或未知记录。')
    if size is None or not vals or not items:raise ValueError('快照缺少角色数据。')
    if not .5<=size<=1.5:raise ValueError('快照中的身高数值超出支持范围。')
    return size,vals,items

def filtered(vals):
    d=c.payload(c.pso_native())
    allowed=creator_preset._available(d)
    use={}
    for k,v in vals.items():
        if k not in allowed:continue
        if type(v) not in (int,float) or not -5<=v<=5:
            raise ValueError('身体参数超出支持范围。')
        use[k]=round(struct.unpack('<f',struct.pack('<f',v))[0],6)
    return use

def previous(vodka):
    if not vodka:return {},None
    mods=Path(vodka)/'mods'
    active=mods/'loose'/exporter.NAME
    if not active.exists():return {},None
    files=deploy._inventory(active)
    prefix='loose/'+exporter.NAME+'/'
    data=exporter.readback(mods,{prefix+k:v for k,v in files.items()})
    return data,files

def get_inspection(game,path,vodka,read_profile):
    game=c.bind_game(game)
    p=Path(path)
    if p.is_dir():
        p=p/'modmee_character.txt' if (p/'modmee_character.txt').is_file() else p/WORLD
    notes=['保留当前的脸、眉睫、妆容、发色和服装。此模式不查找原型。']
    matched=0
    if is_world(p):
        size,vals,items=snapshot(p)
        supplied=filtered(vals)
        matched=len(supplied)
    else:
        pr=read_profile(p)
        size=pr.get('size')
        supplied=filtered(pr.get('body',{}))
        if pr.get('_world_text') or (p.name.lower()=='modmee_character.txt' and (p.parent/WORLD).is_file()):
            sw,vals,items=parse_snapshot(pr['_world_text']) if pr.get('_world_text') else snapshot(p.parent/WORLD)
            if pr.get('_world_only'):
                size=sw
                supplied=filtered(vals)
                matched=len(supplied)
            elif supplied and size and abs(sw-size)<.000002 and all(k in vals and abs(vals[k]-v)<.000002 for k,v in supplied.items()):
                cached=filtered(vals)
                matched=len(cached)
                supplied=cached|supplied
            else:notes.append('保存状态与手动参数不一致，只导入明确保存的数值。')
    if not supplied:raise ValueError('没有识别出可用的身体参数。')
    src,stamp=previous(vodka)
    import pair_height as heights
    installed_sizes = heights.values(src) if src else None
    height_only = False
    if src:
        prev=c.payload(src['rig_PSIN']);ix=c.preset_index(prev)
        if c.ALT not in ix:
            base=heights.read_stock()
            heights.verify_delta(base,base,src)
            height_only=True
    if src and not height_only:
        for h,original in c.LUT.items():
            if h==c.SHARED:continue
            if c.rig(prev,ix[original])!=c.rig(prev,ix[c.STOCK]):
                raise ValueError('已安装的补丁不是同一套身材映射，请改用完整转换。')
        merge=c.rig(prev,ix[c.STOCK])|supplied
        scale=struct.unpack_from('<f',src['metapeds_PSIN'],c.PROP)[0]
        notes.append('已有独立包。未提供的身材项保留当前包数值。')
    else:
        original=c.payload(c.pso_native())
        merge=c.rig(original,c.preset_index(original)[c.STOCK])|supplied
        scale=installed_sizes[0] if installed_sizes else .942
        notes.append('沿用游戏原脸。共用的身材预设会为其他角色保留原值。')
    if size is None:size=scale
    if type(size) not in (int,float) or not .5<=size<=1.5:raise ValueError('身高数值不受支持。')
    if len(merge)>80:raise ValueError('该快照的有效参数数量超出支持范围。')
    return dict(mode='body',game=game,path=p,vodka=Path(vodka).resolve() if vodka else None,stamp=stamp,
                height_only=height_only,installed_sizes=installed_sizes,
                summary={'size':round(float(size),6),'channels':merge,'manual':len(supplied),
                         'matched_world':matched,'notes':notes},supplied=supplied)

def _isolate_stock(original,data):
    """Keep NPCs' two shared presets and retain every stock appearance and outfit."""
    stock=c.kit(c.MAIN)
    model=c.payload(original['model_PSIN'])
    item_chunks=c.check_chunks(original['items_PSIN'],False)
    raw=item_chunks[b'PSIN']
    local=c.localize(stock)
    assert local.count(c.p32(c.STOCK))==1
    private=local.replace(c.p32(c.STOCK),c.p32(c.ALT))
    expanded=c.isolated_database(raw,stock,private,model,stock_only=True)
    database=c.global_table(c.encode_items(raw,expanded),keep_head=True)
    table,index,_=c.tables(database)
    out=bytearray(database)
    pools=c.Pools(database,table,index,out)
    pos=index[c.SHARED]
    row=bytearray(database[pos:pos+88])
    c.put32(row,0,c.PRESERVE[c.SHARED])
    tags=c.tags(database,table,pos+40)
    pools.tagmap.pop(c.frozen(tags))
    pools.words.pop(tuple(tags['36313cc7']),None)
    pools.write_tags(row,tags)
    c.body_redirect(database,table,index,out)
    result=c.regroup(bytes(out),[row],body_only=True)
    # Check every unrelated item and every outfit, including the NPC's copy.
    t,ii,vv=c.tables(raw)
    nt,ni,nv=c.tables(result)
    for k,i in ii.items():
        alias=c.PRESERVE[c.SHARED] if k==c.SHARED else k
        assert c.entry(raw,t,i)==c.entry(result,nt,ni[alias]),c.fmt(k)
    assert c.tags(result,nt,ni[c.AIDS[c.BODY]]+40)['36313cc7']==[c.fmt(c.ALT)]
    assert c.tags(result,nt,ni[c.SHARED]+40)['36313cc7']==[c.fmt(c.STOCK)]
    back={**c.BACK,c.PRESERVE[c.SHARED]:c.SHARED}
    for k in vv:
        got=[(back.get(h,h),palette) for h,palette in c.flatten(result,(nt,ni,nv),k)]
        assert got==c.flatten(raw,(t,ii,vv),k),c.fmt(k)
    data['items_PSIN']=c.rebuild(item_chunks,result)
    for key,off in c.KITS.items():
        if off in c.OTHERS:data[key]=c.compatibility(off)
        if off==0x587a010:data[key]=c.npc(data[key],off,{c.SHARED:c.PRESERVE[c.SHARED]})

def run(job,dest,notify):
    game=c.bind_game(job['game'])
    prior,stamp=previous(job['vodka'])
    if stamp!=job['stamp']:raise ValueError('安装目录已变化，请重新读取配置。')
    import pair_height as heights
    orig=heights.read_stock()
    prior_sizes=heights.values(prior) if prior else (.942,1.027)
    update_body = bool(prior) and not job.get('height_only')
    data=prior.copy() if update_body else orig.copy()
    if not update_body:_isolate_stock(orig,data)
    conf=job['summary']
    c.CONTROL=conf['channels']
    c.PROFILE={'size':conf['size']}
    notify('沿用原脸及妆容，重建身材数据')
    parts=c.check_chunks(orig['rig_PSIN'],False)
    data['rig_PSIN']=c.rebuild(parts,c.set_body(parts[b'PSIN']))
    data=heights.change(orig,data,conf['size'],prior_sizes[1],from_profile=True)
    existing=c.patches(job['vodka']/'mods',len(stamp)) if stamp else {}
    files=exporter.write_ranges(game,data,dest,notify,existing)
    got=exporter.readback(dest,files)
    assert got==data
    reg=c.payload(got['rig_PSIN']);ix=c.preset_index(reg)
    now=c.payload(got['items_PSIN'])
    t,i,v=c.tables(now)
    for key in c.LUT:
        code=int(c.tags(now,t,i[key]+40)['36313cc7'][0],16)
        assert c.rig(reg,ix[code])==conf['channels']
    vanilla=c.payload(orig['rig_PSIN'])
    vi=c.preset_index(vanilla)
    for npc,base_code in ((c.AIDS[c.BODY],c.STOCK),(c.PRESERVE[c.SHARED],c.LUT[c.SHARED])):
        code=int(c.tags(now,t,i[npc]+40)['36313cc7'][0],16)
        assert c.rig(reg,ix[code])==c.rig(vanilla,vi[base_code])
    if update_body:
        old=c.payload(prior['items_PSIN']);new=c.payload(got['items_PSIN'])
        t,i,v=c.tables(new)
        for j in i.values():assert c.entry(old,t,j)==c.entry(new,t,j)
    assert heights.values(got)==(conf['size'],prior_sizes[1])
    manifest={'schema':1,'product':exporter.NAME,'version':'1.0.2.1','mode':'body','files':files,
              'controls':conf['channels'],'size':conf['size'],'notes':conf['notes']}
    (dest/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n','utf8')
    return manifest

