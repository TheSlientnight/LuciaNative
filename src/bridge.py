"""Input, portable cards and export. No game process access or network calls."""
from i18n import phrase, translate
import tempfile, re, json, math
from pathlib import Path
import compiler as c
import exporter
import shapes
import creator_profile, creator_index
from creator_preset import _available

SIGN='Lucia.NativePreset/1'
def unique(d):
    out={}
    for k,v in d:
        if k in out:raise ValueError('角色卡含有重复字段。')
        out[k]=v
    return out

def load_profile(path):
    path=Path(path)
    if path.suffix.lower()!='.json' or path.is_dir():
        profile=creator_profile.load_profile(path)
        if not profile.get('name'):profile['name']=path.stem if path.is_file() else '当前 ModMee 角色'
        return profile
    if not path.is_file() or path.is_symlink() or path.stat().st_size>65536:raise ValueError('角色卡需要是 64 KiB 以内的普通 JSON 文件。')
    obj=json.loads(path.read_text('utf-8-sig'),object_pairs_hook=unique)
    if type(obj)==dict and obj.get('format')==shapes.CARD and set(obj)=={'format','size','body'} and type(obj['body'])==dict and len(obj['body'])<=80:
        return dict(name=path.stem,body=obj['body'],size=obj['size'],only_body=True)
    if (type(obj)!=dict or obj.get('format')!=SIGN
            or set(obj)-{'stock_eyes'}!={'format','source','kit','variation','size','body'}
            or type(obj.get('stock_eyes',False)) is not bool):
        raise ValueError('无法识别这份角色卡，请使用本工具导出的 JSON。')
    for name,n in [('source',16),('kit',8),('variation',8)]:
        if type(obj[name])!=str or re.fullmatch('[0-9a-f]{'+str(n)+'}',obj[name]) is None:raise ValueError('原型字段无效。')
    vals=obj['body']
    if type(vals)!=dict or not 1<=len(vals)<=80:raise ValueError('角色卡的身体参数数量异常。')
    for k,v in vals.items():
        if re.fullmatch('[0-9a-f]{8}',k) is None or type(v) not in (int,float) or not math.isfinite(v) or not -5<=v<=5:raise ValueError('身材参数无效。')
    return dict(name=path.stem,source=obj['source'],look='',kit=int(obj['kit'],16),variation=int(obj['variation'],16),
                size=obj['size'],body=vals,face={},wear={},items=[],unmapped=[],card=True,
                stock_eyes=obj.get('stock_eyes',False))

def saved_values(path,profile,summary):
    """Read an active matching world record only. Never mix a historical profile with today's look."""
    p=Path(path)
    if p.is_dir():p=p/'modmee_character.txt'
    packed=profile.get('_world_text')
    if packed is None and (p.name.lower()!='modmee_character.txt' or not p.is_file()):return {}
    world=p.parent/'modmee_world_d058819f.txt'
    if packed is None and (not world.is_file() or world.is_symlink() or world.stat().st_size>256*1024):return {}
    try:
        size,val,items=shapes.parse_snapshot(packed) if packed is not None else shapes.snapshot(world)
        if abs(size-summary['size'])>0.000001 or not profile['body']:return {}
        if not all(k in val and abs(v-val[k])<0.000002 for k,v in profile['body'].items()):return {}
        if not all(k in items for k in [c.PARTS[c.PARENT],c.PARTS[c.EYES],c.PARTS[0x492eee75],c.PARTS[0x07d27af3]]):return {}
        rig=c.payload(c.pso_native())
        codes=c.preset_index(rig)
        whitelist=set(summary['channels'])
        for ref in c.LUT.values():whitelist.update(c.rig(rig,codes[ref]))
        allowed=whitelist&_available(rig)
        return {k:v for k,v in val.items() if k in allowed and math.isfinite(v) and -2<=v<=2}
    except (ValueError,UnicodeError,AttributeError,OSError):return {}

def locate_profile(path):
    p=Path(path)
    if p.is_dir():
        if (p/'modmee_character.txt').is_file():return p/'modmee_character.txt'
        if (p/shapes.WORLD).is_file():return p/shapes.WORLD
    return p

def match_snapshot(base,path,pr=None):
    from world_source import match_world
    packed=(pr or {}).get('_world_text')
    size,vals,items=shapes.parse_snapshot(packed) if packed is not None else shapes.snapshot(path)
    if pr is not None and not pr.get('_world_only'):
        if not pr['body'] or not pr['size'] or abs(pr['size']-size)>.000002 or not all(
                k in vals and abs(vals[k]-v)<.000002 for k,v in pr['body'].items()):
            raise ValueError('保存状态与配置不匹配。请提供同次保存的 modmee.ini 和原型文件，或选择只更新身材。')
    info=match_world(items,base)
    profile=dict(pr or {})
    cached=shapes.filtered(vals)
    profile.update(body=cached|profile.get('body',{}),size=size,source=info['source'],kit=info['kit'],name='ModMee world',items=items)
    summary=c.configure(info,profile)
    summary['matched_world']=len(cached)
    summary['manual']=len(pr['body']) if pr else 0
    summary['notes'].append('使用快照中的身体数据和已核实的原型。服装和动作由游戏处理。')
    return dict(profile=profile,info=info,summary=summary,game=base,path=Path(path))

