"""Export new packages only. No imported code, loader settings or game writes."""
from i18n import phrase
import concurrent.futures as cf
import json, tempfile, hashlib, sys, time
from pathlib import Path
import makepatch as mp
import compiler as c
import compression

NAME='Lucia919Native'
DLL='vicerpf_mods.dll'
LOADER='648f3f5ffa1f3d03bf9da1648b0c91e4bcc23682ad9207480f086f80fcfd996a'
# T2 is an existing Tequila installation only. Never distribute or replace it.
TEQUILA_T2='a42a94427e419501758dffe84b859256447a56fdb678f315b6e35680c42a21e9'
PREVIOUS_LOADER='23cbd12e9756209c151fb92a7017cfedee696921b66a0f1dbcdb7b775b613107'
INSTALLED_LOADERS=frozenset((LOADER, PREVIOUS_LOADER, TEQUILA_T2))
def checksum(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def sources():
    return Path(__file__).resolve().parent/'support'

def write_ranges(game,changed,base,notify,existing=None):
    jobs=[]
    for key,target in changed.items():
        orig,layout=c.getpage(key)
        assert len(target)==len(orig)
        for j,(off,n,w) in enumerate(layout):
            h=j*65536
            part=target[h:h+w]
            if part!=orig[h:h+w]:
                arc=c.archive(key)
                dest=base/'loose'/NAME/'patch'/arc/(key+'_%03d.bin'%j)
                jobs.append((game/arc,off,n,w,part,dest))
    def one(job):
        file,off,n,w,part,dest=job
        prev=(existing or {}).get((file.name,off))
        if prev and len(prev)==n and c.expand(prev,w)==part:out=prev
        else:out=part if n==w else compression.fits(part,n)
        if out is None:raise ValueError(phrase('压缩空间不足，未安装。无法放入 {0}，请保留原型编号以便排查。', dest.stem))
        assert len(out)==n and c.expand(out,w)==part
        mp.write_patch(file,off,out,dest)
        assert mp.check(file,dest) is None
        return str(dest.relative_to(base).as_posix()),checksum(dest)
    digests={}
    with cf.ThreadPoolExecutor(max_workers=4) as workers:
        queue=[workers.submit(one,job) for job in jobs]
        for future in cf.as_completed(queue):
            try:key,h=future.result()
            except Exception:
                for fut in queue:fut.cancel()
                raise
            digests[key]=h
            notify(phrase('压缩并核对资源块  {0} / {1}', len(digests), len(jobs)))
    return dict(sorted(digests.items()))

def readback(base,files):
    for rel,h in files.items():
        assert checksum(base/rel)==h
    ranges=c.patches(base,len(files))
    check={}
    for key in [*c.SOURCES,*c.KITS]:
        raw,layout=c.getpage(key)
        data=bytearray(raw)
        for j,(off,n,w) in enumerate(layout):
            val=ranges.pop((c.archive(key),off),None)
            if val is None:continue
            assert len(val)==n
            data[j*65536:j*65536+w]=c.expand(val,w)
        if key in c.SOURCES:c.check_chunks(bytes(data))
        check[key]=bytes(data)
    assert not ranges
    return check

def compile_package(game,path,info,profile,summary,notify=print,jason_size=None):
    game=Path(game).resolve()
    base=Path(path)
    if base.exists() and any(base.iterdir()):raise ValueError('请使用新的输出目录。')
    base.mkdir(exist_ok=True,parents=True)
    stock_eyes=summary.get('stock_eyes',False)
    changed=c.assemble(notify,stock_eyes)
    import pair_height as heights
    if jason_size is not None and jason_size!=heights.JASON.default:
        notify('保留当前杰森身高')
        changed=heights.change(heights.read_stock(),changed,jason=jason_size)
    files=write_ranges(game,changed,base,notify)
    notify('从输出目录重新读取，核对套装、模型、身材与妆容')
    got=readback(base,files)
    assert got==changed
    c.validate(got,stock_eyes)
    assert heights.values(got)==(summary['size'], jason_size if jason_size is not None else heights.JASON.default)
    manifest={'schema':1,'product':NAME,'version':'1.0.2.1','variant':info['index'],'source':info['source'],
              'kit':c.fmt(info['kit']),'variation':c.fmt(info['variation']),
              'size':summary['size'],'controls':summary['channels'],'head':summary['head'],'eyes':summary['eyes'],
              'manual_count':summary['manual'],'notes':summary['notes'],'files':files}
    if stock_eyes:
        manifest.update(eye_mode='stock',source_eyes=summary['eyes'],eyes=c.fmt(c.EYES))
    elif summary.get('inherit_eyes'):
        manifest['eye_mode']='inherited'
    (base/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n','utf8')
    return manifest

