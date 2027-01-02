"""Finite jobs only. There is no timer or file watcher while the UI is idle."""
from i18n import LANGUAGES, Message, phrase, preference, remember, resolve, term, translate
import ctypes
import os, time, queue, threading
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog as fd, messagebox as mb
from main import VERSION, current_file, discover, valid_vodka, explain, game_paths
import bridge, deploy, pair_height

NAVY='#152a36'
PAPER='#f1f5f6'
TEXT='#172e3a'
SLATE='#46606d'
GREEN='#006b60'
SEA='#8be2cd'
MUTED='#dae4e6'
WHITE='#ffffff'
RED='#a53630'
FACE='Microsoft YaHei UI'

class Window:
    def __init__(self,win,args):
        self.win=win
        self.language_mode=getattr(args,'language',None) or preference()
        self.language=resolve(self.language_mode)
        self.labels={}
        self.source_hint='尚未选择文件'
        self.busy=False
        self.job=None
        self.choices=[]
        self.buttons=[]
        self.source=None
        self.last_dir=''
        self.dialogs=not args.ui_check
        self.messages=queue.Queue()
        self.scale=min(1.8,max(.85,win.winfo_fpixels('1i')/96))
        self.small=win.winfo_screenheight()/self.scale<790
        if self.small:self.scale=max(.77,min(self.scale,(win.winfo_screenheight()-68)/685))
        px=self.px
        base=px(19)
        normal=self.font(14)
        win.title(self.t('Lucia Native   •   露西亚外观导入'))
        icon=Path(__file__).resolve().parent/'support'/'lucia.ico'
        if icon.is_file():win.iconbitmap(str(icon))
        win.configure(bg=PAPER)
        win.option_add('*Font',normal)
        win.option_add('*TCombobox*Listbox.font',normal)
        win.option_add('*TCombobox*Listbox.background',WHITE)
        win.protocol('WM_DELETE_WINDOW',self.close)
        style=ttk.Style(win)
        style.theme_use('clam')
        style.configure('TCombobox',font=normal,padding=px(4),foreground=TEXT)
        style.map('TCombobox',fieldbackground=[('readonly',WHITE)],foreground=[('readonly',TEXT)])
        style.configure('TRadiobutton',background=WHITE,foreground=TEXT,font=normal,indicatorcolor=WHITE)
        style.map('TRadiobutton',background=[('active',WHITE)],indicatorcolor=[('selected',GREEN)])
        style.configure('TProgressbar',troughcolor=MUTED,background=GREEN,borderwidth=0,
                        lightcolor=GREEN,darkcolor=GREEN,thickness=px(4))
        game,vodka=discover() if not (args.game and args.vodka) else ('','')
        self.game=tk.StringVar(value=str(args.game or game))
        self.vodka=tk.StringVar(value=str(args.vodka or vodka))
        self.mode=tk.StringVar(value='body' if args.body else 'full')
        win.columnconfigure(0,weight=1)
        win.rowconfigure(3,weight=1)
        head=tk.Frame(win,bg=NAVY)
        head.grid(row=0,column=0,sticky='ew')
        self.text(head,'LUCIA',24,True,WHITE).pack(side='left',padx=(base,px(5)),pady=px(12))
        self.text(head,'NATIVE',24,True,SEA).pack(side='left')
        self.text(head,'外观导入工具',15,False,'#d7e6ea').pack(side='left',padx=px(16))
        self.text(head,'v'+VERSION,13,False,SEA).pack(side='right',padx=base)
        self.language_box=ttk.Combobox(head,state='readonly',font=self.font(13),width=13)
        self.language_box.pack(side='right')
        self.language_box.bind('<<ComboboxSelected>>',self.change_language)
        self.language_options()
        self.text(head,'语言 / Language',13,False,WHITE).pack(side='right',padx=px(9))
        setup=self.area(1)
        setup.columnconfigure(1,weight=1)
        for idx,(caption,var) in enumerate([('游戏资源',self.game),('加载器目录',self.vodka)]):
            self.text(setup,caption,14,True).grid(row=idx,column=0,sticky='w',padx=(0,px(18)))
            self.path_field(setup,var).grid(row=idx,column=1,sticky='ew',pady=px(3))
            self.btn(setup,'选择',lambda n=idx:self.browse_path(n)).grid(row=idx,column=2,padx=(px(9),0))
        support=tk.Frame(setup,bg=WHITE)
        support.grid(row=2,column=0,columnspan=3,sticky='ew',pady=(px(3),0))
        self.loader_button=self.btn(support,'更新加载器',self.update_loader)
        self.loader_button.pack(side='right')
        self.text(support,'已装 Beta 2？选择原来的 vodka 目录后点右侧按钮，无需重新导入。',12,False,SLATE).pack(side='left')
        inputs=self.area(2)
        top=tk.Frame(inputs,bg=WHITE)
        top.pack(fill='x')
        self.btn(top,'读取当前 ModMee 角色',self.active,True).pack(side='left',padx=(0,px(8)))
        self.btn(top,'选择文件',self.file).pack(side='left',padx=(0,px(8)))
        self.btn(top,'选择配置目录',self.folder).pack(side='left')
        self.pair=self.btn(top,'双人身高',self.heights,True)
        self.pair.pack(side='right')
        self.source_path=tk.StringVar(value=self.t(self.source_hint))
        self.path_field(inputs,self.source_path).pack(fill='x',pady=px(8))
        modes=tk.Frame(inputs,bg=WHITE)
        modes.pack(fill='x')
        for val,cap in [('full','原型外观与身材'),('body','只更新身材和身高')]:
            radio=ttk.Radiobutton(modes,text=cap,variable=self.mode,value=val,command=self.preview)
            self.localize(radio,cap)
            radio.pack(side='left',padx=(0,px(14)))
            self.buttons.append(radio)
        self.read_again=self.btn(modes,'重新读取',self.preview)
        self.read_again.pack(side='right')
        self.variant=ttk.Combobox(modes,width=19,state='readonly',font=self.font(13))
        self.variant.bind('<<ComboboxSelected>>',self.choose_number)
        self.keep=tk.BooleanVar(value=False)
        self.keep_button=tk.Checkbutton(modes,text='保留露西亚现有身高',variable=self.keep,command=self.select_height,
                                      fg=TEXT,bg=WHITE,activebackground=WHITE,font=self.font(13),selectcolor=WHITE,bd=0)
        self.localize(self.keep_button,'保留露西亚现有身高')
        self.buttons.append(self.keep_button)
        result=self.area(3)
        result.rowconfigure(1,weight=1)
        result.columnconfigure(0,weight=1)
        caption=tk.Frame(result,bg=WHITE)
        caption.grid(row=0,column=0,columnspan=2,sticky='ew',pady=(0,px(7)))
        self.title=self.text(caption,'导入预览',16,True)
        self.title.pack(side='left')
        self.stock_eyes=tk.BooleanVar(value=False)
        self.eye_button=tk.Checkbutton(caption,variable=self.stock_eyes,command=self.select_eyes,
                                      fg=TEXT,bg=WHITE,activebackground=WHITE,font=self.font(13),selectcolor=WHITE,bd=0)
        self.localize(self.eye_button,'使用露西亚原版眼睛')
        self.buttons.append(self.eye_button)
        self.preview_text=tk.Text(result,wrap='word',font=normal,height=6,width=55,padx=px(9),pady=px(7),bg='#f5f8f8',
                           fg=TEXT,state='disabled',bd=0,highlightthickness=0,spacing1=px(2),spacing3=px(1),cursor='arrow')
        self.preview_text.grid(row=1,column=0,sticky='nsew')
        scroll=ttk.Scrollbar(result,command=self.preview_text.yview)
        scroll.grid(row=1,column=1,sticky='ns')
        self.preview_text.configure(yscrollcommand=scroll.set)
        self.show('导入露西亚外观可以选当前配置、F5 保存文件或分享卡。\n'
                  '只调身高请点右上方的“双人身高”，无需 ModMee 文件。\n\n'
                  '预览只读取本地文件。应用后下次启动游戏生效，工具可以关闭。\n'
                  '服装、配件、发型和发色留给游戏。工具不会改动 ModMee 或存档。')
        foot=tk.Frame(win,bg=PAPER)
        foot.grid(row=4,column=0,sticky='ew',padx=base,pady=(px(8),px(14)))
        self.bar=ttk.Progressbar(foot,mode='indeterminate')
        self.bar.pack(fill='x')
        self.status=self.text(foot,'游戏资源 1.0.2.1    ·    露西亚外观导入    /    双人身高调整',13,False,SLATE)
        self.status.configure(wraplength=px(676),justify='left')
        self.status.pack(anchor='w',pady=px(5))
        actions=tk.Frame(foot,bg=PAPER)
        actions.pack(fill='x')
        self.undo=self.btn(actions,'回退上次安装',self.rollback)
        self.undo.pack(side='left')
        self.apply=self.btn(actions,'生成并安装',self.install,True)
        self.apply.pack(side='right')
        self.export=self.btn(actions,'导出到文件夹',self.export_package)
        self.export.pack(side='right',padx=px(8))
        self.card=self.btn(actions,'保存分享卡',self.save_card)
        self.card.pack(side='right')
        self.enabled()
        win.update_idletasks()
        w=min(max(px(812),win.winfo_reqwidth()+px(6)),win.winfo_screenwidth()-12)
        h=min(max(px(716),win.winfo_reqheight()+px(38)),win.winfo_screenheight()-px(78))
        win.minsize(min(w,px(735)),min(h,win.winfo_reqheight()))
        win.geometry(f'{w}x{h}+{(win.winfo_screenwidth()-w)//2}+{max(0,(win.winfo_screenheight()-h-px(46))//2)}')
        if args.initial and not args.ui_check:win.after_idle(lambda:self.choose(args.initial))

    def px(self,n):return int(round(n*self.scale))
    def font(self,size,bold=False):return (FACE,-self.px(size),'bold' if bold else 'normal')
    def t(self,key,*fields):
        return translate(phrase(key,*fields) if fields else key,self.language)
    def localize(self,widget,word):
        # Keep only permanent controls. Modal controls are rebuilt on each open.
        if widget.winfo_toplevel() is self.win:self.labels[widget]=word
        widget.configure(text=self.t(word))
        return widget
    def language_options(self):
        self.language_box.configure(values=[self.t('跟随系统'),'简体中文','English'])
        self.language_box.current(LANGUAGES.index(self.language_mode))
    def change_language(self,event=None):
        index=self.language_box.current()
        if self.busy or index<0:
            self.language_options()
            return
        self.language_mode=LANGUAGES[index]
        self.language=resolve(self.language_mode)
        self.language_options()
        self.win.title(self.t('Lucia Native   •   露西亚外观导入'))
        for widget,word in self.labels.items():
            widget.configure(text=self.t(word))
        if self.source is None:self.source_path.set(self.t(self.source_hint))
        if self.choices and self.variant.current()<0:self.variant.set(self.t('选择原型编号'))
        self.show(self.preview_content)
        if not remember(self.language_mode):
            self.tell('语言已切换，但无法保存偏好。下次启动时将使用原设置。',True)
    def text(self,parent,word,size=14,bold=False,color=TEXT):
        widget=tk.Label(parent,fg=color,bg=parent['bg'],font=self.font(size,bold),anchor='w',padx=0,pady=0)
        return self.localize(widget,word)
    def area(self,n):
        frame=tk.Frame(self.win,bg=WHITE,padx=self.px(15),pady=self.px(10))
        frame.grid(row=n,column=0,sticky='nsew',padx=self.px(19),pady=(self.px(10),0))
        return frame
    def path_field(self,parent,var):
        return tk.Entry(parent,textvariable=var,fg=SLATE,readonlybackground='#f0f4f5',state='readonly',width=35,
                        highlightthickness=self.px(5),highlightbackground='#f0f4f5',highlightcolor=GREEN,
                        relief='flat',font=self.font(13),bd=0)
    def btn(self,parent,text,cmd,primary=False):
        btn=tk.Button(parent,text=text,command=cmd,font=self.font(14,primary),bg=GREEN if primary else '#e1e9eb',
                    fg=WHITE if primary else TEXT,activeforeground=WHITE if primary else TEXT,
                    activebackground='#00574e' if primary else '#d2e1e3',disabledforeground='#91a8ac',
                    padx=self.px(12),pady=self.px(5),bd=0,highlightthickness=0,relief='flat',cursor='hand2')
        self.buttons.append(btn)
        return self.localize(btn,text)
    def show_job(self,job):
        self.show(Message(bridge.describe(job,'zh'),bridge.describe(job,'en')))
    def show(self,txt):
        self.preview_content=txt
        t=self.preview_text
        t.configure(state='normal')
        t.delete('1.0','end')
        t.insert('1.0',self.t(txt))
        t.configure(state='disabled')
    def tell(self,txt,error=False):
        # Keep translations for the current line in case the user switches later.
        def first(language):
            line=translate(txt,language).split('\n',1)[0]
            return line if len(line)<=96 else line[:95]+'…'
        self.localize(self.status,Message(first('zh'),first('en')))
        self.status.configure(fg=RED if error else SLATE)
    def close(self):
        if self.busy:self.tell('正在处理文件，请等本次操作完成再关闭工具。')
        else:self.win.destroy()
    def enabled(self):
        for b in self.buttons:b.configure(state='disabled' if self.busy else 'normal')
        self.variant.configure(state='disabled' if self.busy else 'readonly')
        self.language_box.configure(state='disabled' if self.busy else 'readonly')
        if self.busy:return
        if not self.source:self.read_again.configure(state='disabled')
        if not self.job:
            for b in (self.apply,self.card,self.export):b.configure(state='disabled')
        if not self.vodka.get():
            for b in (self.apply,self.undo,self.loader_button):b.configure(state='disabled')
        if not self.game.get() or not self.vodka.get():self.pair.configure(state='disabled')
    def reset(self):
        self.job=None
        self.choices=[]
        self.variant.pack_forget()
        self.keep_button.pack_forget()
        self.eye_button.pack_forget()
        self.stock_eyes.set(False)
        self.enabled()
    def error(self,exc):
        self.tell(explain(exc),True)
        if self.dialogs:mb.showerror(self.t('未完成操作'),self.t(explain(exc)),parent=self.win)
    def browse_path(self,idx):
        orig=(self.game,self.vodka)[idx].get()
        chosen=fd.askdirectory(title=self.t(('选择游戏资源目录','选择 vodka 目录')[idx]),initialdir=orig or None,mustexist=True)
        if not chosen:return
        target=Path(chosen)
        if idx==0:
            games=game_paths(target)
            if len(games)!=1:
                return self.error(ValueError('请直接选择包含 packs.rpf 和 anim.rpf 的单个游戏目录。'))
            self.game.set(str(games[0]))
            v=games[0].parent/'vodka'
            if valid_vodka(v):self.vodka.set(str(v))
            elif orig!=str(games[0]):self.vodka.set('')
        else:
            if not valid_vodka(target):
                if valid_vodka(target/'vodka'):target=target/'vodka'
                else:return self.error(ValueError('请选择含有 plugins 或 mods 的 vodka 目录。'))
            self.vodka.set(str(target))
            if not self.game.get():
                games=game_paths(target.parent)
                if len(games)==1:self.game.set(str(games[0]))
        self.reset()
        self.tell('目录已选择。')
        if self.source:self.preview()
    def active(self):
        try:src=current_file(self.vodka.get())
        except Exception as exc:
            self.reset()
            self.source=None
            self.source_hint='找不到活动配置'
            self.source_path.set(self.t(self.source_hint))
            self.enabled()
            self.show(explain(exc))
            return self.error(exc)
        self.choose(src)
    def start_dir(self):
        if self.last_dir and Path(self.last_dir).is_dir():return self.last_dir
        plugins=Path(self.vodka.get())/'plugins'
        return str(plugins) if self.vodka.get() and plugins.is_dir() else None
    def file(self):
        f=fd.askopenfilename(title=self.t('选择 ModMee 配置、快照或分享卡'),initialdir=self.start_dir(),
                             filetypes=[(self.t('角色文件'),'*.txt *.json *.zip'),(self.t('所有文件'),'*.*')])
        if f:self.choose(Path(f))
    def folder(self):
        f=fd.askdirectory(title=self.t('选择 ModMee 配置目录'),initialdir=self.start_dir(),mustexist=True)
        if f:self.choose(Path(f))
    def choose(self,path):
        self.source=Path(path).resolve()
        self.last_dir=str(self.source if self.source.is_dir() else self.source.parent)
        self.source_path.set(str(self.source))
        self.preview()
    def choose_number(self,event=None):
        i=self.variant.current()
        if 0<=i<len(self.choices):self.preview(self.choices[i]['index'])
    def preview(self,number=None):
        if self.busy:return
        self.reset()
        if not self.source:return
        game=self.game.get()
        vodka=self.vodka.get() or None
        if not game:
            self.show('请选择游戏资源目录。选择后将自动读取刚才的文件。')
            return self.tell('缺少游戏目录。',True)
        body=self.mode.get()=='body'
        self.localize(self.title,'导入预览')
        self.show('核对资源和角色数据中…')
        self.work('正在读取原始文件',lambda notify:bridge.inspect(game,self.source,number,body,vodka),self.received)
    def received(self,job):
        self.show_job(job)
        if 'choices' in job:
            self.choices=job['choices']
            self.variant.configure(values=[f"#{v['index']}    {v['kit']:08x}" for v in self.choices])
            self.variant.set(self.t('选择原型编号'))
            self.variant.pack(side='right',padx=self.px(8))
            self.tell('请按 ModMee 原编号选择，编号从 0 开始。')
            return
        self.job=job
        if job.get('mode')!='body':
            self.stock_eyes.set(job['summary'].get('stock_eyes',False))
            self.eye_button.pack(side='right')
        if job.get('installed_sizes'):
            self.keep_button.pack(side='left')
            self.keep.set(job['installed_sizes'][1]!=pair_height.JASON.default)
            self.select_height()
        if job.get('mode')=='body':self.mode.set('body')
        label=term('仅更新身材') if job.get('mode')=='body' else phrase('原型 #{0}',job['info']['index'])
        self.localize(self.title,phrase('导入预览     /     {0}     ·     {1} 项身材参数',label,len(job['summary']['channels'])))
        self.tell('预览就绪，请核对转换限制。安装前请确保游戏已关闭。' if self.vodka.get() else '可以导出。选择 vodka 目录后即可安装。')
    def select_eyes(self):
        if self.job and self.job.get('mode')!='body':
            self.job['summary']['stock_eyes']=self.stock_eyes.get()
            self.show_job(self.job)
    def select_height(self):
        if self.job:
            bridge.select_height(self.job,self.keep.get())
            self.show_job(self.job)
    def heights(self):
        game,vodka=self.game.get(),self.vodka.get()
        self.work('正在核对已安装的两名主角身高',lambda cb:pair_height.inspect(game,vodka),self.open_heights)
    def open_heights(self,job):
        self.tell('已读到现有身高。调整仅在应用后写入。')
        return HeightEditor(self,job)
    def work(self,msg,operation,success):
        if self.busy:return
        self.busy=True
        self.start_time=time.monotonic()
        self.enabled()
        self.tell(phrase('{0}…',term(msg)))
        self.bar.start(16)
        def worker():
            try:
                result=operation(lambda text:self.messages.put(('update',text)))
                self.messages.put(('done',result))
            except Exception as exc:
                self.messages.put(('error',exc))
        def drain():
            while True:
                try:kind,value=self.messages.get_nowait()
                except queue.Empty:break
                if kind=='update':
                    self.tell(value)
                    continue
                self.busy=False
                self.bar.stop()
                try:
                    if kind=='error':
                        if not self.job:
                            self.localize(self.title,'请核对导入条件')
                            self.show(explain(value))
                        self.error(value)
                    else:success(value)
                finally:self.enabled()
                return
            self.win.after(65,drain)
        threading.Thread(target=worker,daemon=False).start()
        self.win.after(65,drain)
    def save_card(self):
        if not self.job:return
        name=fd.asksaveasfilename(title=self.t('保存不含游戏资产的分享卡，请使用新文件名'),defaultextension='.json',
                 confirmoverwrite=False,filetypes=[(self.t('分享卡'),'*.json')],initialfile=bridge.label(self.job)+'.lucia.json')
        if name:
            try:bridge.write_card(self.job,name)
            except Exception as exc:return self.error(exc)
            self.tell(phrase('已保存分享卡   {0}',name))
            if self.dialogs:mb.showinfo(self.t('已保存分享卡'),self.t('此文件只包含转换所需的原型标识和参数。\n\n')+name,parent=self.win)
    def export_package(self):
        if not self.job:return
        folder=fd.askdirectory(title=self.t('导出至独立的新目录'),mustexist=True)
        if not folder:return
        job=self.job
        self.work('正在生成独立包',lambda cb:bridge.run_build(job,output=folder,notify=cb),self.complete)
    def install(self):
        if not self.job:return
        path=Path(self.vodka.get())
        job=self.job
        try:deploy.validate_destination(path)
        except Exception as exc:return self.error(exc)
        active=path/'mods'/'loose'/'Lucia919Native'
        dll=path/'mods'/'vicerpf_mods.dll'
        msg=self.t('请确认游戏已关闭。\n\n{0}\n\n目标目录\n{1}',self.title.cget('text'),active)
        msg+=self.t('\n\n露西亚身高  {0:.4f}',job['summary']['size'])
        if job.get('installed_sizes'):msg+=self.t('    杰森保持  {0:.3f}',job['installed_sizes'][1])
        if job['summary'].get('stock_eyes'):msg+='\n'+self.t('使用露西亚原版眼睛')
        msg+=self.t('\n\n配置会应用于这份安装中的所有存档。')
        msg+='\n\n'+self.t('当前版本将保留在回退目录。' if active.exists() else '将新建独立外观包。')
        if not dll.exists():msg+=self.t('\n首次安装还将添加 vicerpf_mods.dll 加载器。')
        msg+=self.t('\n不改动原始 RPF、存档或 ModMee。下次打开游戏时生效。')
        if not mb.askokcancel(self.t('生成并安装'),msg,parent=self.win):return
        self.work('生成并验证资源补丁',lambda cb:bridge.run_build(job,vodka=path,notify=cb),
                  lambda res:self.complete(res,True))
    def update_loader(self):
        path=Path(self.vodka.get())
        try:state=deploy.loader_status(path)
        except Exception as exc:return self.error(exc)
        if state=='tequila_t2':
            return self.tell('已识别 Tequila T2 加载器，将保留现有文件。')
        if state!='previous':
            message=('加载器已支持 Native 和 Legacy，无需更新。' if state=='current' else
                     '尚未安装加载器。首次安装外观或身高时会自动添加。')
            self.tell(message)
            if self.dialogs:mb.showinfo(self.t('更新加载器'),self.t(message),parent=self.win)
            return
        message=self.t('请先关闭游戏。将备份并更新以下文件，供 Native 和 Legacy 共用。\n\n{0}\n\n'
                       '使用此加载器的其他资源模组也会使用新版本。保留现有外观、身高和回退记录。',
                       path/'mods'/'vicerpf_mods.dll')
        if not mb.askokcancel(self.t('更新加载器'),message,parent=self.win):return
        self.work('备份并更新加载器',lambda cb:deploy.upgrade_loader(path),self.loader_updated)
    def loader_updated(self,result):
        self.tell(result)
        if self.dialogs:mb.showinfo(self.t('更新加载器'),self.t(result)+self.t('\n\n下次启动游戏生效。'),parent=self.win)
    def rollback(self):
        path=Path(self.vodka.get())
        if not mb.askokcancel(self.t('回退上次安装'),self.t('请确认游戏已关闭。\n\n恢复上一次安装前的外观。若为首次安装，将撤销新安装的外观包。\n\n')+str(path),
                              parent=self.win):return
        self.work('核对并恢复上一次安装',lambda cb:deploy.rollback(path),lambda res:self.complete(res,True))
    def complete(self,result,changed=False):
        duration=time.monotonic()-self.start_time
        if changed:
            self.reset()
            self.localize(self.title,'操作完成')
            self.show(phrase('{0}\n\n下次启动游戏生效。无需保持此窗口打开。\n如果 ModMee 同时接管人物，游戏内外观仍可能被覆盖。',term(result)))
        self.tell(phrase('已完成    ·    {0:.1f} 秒    ·    {1}',duration,term(result)))
        if self.dialogs:
            tip=self.t('\n\n下次启动游戏生效。' if changed else '\n\n对外分享时只发送 JSON 文件。')
            mb.showinfo(self.t('操作完成'),self.t(result)+tip,parent=self.win)

