"""Lucia Native portable front end. No game/process access or background watcher."""
from i18n import Message, phrase, preference, resolve, translate
from pathlib import Path
import argparse, json, os, sys
import bridge

VERSION = '0.1.2'
WORLD = 'modmee_world_d058819f.txt'
APP = Path(sys.executable if getattr(sys,'frozen',False) else __file__).resolve().parent

def valid_vodka(path):
    return path.name.lower() not in ('plugins','mods','loose') and any(
        (path/k).is_dir() for k in ('plugins','mods')) and path != path.parent

def game_paths(folder):
    """Only the selected directory and its immediate children. Never search recursively."""
    folder=Path(folder)
    def is_game(d):
        return (d/'packs.rpf').is_file() and (d/'anim.rpf').is_file()
    if is_game(folder): return [folder]
    if folder.parent==folder:return []
    try:
        return [q for q in folder.iterdir() if q.is_dir() and is_game(q)]
    except OSError:
        return []

def current_file(vodka):
    if not vodka:raise ValueError('请先选择 vodka 所在的目录。')
    plugins=Path(vodka)/'plugins'
    for name in ('modmee_character.txt',WORLD):
        if (plugins/name).is_file():return plugins/name
    raise ValueError('在 plugins 内没有找到 ModMee 的当前角色。可以选择单独的角色文件或目录。')

def discover():
    # Common fixed-drive roots and folders adjacent to this executable. No drive crawl.
    bases=[APP,APP.parent]
    if os.name=='nt':
        import ctypes
        loc=ctypes.windll.kernel32.GetDriveTypeW
        loc.argtypes=[ctypes.c_wchar_p]
        bases.extend(Path(x)/'GTA6' for x in (chr(i)+':\\' for i in range(67,91)) if loc(x)==3)
    pairs=set()
    for base in dict.fromkeys(bases):
        try:
            v=base/'vodka'
            if not v.is_dir() or not valid_vodka(v): continue
            for g in game_paths(base):
                pairs.add((str(g),str(v)))
        except OSError:
            continue
    return pairs.pop() if len(pairs)==1 else ('','')

def explain(exc):
    if isinstance(exc,AssertionError):
        return '数据校验失败，无法验证这个原型或游戏版本。请核对原始资源和角色编号。'
    if isinstance(exc,PermissionError):
        return phrase('文件不可访问，请检查目录权限或正在占用文件的程序。\n{0}', str(exc))
    if isinstance(exc,FileExistsError):
        return '目标已存在，为保留原文件，请换个名称。'
    if isinstance(exc,UnicodeError):
        return '请使用完整的 UTF-8 格式原始文件。'
    if len(exc.args)==1 and isinstance(exc.args[0],Message):return exc.args[0]
    return str(exc) or exc.__class__.__name__

def run_cli(args):
    language=resolve(getattr(args,'language',None) or preference())
    if not args.game or not args.profile:
        raise ValueError('批量检查需指定 --game 和 --profile。')
    job=bridge.inspect(args.game,args.profile,args.variant,args.body,args.vodka)
    if getattr(args,'stock_eyes',False) and 'choices' not in job:
        if job.get('mode')=='body':
            raise ValueError('原版眼睛选项仅适用于原型外观与身材模式。')
        job['summary']['stock_eyes']=True
    out={'ok':True,'preview':bridge.describe(job,language),'ready':'choices' not in job}
    if 'choices' in job:
        out['variants']=[q['index'] for q in job['choices']]
        if args.export or args.card:
            raise ValueError(phrase('需要 --variant 选定原型。候选编号 {0}', out['variants']))
    else:
        out['name']=bridge.label(job)
        out['controls']=len(job['summary']['channels'])
        out['size']=job['summary']['size']
        if args.export:out['export']=translate(bridge.run_build(job,output=args.export,notify=lambda msg:None),language)
        if args.card:out['card']=str(bridge.write_card(job,args.card))
    return out

def start():
    parser=argparse.ArgumentParser(description='Lucia Native '+VERSION)
    parser.add_argument('initial',nargs='?',type=Path)
    for name in ('game','vodka','profile','export','report','card'):
        parser.add_argument('--'+name,type=Path)
    parser.add_argument('--variant',type=int)
    parser.add_argument('--body',action='store_true')
    parser.add_argument('--stock-eyes',action='store_true',help="Keep Lucia's original eyes in a full appearance import.")
    parser.add_argument('--ui-check',action='store_true',help=argparse.SUPPRESS)
    parser.add_argument('--language',choices=('auto','zh','en'),
                        help='Use the system UI language, Simplified Chinese or English for this run.')
    args=parser.parse_args()
    if args.language is None:args.language=preference()
    cli=any((args.profile,args.export,args.card,args.report,args.ui_check))
    data={}
    try:
        if not __debug__:raise RuntimeError('此工具需要启用校验，请勿在 -O 模式运行。')
        if cli and not args.ui_check:
            data=run_cli(args)
        else:
            from desktop import launch
            data=launch(args)
    except Exception as exc:
        data={'ok':False,'error':translate(explain(exc),resolve(args.language))}
        if not cli:
            import tkinter.messagebox as mb
            mb.showerror('Lucia Native',data['error'])
    if cli:
        payload=json.dumps(data,ensure_ascii=False,indent=2)
        if args.report:
            if args.report.suffix.lower()!='.json':return 2
            with args.report.open('x',encoding='utf-8') as f:f.write(payload+'\n')
        if sys.stdout:print(payload)
    return 0 if data.get('ok') else 1

if __name__=='__main__':
    sys.modules['main']=sys.modules[__name__]
    raise SystemExit(start())
