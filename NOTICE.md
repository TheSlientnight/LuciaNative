[简体中文](README.md) · [English](README.en.md)

# 署名与许可 / Credits and notices

Lucia Native 是独立的单人故事模式工具。ModMee、游戏、启动环境、个人预设、存档和本机生成的游戏资源块均不随下载包分发。使用游戏和外部工具时请遵守各自适用的条款。

**项目许可**　当前版本尚未为 Lucia Native 自有代码及美术素材指定开源许可证。下列许可证只适用于各自组件。请勿把 `src/support/LICENSE` 当作整个项目的许可证。

Lucia Native is an independent single-player tool. The release excludes ModMee, the game, the launcher, personal profiles, saves and locally generated game data. The project's original code and artwork have no project-wide open-source license at this time. The licenses below apply to their respective components.

## 上游项目 / Upstream work

| Project | Role | License or reference |
| --- | --- | --- |
| [ModMee Character Editor](https://github.com/Modmee/modmee-character-editor) | Character authoring and compatible input formats. Separate download. | [Character sharing](https://github.com/Modmee/modmee-character-editor/blob/main/CHARACTER-SHARING.md) |
| [ViceRPF Modloader](https://github.com/0x000NULL/vicerpf-modloader/tree/ecbdffa56110424330567a96c75d49c1ed5788db) | Windows x64 loader and `makepatch.py` by Ethan Aldrich | [MIT](src/support/LICENSE) · [MinHook, HDE and VicePeds notices](src/support/THIRD_PARTY_NOTICES.md) |
| [Kerosene body shape research](https://kerosene.gg/research/peds/body-shape/) | Reference for body controls in `creator_preset.py` | Public technical reference |
| [CPython](https://www.python.org/) | Windows runtime | [Python license](src/support/PYTHON-LICENSE.txt) |
| [Tcl/Tk](https://www.tcl.tk/) | Desktop user interface | [Tcl/Tk terms](src/support/TCL-TK-LICENSE.txt) |
| [Zopfli / py-zopfli](https://github.com/fonttools/py-zopfli) | Compression | [Zopfli license](src/support/ZOPFLI-LICENSE.txt) |
| [PyInstaller](https://pyinstaller.org/) | Windows packaging and bootloader | [License and exception](src/support/PYINSTALLER-LICENSE.txt) |

[组件版本与加载器校验值 / Component versions and loader checksum](docs/COMPONENTS.txt)

下载包的 `LuciaNative/Licenses` 文件夹内附各组件的许可文本。组件清单中的 `Vicerpf-LICENSE.txt` 对应仓库中的 [src/support/LICENSE](src/support/LICENSE)。

The release includes notices under `LuciaNative/Licenses`. The file named `Vicerpf-LICENSE.txt` in the distribution corresponds to [src/support/LICENSE](src/support/LICENSE) here.

Lucia Native is unaffiliated with ModMee, ViceRPF, Rockstar Games and Take-Two. Names and trademarks belong to their respective owners.


## ViceRPF · Native / Legacy

Lucia Native v0.1.0 与 v0.1.1 随附的 ViceRPF 包含本项目的游戏目录识别修订。原作者和第三方组件的许可随 Windows ZIP 提供。

The bundled ViceRPF build includes our game-directory fix for Vodka Native. See the [source changes and build instructions](https://github.com/TheSlientnight/LuciaNative/tree/v0.1.0/loader). All bundled component notices remain in the Windows ZIP.