class HeightEditor:
    """Keep each input independent of the other and of all character presets."""
    def __init__(self,ui,job):
        self.ui,self.job=ui,job
        win=self.win=tk.Toplevel(ui.win)
        win.withdraw()
        win.configure(bg=WHITE)
        win.title(ui.t('双人身高   /   Lucia Native'))
        win.transient(ui.win)
        win.resizable(False,False)
        px=ui.px
        h=tk.Frame(win,bg=NAVY,padx=px(20),pady=px(13))
        h.pack(fill='x')
        ui.text(h,'双人身高',18,True,WHITE).pack(side='left')
        ui.text(h,'仅调整整体比例',13,False,SEA).pack(side='right')
        inner=tk.Frame(win,bg=WHITE,padx=px(20),pady=px(10))
        inner.pack(fill='both')
        self.fields=[]
        self.scales=[]
        self.actors=pair_height.ACTORS
        self.initial=[]
        self.updating=False
        for n,(a,old) in enumerate(zip(self.actors,job['sizes'])):
            caption=tk.Frame(inner,bg=WHITE)
            caption.pack(fill='x',pady=(px(9),px(1)))
            ui.text(caption,a.label,16,True).pack(side='left')
            ui.text(caption,phrase('原版 {0:.3f}     /     当前 {1:.3f}',a.default,old),13,False,SLATE).pack(side='right')
            row=tk.Frame(inner,bg=WHITE)
            row.pack(fill='x')
            value=f"{old:.6f}".rstrip('0')
            value=value if len(value.split('.')[-1])>3 else f"{old:.3f}"
            self.initial.append(value)
            var=tk.StringVar(value=value)
            self.fields.append(var)
            slider=tk.Scale(row,orient='horizontal',showvalue=False,from_=a.default,to=1.250,
                            resolution=.001,length=px(322),width=px(8),sliderlength=px(18),bg=GREEN,bd=0,
                            activebackground='#008a79',troughcolor=MUTED,highlightthickness=0,
                            command=lambda num,k=n:self.move(k,num))
            slider.set(old)
            self.scales.append(slider)
            slider.pack(side='left',pady=px(10),padx=(0,px(13)))
            box=tk.Spinbox(row,from_=a.default,to=1.250,width=9,increment=.001,format='%.3f',
                           font=ui.font(16,True),fg=GREEN,buttonbackground=PAPER,
                           justify='center',textvariable=var,highlightthickness=1,relief='flat',highlightbackground=MUTED)
            box.pack(side='right')
            var.set(value)
            var.trace_add('write',lambda *_:self.refresh())
        self.hint=ui.text(inner,'',14,True,GREEN)
        self.hint.pack(anchor='w',pady=(px(12),px(4)))
        ui.text(inner,'两人使用不同的比例尺。估算不含鞋底、鞋跟、发型与站姿。',13,False,SLATE).pack(anchor='w')
        ui.text(inner,'每格 0.001，约 1.7 至 1.8 毫米。可以直接输入数值。',13,False,SLATE).pack(anchor='w')
        ui.text(inner,'只更新模型和常规套装。身材、脸、妆容及服装保持不变。',13,False,SLATE).pack(anchor='w',pady=(0,px(10)))
        bottom=tk.Frame(win,bg=PAPER,padx=px(18),pady=px(12))
        bottom.pack(fill='x')
        def button(label,execute,side,primary=False):
            b=tk.Button(bottom,text=ui.t(label),command=execute,relief='flat',bd=0,pady=px(6),
                       bg=GREEN if primary else MUTED,fg=WHITE if primary else TEXT,
                       activeforeground=WHITE,activebackground=GREEN,disabledforeground='#96b1b8',
                       font=ui.font(14,primary),padx=px(12),cursor='hand2')
            b.pack(side=side,padx=px(3))
            return b
        button('原版数值',self.vanilla,'left')
        self.save=button('应用身高',self.apply,'right',True)
        button('取消',win.destroy,'right')
        win.bind('<Escape>',lambda event:win.destroy())
        win.update_idletasks()
        width,height=win.winfo_reqwidth(),win.winfo_reqheight()
        left=max(0,ui.win.winfo_rootx()+(ui.win.winfo_width()-width)//2)
        top=max(0,ui.win.winfo_rooty()+(ui.win.winfo_height()-height)//2)
        win.geometry(f'+{left}+{top}')
        self.refresh()
        if ui.dialogs:
            win.deiconify()
            win.grab_set()
    def move(self,n,num):
        if self.updating:return
        try:
            if abs(float(self.fields[n].get())-float(num))<=.00050001:return
        except ValueError:pass
        self.fields[n].set(f'{float(num):.3f}')
    def read(self):
        import re
        result=[]
        for a,x,initial in zip(self.actors,self.fields,self.initial):
            raw=x.get().strip()
            if raw!=initial:
                if not re.fullmatch(r'(?:0|1)?(?:\.[0-9]{1,3})?|1',raw) or not raw or not a.default<=float(raw)<=1.250:
                    raise ValueError(phrase('{0} 请输入 {1:.3f} 至 1.250 之间的数字，最多三位小数。',term(a.label),a.default))
            result.append(float(raw))
        return tuple(result)
    def refresh(self):
        if not hasattr(self,'save'):return
        try:values=self.read()
        except ValueError as exc:
            self.hint.configure(text=self.ui.t(explain(exc)),fg=RED)
            self.save.configure(state='disabled')
            return
        self.updating=True
        try:
            for control,x in zip(self.scales,values):control.set(x)
        finally:self.updating=False
        gap=182*values[1]-172*values[0]
        estimate='两人估计接近等高' if abs(gap)<.05 else phrase('{0}平底时估计高出 {1:.1f} 厘米',term('杰森' if gap>0 else '露西亚'),abs(gap))
        self.hint.configure(text=self.ui.t(estimate),fg=GREEN)
        self.save.configure(state='normal' if values!=tuple(self.job['sizes']) else 'disabled')
    def vanilla(self):
        for var,a in zip(self.fields,self.actors):var.set(f'{a.default:.3f}')
    def apply(self):
        values=self.read()
        if values==tuple(self.job['sizes']):return
        when='\n'.join(f'{self.ui.t(a.label)}    {prev:.3f}  →  {x:.3f}' for a,prev,x in zip(self.actors,self.job['sizes'],values))
        path=self.job['vodka']/'mods'/'loose'/'Lucia919Native'
        message=when+'\n\n'+str(path)+self.ui.t('\n\n当前外观会保留一份回退副本。下次启动游戏生效，影响本安装的所有存档。')
        if not (self.job['vodka']/'mods'/'vicerpf_mods.dll').is_file():
            message+=self.ui.t('\n首次安装会添加随附的 ViceRPF 加载器。')
        if not mb.askokcancel(self.ui.t('确认应用身高'),message,parent=self.win):return
        self.win.destroy()
        self.ui.work('生成身高补丁',lambda cb:pair_height.install(self.job,*values,notify=cb),
                     lambda result:self.ui.complete(result,True))

def launch(args):
    if os.name=='nt':
        try:ctypes.windll.user32.SetProcessDPIAware()
        except OSError:pass
    win=tk.Tk()
    win.withdraw()
    ui=Window(win,args)
    if args.ui_check:
        import zopfli.zlib, exporter
        assert exporter.checksum(exporter.sources()/exporter.DLL)==exporter.LOADER
        assert (str(ui.loader_button.cget('state'))=='normal')==bool(ui.vodka.get())
        assert not ui.job and ui.apply.cget('state')=='disabled'
        if args.profile:
            ui.choose(args.profile)
            def check():
                if ui.busy:
                    win.after(50,check)
                    return
                if ui.choices and args.variant is not None:
                    match=[j for j,v in enumerate(ui.choices) if v['index']==args.variant]
                    if match:
                        ui.variant.current(match[0])
                        ui.choose_number()
                        win.after(50,check)
                        return
                win.quit()
            win.after(50,check)
            win.mainloop()
            if not ui.job: raise ValueError(ui.preview_text.get('1.0','end'))
            assert str(ui.card.cget('state'))=='normal'
            if ui.job.get('mode')!='body':
                assert ui.eye_button.winfo_manager()=='pack'
                if args.stock_eyes and not ui.stock_eyes.get():ui.eye_button.invoke()
                assert ui.stock_eyes.get()==ui.job['summary']['stock_eyes']
            else:
                assert not ui.eye_button.winfo_manager()
        win.update_idletasks()
        report=dict(ok=True,language=ui.language,install_label=ui.apply.cget('text'),
                    stock_eyes=ui.stock_eyes.get(),eye_label=ui.eye_button.cget('text'),
                    loader_label=ui.loader_button.cget('text'),height_label=ui.pair.cget('text'),
                    title=ui.title.cget('text'),form=win.winfo_reqwidth(),height=win.winfo_reqheight(),dpi=ui.scale,
                    preview=ui.preview_text.get('1.0','end'),target=bool(ui.vodka.get()),install=ui.apply.cget('state'))
        if ui.game.get() and ui.vodka.get():
            report['loader_status']=deploy.loader_status(Path(ui.vodka.get()))
            panel=ui.open_heights(pair_height.inspect(ui.game.get(),ui.vodka.get()))
            assert panel.read()==panel.job['sizes'] and panel.save.cget('state')=='disabled'
            report.update(heights=panel.read(),difference=panel.hint.cget('text'))
            panel.fields[0].set('nan')
            assert panel.save.cget('state')=='disabled'
            panel.fields[0].set('1.002')
            assert panel.read()[0]==1.002
            panel.vanilla()
            assert panel.read()==(.942,1.027)
            panel.win.destroy()
        win.destroy()
        return report
    win.deiconify()
    win.mainloop()
    return {'ok':True}