def inspect(game,path,number=None,body=False,vodka=None,keep_lucia=False):
    job=_inspect_input(game,path,number,body,vodka)
    if 'choices' in job:return job
    if job.get('mode')!='body':
        from pair_height import values
        job['summary']['stock_eyes']=job['profile'].get('stock_eyes',False)
        prev,stamp=shapes.previous(vodka)
        job.update(installed_sizes=values(prev) if prev else None,stamp=stamp,
                   vodka=Path(vodka).resolve() if vodka else None)
    return select_height(job,keep_lucia)

def select_height(job,keep):
    summary=job['summary']
    saved=job.setdefault('file_size',summary['size'])
    current=job.get('installed_sizes')
    summary['size']=current[0] if current and keep else saved
    if 'profile' in job:job['profile']['size']=summary['size']
    job['keep_lucia']=bool(current and keep)
    return job

def _inspect_input(game,path,number=None,body=False,vodka=None):
    if not __debug__:raise RuntimeError('请使用标准 Python 模式运行以启用校验。')
    base=c.bind_game(game)
    path=locate_profile(path)
    if not path.exists():raise ValueError('找不到指定的角色文件或配置目录。')
    if number is not None and (body or shapes.is_world(path)):
        raise ValueError('只更新身体或从快照自动识别时请勿指定编号。')
    if body:
        return shapes.get_inspection(base,path,vodka,load_profile)
    if shapes.is_world(path):
        return match_snapshot(base,path)
    pr=load_profile(path)
    if pr.get('only_body'):return shapes.get_inspection(base,path,vodka,load_profile)
    if not pr.get('source') and not pr.get('look'):
        if pr.get('_world_text') and pr.get('kit') is None:return match_snapshot(base,path,pr)
        if path.name.lower()=='modmee_character.txt' and (path.parent/shapes.WORLD).is_file() and pr.get('kit') is None:
            return match_snapshot(base,path.parent/shapes.WORLD,pr)
        raise ValueError('文件未记录来源原型。请选包含 modmee.ini 的配置目录、完整的 world 快照，或选择只更新身材。')
    rows=creator_index.list_variants(pr,base)
    if number is not None:
        if pr.get('variation') is not None or pr.get('kit') is not None:
            if not any(r['index']==number and pr.get('kit') in (None,r['kit']) and pr.get('variation') in (None,r['index'],r['variation']) for r in rows):
                raise ValueError('所选编号与文件内记录的原型冲突。')
        pr['variation']=number
    if len(rows)>1 and pr.get('kit') is None and pr.get('variation') is None and not pr.get('items'):
        return {'choices':rows}
    info=creator_index.resolve_kit(pr,base)
    summary=c.configure(info,pr)
    count=summary['manual']
    saved=saved_values(path,pr,summary)
    if saved:
        pr['body']=saved|pr['body']
        summary=c.configure(info,pr)
        summary['manual']=count
    summary['matched_world']=len(saved)
    if not saved and (pr.get('_world_text') or (path.name.lower()=='modmee_character.txt' and (path.parent/shapes.WORLD).is_file())):
        summary['notes'].append('未能核实快照与当前原型和手调值完全一致。已沿用原型预设和明确保存的参数。')
    return {'profile':pr,'info':info,'summary':summary,'game':base,'path':Path(path)}

def card(job):
    if job.get('mode')=='body':
        return dict(format=shapes.CARD,size=job['summary']['size'],body=dict(sorted(job['supplied'].items())))
    src=job['info']
    summary=job['summary']
    result=dict(format=SIGN,source=src['source'],kit=c.fmt(src['kit']),variation=c.fmt(src['variation']),
                size=summary['size'],body=dict(sorted(summary['channels'].items())))
    if summary.get('stock_eyes'):result['stock_eyes']=True
    return result

def write_card(job,path):
    p=Path(path)
    if p.suffix.lower()!='.json':raise ValueError('分享卡的文件扩展名为 .json。')
    with p.open('x',encoding='utf8') as h:json.dump(card(job),h,ensure_ascii=False,indent=2)
    return p

def label(job):
    if job.get('mode')=='body':return 'Lucia-Body'
    row=job['info']
    return f"Lucia-{row['model']:08x}-{row['index']:02d}"

