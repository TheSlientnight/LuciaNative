"""Regression checks for fixed loader on Windows, using self-built test executables only.
Arguments: temporary build root, original game directory, installed Lucia919Native dir,
verified unmodified ViceRPF library, verified fixed ViceRPF library.
The supplied build root must have build/native-probe.exe, build/legacy-probe.exe and
build/larp-image-test.dll compiled from the test sources. Avoid running a game copy.
"""
from pathlib import Path
from collections import Counter
import ctypes, hashlib, json, msvcrt, os, shutil, struct, subprocess, sys

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def sparse_target(path, length):
    with path.open('xb') as f:
        written = ctypes.c_ulong()
        h = ctypes.c_void_p(msvcrt.get_osfhandle(f.fileno()))
        if not ctypes.windll.kernel32.DeviceIoControl(h,0x900C4,None,0,None,0,ctypes.byref(written),None):
            raise OSError('A sparse NTFS test file is required')
        f.truncate(length)

def run(root, game, patchdir, stock, fixed):
    build = root/'build'
    work = root/'probe'
    cwd = work/'offline'
    native = work/'TestCache/native/0000-test/larp.exe'
    legacy = work/'legacy-probe.exe'
    fake = cwd/'fixture 游戏 1.0'
    original = fake/'fixture.exe'
    mods = cwd/'mods'
    installed = mods/'vicerpf_mods.dll'
    if digest(stock) != '23cbd12e9756209c151fb92a7017cfedee696921b66a0f1dbcdb7b775b613107':
        raise ValueError('Wrong reference library')
    if digest(fixed) != '648f3f5ffa1f3d03bf9da1648b0c91e4bcc23682ad9207480f086f80fcfd996a':
        raise ValueError('Wrong N1 library')
    if os.path.lexists(work) or os.path.lexists(root/'readback.json'):
        raise FileExistsError('Use a clean temporary probe directory for each run')
    if patchdir.name!='Lucia919Native' or {p.name for p in patchdir.iterdir()}!={'patch'}:
        raise ValueError('Select the Lucia919Native folder, not the entire mods or loose directory')
    if not (game/'anim.rpf').is_file() or not (game/'packs.rpf').is_file():
        raise FileNotFoundError('The original anim.rpf and packs.rpf are required')
    if not work.is_dir():
        work.mkdir()
        native.parent.mkdir(parents=True)
        fake.mkdir(parents=True)
        mods.mkdir()
        (cwd/'offline-only.marker').touch()
        shutil.copyfile(build/'larp-image-test.dll',original)
        shutil.copyfile(build/'larp-image-test.dll',cwd/'larp-image-test.dll')
        shutil.copytree(patchdir,mods/'loose/Lucia919Native')
        for archive in ('anim.rpf','packs.rpf'):
            src, dst = game/archive, fake/archive
            sparse_target(dst,src.stat().st_size)
            with dst.open('r+b') as out,src.open('rb') as inp:
                for patch in (patchdir/'patch'/archive).glob('*.bin'):
                    magic,off,total,length,zero,fnv=struct.unpack('<8sQQIIQ',patch.read_bytes()[:40])
                    if magic != b'VPATCH01' or length>1048576 or total != src.stat().st_size:
                        raise ValueError('unexpected archive header')
                    out.seek(off-8);inp.seek(off-8)
                    out.write(inp.read(length+16))
    assert (cwd/'offline-only.marker').exists() and cwd.resolve().is_relative_to(root.resolve())
    for source,dest in [(build/'native-probe.exe',native),(build/'legacy-probe.exe',legacy)]:
        assert dest.resolve().is_relative_to(root.resolve()) and source.stat().st_size<4*1024*1024
        shutil.copyfile(source,dest)
        assert digest(dest)==digest(source)
    empty=cwd/'empty'
    empty.mkdir(exist_ok=True)
    tally=Counter(p.parent.name for p in (patchdir/'patch').glob('*/*.bin'))
    summary=[]
    def check(label,lib,exe,envpath,expected,assets,extra=None):
        if not (cwd/'offline-only.marker').is_file():
            raise RuntimeError('not the temporary offline fixture')
        shutil.copyfile(lib,installed)
        assert digest(installed)==digest(lib)
        env={k:v for k,v in os.environ.items() if not k.upper().startswith(('VICERPF_','LARP_','VODKA_','TEST_'))}
        env['TEST_RPF_ORIGINALS']=str(assets)
        if envpath is not None:
            env['LARP_GAME_DIR']=str(envpath)
        if expected:
            env['TEST_WANT_PATCHED']='yes'
        cmd=[str(exe)]
        if extra:
            cmd.append(str(extra))
        elif exe==native:
            cmd.append('-skipToIIS')
        log=mods/'vicerpf_mods.log'
        if log.exists():
            log.unlink()
        proc=subprocess.run(cmd,cwd=cwd,env=env,capture_output=True,timeout=45)
        lines=log.read_text('utf-8-sig',errors='replace').splitlines() if log.exists() else []
        (work/(label+'.log')).write_text('\n'.join(lines),encoding='utf8')
        print(label,'return',proc.returncode,proc.stdout.decode(errors='replace').strip(),proc.stderr.decode(errors='replace').strip(),flush=True)
        ready=sum(': ready,' in l for l in lines)
        used=len({l.split(': used,')[0] for l in lines if l.startswith('patch ') and ': used,' in l})
        missed=sum(': not used:' in l for l in lines)
        rows=sum(tally.values())
        assert proc.returncode==0, (label,lines[:8],lines[-4:])
        assert (ready,used,missed)==((rows,rows,0) if expected else (0,0,rows)),(label,ready,used,missed)
        if exe==native:
            assert any('own executable' in s for s in lines)
            if expected:
                assert any('game folder from LARP_GAME_DIR:' in s for s in lines)
        else:
            assert not any('Vodka Native:' in s for s in lines)
            assert any('game folder key:' in s for s in lines)
        summary.append(dict(case=label,ready=ready,distinct_used=used,skipped=missed,bytes=proc.stdout.decode().strip()))
    check('native-before',stock,native,game,False,game)
    check('native-fixed',fixed,native,game,True,game)
    check('native-unicode',fixed,native,str(fake).replace('\\','/')+'/',True,fake)
    check('native-extended',fixed,native,'\\\\?\\'+str(game),True,game)
    check('native-extra-arg',fixed,native,game,True,game,original)
    check('native-invalid',fixed,native,empty,False,game)
    check('native-relative',fixed,native,'fixture 游戏 1.0',False,game)
    check('native-no-env',fixed,native,None,False,game)
    check('legacy-before',stock,legacy,None,True,fake,original)
    check('legacy-fixed',fixed,legacy,None,True,fake,original)
    check('legacy-ignores-unrelated-env',fixed,legacy,empty,True,fake,original)
    result=dict(stock=digest(stock),fixed=digest(fixed),input=dict(tally),tests=summary)
    (root/'readback.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(len(summary),'cases passed')

if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    run(*(Path(s).resolve() for s in sys.argv[1:]))
