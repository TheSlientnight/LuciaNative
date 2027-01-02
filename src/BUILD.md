# Lucia Native 0.1.1

这是独立的 Windows GUI 项目。运行期间不引用旧版 R3 的 Python 脚本、维护清单或本机配置。生成的文件夹沿用 Lucia919Native 这个旧名，方便校验和回退旧包。

## 在 Windows x64 构建

使用带有 Tcl/Tk 的标准 CPython 3.12。下面从这个目录执行，输出目录应为新的空文件夹。不要使用 Python 优化选项，构建需要保留断言。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install PyInstaller==6.22.3 zopfli==0.4.3
.\.venv\Scripts\python.exe -B -m unittest discover -v
$src = (Get-Location).Path
.\.venv\Scripts\python.exe -B -m PyInstaller --onefile --windowed --noupx --name LuciaNative --version-file "$src\version_info.txt" --icon "$src\support\lucia.ico" --add-data "$src\support;support" --collect-all zopfli "$src\main.py"
```

构建日志中如果出现 `tkinter installation is broken`，请停止发布。即使生成了 EXE 也要检查 Tcl/Tk。使用可用的 Python 环境，在同一进程中先加载 `PyInstaller.utils.hooks.tcl_tk.tcltk_info` 并确认 `available` 和 `tkinter_fully_usable` 为真，再调用 `PyInstaller.__main__.run()`。对最终 EXE 分别执行 `--ui-check --language en --report en.json` 和 `--ui-check --language zh --report zh.json`，使用新报告名并确认 `ok` 为真。

发布时仅随 EXE 附上使用说明和第三方许可证。不要包含导入样本、工具生成的游戏资源块、回退目录、签名凭据或测试报告。使用本地合规获得的游戏资源做回归测试。工具内的加载器校验值针对 support 下的既有二进制，更新时须同时核验格式及兼容性。

## 工作流程

- i18n.py 根据 Windows 显示语言或手动选择确定界面语言。translations.py 保存英文文案。格式化参数中的路径、标识和用户文本保持原样。GUI 只在手动切换时写入 `%LOCALAPPDATA%\LuciaNative\language.txt`。命令行 `--language auto|zh|en` 只影响本次运行。
- main.py 与 desktop.py 负责目录定位和界面。耗时任务使用单个前台作业队列，压缩最多使用四个工作线程。空闲时不启动文件监视或定时扫描。
- creator_profile.py 读取原始文本和小型 ZIP。creator_index.py 及 world_source.py 分别处理显式标识与部件反查。creator_preset.py 只合并已知身体控制项。
- bridge.py 管理预览、分享卡和临时生成目录。compiler.py 和 build_offline.py 读取普通资源表，生成兼容的原生记录。shapes.py 用于单独更新身材。
- exporter.py 负责导出和回读，compression.py 负责长度适配。deploy.py 校验目标与补丁后执行部署或回退，历史目录位于 mods 之外。
- pair_height.py 按角色标识定位身高记录。露西亚常规套装 259 条，杰森 228 条。另核对两份独立部件表、常驻表和两个模型的身高。回读比较只放行指定字段与必要的资源校验值。界面平底身高差估算以活动表的男女同档记录为依据，采用每单位约 172 与 182 厘米，鞋子增高量不参与换算。
- v0.1.0 能识别旧外观和 Beta 2 的双人身高记录。更新加载器后请用 v0.1.0 或兼容的新版本回退。
- 整份游戏文件仅以只读方式使用。不会修改游戏设置、存档及 ModMee 配置。请勿将同时转换多个角色的请求送入同一 Python 解释器，编译器在一次任务内维护当前角色的状态。

## 开发检查

在 src 目录运行 `python -B -m unittest discover -v`。如需连同本地资源测试，在当前 PowerShell 会话中先设置 `$env:LUCIA_TEST_GAME = 'D:\Game'`。测试会生成临时 F5 样本，分别导出 919 的 0 号原型和保留原版眼睛的版本，回读压缩块，并对比杰森的全部套装。游戏资源只读，测试目录自动清理。

完整外观可加 `--stock-eyes` 保留露西亚原版眼睛。该开关与 `--body` 互斥。启用时分享卡会保存可选的布尔字段 `stock_eyes`，旧卡保持原格式。

```powershell
python -B main.py --ui-check --language en
python -B main.py --ui-check --language zh
python -B main.py --game "D:\Game" --profile "D:\Profiles\modmee_character.txt" --report ".\preview.json"
python -B main.py --game "D:\Game" --profile "D:\Profiles\character_d058819f_1.txt" --variant 10 --export "D:\Output"
python -B main.py --game "D:\Game" --profile "D:\Profiles\modmee_world_d058819f.txt" --body --vodka "D:\vodka" --export "D:\Output"
```

命令行不提供静默安装。目标目录必须已存在，报告与卡片使用新文件名。默认 GUI 或拖放单个文件到 EXE 图标时，只有明确点击安装或回退才写入加载器目录。


## 加载器维护

[加载器构建与验证](../loader/README.md) 说明如何从固定版本构建 DLL。更新时一并核对 exporter.py 的 LOADER 和 PREVIOUS_LOADER。已有 DLL 必须由用户点击“更新加载器”并确认才会升级。首次安装自动添加缺少的加载器。回退外观不会自动降低共享 DLL 的版本。