def describe(job,language='zh'):
    body=describe_source(job,language)
    if job.get('installed_sizes'):
        j=job['installed_sizes'][1]
        choice="保留已安装的露西亚身高" if job.get("keep_lucia") else "使用文件中的露西亚身高"
        return translate(choice,language)+translate(phrase('    ·    杰森保持 {0:.3f}\n',j),language)+body
    return body

def describe_source(job,language='zh'):
    def t(key,*values):
        return translate(phrase(key,*values) if values else key,language)
    if 'choices' in job:
        return t('文件只记录了人物名称，请在列表中选择游戏里使用的原型编号。')
    s=job['summary']
    notes=[t(note) for note in s['notes']]
    if job.get('mode')=='body':
        return t('仅更新身体     身高 {0:.4f}\n已读取 {1} 项，合并后 {2} 项。\n\n',
                 s['size'],s['manual'],len(s['channels']))+'\n'.join(notes)
    i=job['info']
    makeup=[t(x) for k,x in [(c.SLOT_EYE,'眼妆'),(c.SLOT_LIP,'唇妆')] if k in s['makeup']]
    eyes=c.fmt(c.EYES) if s.get('stock_eyes') else s['eyes']
    lines=[t('原型  {0}   ·   #{1}   ·   {2}',i['name'],i['index'],c.fmt(i['kit'])),
           t('头部  {0}      眼睛  {1}      身高  {2:.4f}',s['head'],eyes,s['size']),
           t('身材合计  {0} 项     配置 {1} 项     匹配快照 {2} 项（可能重合）',
             len(s['channels']),s['manual'],s['matched_world']),
           t('原型妆容  ')+((', ' if language=='en' else '、').join(makeup) or t('无独立眼唇妆')),
           t('游戏继续管理发型、发色、服装、纹身及轮盘配件。')]
    if s.get('stock_eyes'):
        lines.insert(2,t('使用露西亚原版眼睛，保留所选原型的脸、眉毛、睫毛和身材。'))
    elif s.get('inherit_eyes'):
        lines.insert(2,t('眼睛将沿用所选原型的父级资源，跳过空白覆盖。'))
    if notes:lines+=['',t('转换限制')]+['· '+note for note in notes]
    return '\n'.join(lines)

def compile_job(job,base,notify):
    if not __debug__:raise RuntimeError('请使用标准 Python 模式运行以启用校验。')
    if job.get('mode')=='body':
        base.mkdir(exist_ok=True,parents=True)
        return shapes.run(job,base,notify)
    # Re-establish the source context in case a different file was previewed.
    c.bind_game(job['game'])
    result=c.configure(job['info'],job['profile'])
    if any(result[key]!=job['summary'][key] for key in ('channels','size','head','eyes','inherit_eyes')):
        raise ValueError('预览已变动，请重新读取。')
    sizes=job.get('installed_sizes')
    return exporter.compile_package(job['game'],base,job['info'],job['profile'],job['summary'],notify,
                                    jason_size=sizes[1] if sizes else None)

def run_build(job,output=None,vodka=None,notify=print):
    if (output is None)==(vodka is None):raise ValueError('必须且只能指定一种输出方式。')
    if output is not None:
        output=Path(output).resolve()
        if not output.is_dir():raise ValueError('请选择已有的导出目录。')
        if output.is_relative_to(job['game']) or any(q.lower() in ('plugins','loose','mods') for q in output.parts):
            raise ValueError('导出目录请选择游戏及加载器以外的位置。')
        dest=output/label(job)
        j=2
        while dest.exists():
            dest=output/(label(job)+'-'+str(j));j+=1
    with tempfile.TemporaryDirectory(prefix='LuciaBuild-',dir=output) as temp:
        pkg=Path(temp)/'package'
        manifest=compile_job(job,pkg,notify)
        if vodka is not None:
            from deploy import install
            if Path(vodka).resolve()!=job['vodka']:
                raise ValueError('安装目录已变化，请重新读取。')
            manifest['expected_before']=job['stamp']
            return install(pkg,Path(vodka),manifest)
        write_card(job,pkg/(label(job)+'.lucia.json'))
        (pkg/'Readme.txt').write_text(
            'For matching 1.0.2.1 game files only. On the destination PC, open the included JSON in Lucia Native and choose Build and install.\n'
            'Use only one Lucia919Native package at a time. Share only the JSON. The .bin files contain local game data.\n\n'
            '仅用于匹配的 1.0.2.1 游戏文件。建议在目标电脑用 Lucia Native 打开同目录的 JSON 重新生成并安装。\n请勿同时启用两份 Lucia919Native。生成的 .bin 包含本地游戏数据，分享时请单独发送 JSON。\n','utf-8-sig')
        pkg.rename(dest)
        return phrase('导出完成  {0}',dest)

