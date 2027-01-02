<p align="center">
  <img src="docs/images/hero.png" alt="Lucia Native · ModMee 角色外观导入工具" width="100%">
</p>

<p align="center">
  <b>简体中文</b>　·　<a href="README.en.md">English</a>　·　<a href="docs/guide.zh-CN.md">图文教程</a>　·　<a href="CHANGELOG.md">版本记录</a>　·　<a href="https://github.com/TheSlientnight/LuciaNative/issues/new/choose">反馈问题</a>
</p>

# Lucia Native

**在 ModMee 里捏好露西亚，导入一次，下次进故事模式就能用。**

Lucia Native 把保存的角色原型和身材参数转换成本机的外观补丁。安装完成后就可以关掉转换工具，去衣柜搭衣服、去理发店染发，继续用游戏轮盘换配件。想试另一套外观，重新导入或回退一次就行。

**[下载 Windows x64 · v0.1.1](https://github.com/TheSlientnight/LuciaNative/releases/download/v0.1.1/LuciaNative-v0.1.1-win-x64.zip)**　·　[版本页与校验值](https://github.com/TheSlientnight/LuciaNative/releases/tag/v0.1.1)　·　[获取 ModMee](https://github.com/Modmee/modmee-character-editor/releases)

| 运行环境 | 捏人前置 | 工具界面 | 当前版本 |
| --- | --- | --- | --- |
| Windows x64 · Vodka Continued (Native / Legacy) · 游戏资源 `1.0.2.1` | [ModMee Character Editor](https://github.com/Modmee/modmee-character-editor) | 简体中文 / English | `v0.1.1` |

> [!IMPORTANT]
> **自己捏人需要 ModMee。** 先用 F5 编辑并保存，Lucia Native 负责后续转换。收到朋友的 `.lucia.json` 或只想调双人身高，可以直接打开本工具。安装包不含 ModMee、游戏或启动器。

> **F5 文件读不进，或导入后眼睛消失？** [v0.1.2 测试包](https://github.com/TheSlientnight/LuciaNative/releases/tag/v0.1.2) 支持带名称的保存槽，并调整了眼睛资源继承。用完整外观重新生成后才会生效。实机反馈请发到 [#3](https://github.com/TheSlientnight/LuciaNative/issues/3)。

## 切换界面语言

在右上角 **语言 / Language** 选择 **简体中文**、**English** 或 **跟随系统**。首次打开时，中文 Windows 显示简体中文，其他语言显示英文。切换时会保留当前文件、原型编号、身高选项和预览。

**已经使用 v0.1.0？** 把新版 ZIP 解压到单独的文件夹，打开 `LuciaNative.exe` 即可。原有外观、身高、分享卡和回退记录继续可用，无需更新加载器或重新导入角色。

## 从 Beta 2 升级

**换到 Native 后露西亚又变回原版？** 旧加载器可能把启动缓存当成游戏目录，跳过原本有效的外观和身高补丁。从 v0.1.0 起，加载器会读取 Vodka Continued 本次启动所选的游戏目录。Native 和 Legacy 共用同一套补丁。

1. 关闭游戏，完整解压新版 Windows ZIP，打开 `LuciaNative.exe`。
2. 在 **加载器目录** 选择原来的 `vodka` 文件夹，点击 **更新加载器** 并核对路径。
3. 确认后正常启动。已有外观、双人身高和回退记录均保留，无需重新导入角色。

仅解压新版不会替换已安装的 DLL。首次安装会自动添加新版。如果工具提示已支持两种模式，可直接使用。

## 先选对角色

| 你想用的外观 | 在 Lucia Native 里点 | 选择什么 |
| --- | --- | --- |
| 刚在 F5 里保存的当前角色 | **读取当前 ModMee 角色** | 工具读取当前配置，保留同目录的配套文件 |
| 某个指定的 F5 保存槽 | **选择文件** | `vodka\plugins\modmee_saved\character_d058819f_数字.txt` |
| 朋友发来的角色卡 | **选择文件** | `*.lucia.json` |
| 只想调杰森和露西亚的身高 | **双人身高** | 无需角色文件 |

**保存槽号和原型编号是两个数字。** 下图选中 `character_d058819f_3.txt`，表示第 3 个保存槽。预览中显示的 `#10` 才是该角色使用的原型变体。要读指定保存槽，请直接选那一份 TXT。选择整个配置目录时，工具会优先读取当前角色。

![v0.1.1 导入预览。示例文件位于保存槽 3，选用原型变体 10。](docs/images/preview.png)

## 第一次使用

1. **保存角色。** 用露西亚进入故事模式，在 ModMee 的 **F5 → Saved characters → Save current character** 保存。记下使用的原型变体编号，之后正常退出游戏。
2. **打开工具。** 从上方下载 Windows ZIP，完整解压至独立文件夹，运行 `LuciaNative.exe`。游戏资源目录里应该直接看见 `packs.rpf` 和 `anim.rpf`，加载器目录选 `vodka` 本身。
3. **读取预览。** 按上表选来源。想换脸和身材就用 **原型外观与身材**。只想换身材就选 **只更新身材和身高**，保留当前独立包的脸，首次使用会保留原版脸。
4. **生成并安装。** 核对原型、身高、参数数量和转换限制，确认游戏已关闭，再点 **生成并安装**。完成后关闭工具，正常启动游戏。
5. **检查效果。** 看看露西亚本人、杰森视角下的露西亚，再试换装和读档。如果 ModMee 仍在自动应用另一套外观，先检查两边是否同时管理同一角色。

[看完整教程，包括原型缺失、预览不对和如何回退 →](docs/guide.zh-CN.md)

## 能带进游戏的内容

| 功能 | v0.1.1 的范围 |
| --- | --- |
| 露西亚外观 | 结构兼容的女性原型头部、眼睛、眉睫、躯干与可匹配的原型妆容 |
| 身材 | 合并原型预设和可识别的身体参数。当前配置与状态快照匹配时，可补充更多参数 |
| 双人身高 | 分别调整露西亚和杰森的整体比例。鞋跟和站姿会影响实际观感 |
| 分享 | 点击 **保存分享卡**，只发送 JSON。朋友在自己的电脑上生成补丁 |
| 还原 | 在同一个 vodka 目录点 **回退上次安装**。连续回退可逐次恢复历史版本 |

独立脸部滑块、自定义染发、肤色暖度、额外妆容、肌肉材质和部分动态效果无法保证还原。服装、纹身、发型和轮盘配件由游戏管理。特殊剧情替身及所有过场尚未逐一验证。

## 为什么只需要导入一次

工具在游戏外读取本机资源，核对原型、合并参数、生成并回读分段补丁。游戏下次读取相关资源时，由 [ViceRPF Modloader](https://github.com/0x000NULL/vicerpf-modloader) 应用这些数据。Lucia Native 不需要每帧检查人物、反复请求换装或接管衣柜。重新在 F5 捏人后，需要再次导入才会更新。

> [!NOTE]
> 补丁对同一安装目录下的**所有存档**生效。它不改写游戏原始 RPF、个人存档或 ModMee 配置。无法识别原型、资源版本不符、压缩空间不足或检测到冲突时，请保留错误信息，不要手工拼接 `.bin` 文件。

## 下载与反馈

- 请下载 Releases 的 `LuciaNative-v0.1.1-win-x64.zip`。GitHub 自动生成的 **Source code** 压缩包不含可直接运行的 EXE。
- [核对 SHA-256](docs/LuciaNative-v0.1.1-win-x64.sha256)　·　[离线图文指南 PDF](https://github.com/TheSlientnight/LuciaNative/releases/download/v0.1.1/LuciaNative-v0.1.1-guide.pdf) · [构建说明](src/BUILD.md) · [加载器构建](loader/README.md)　·　[第三方组件与许可](NOTICE.md)
- [反馈问题](https://github.com/TheSlientnight/LuciaNative/issues/new/choose) 时请提供工具版本、游戏资源版本、ModMee 版本、导入方式、原型变体号和完整报错。请遮住私人路径，不要上传存档、整个 plugins 目录或游戏资源。

感谢 [ModMee](https://github.com/Modmee/modmee-character-editor) 提供角色编辑工作流，感谢 [ViceRPF Modloader](https://github.com/0x000NULL/vicerpf-modloader) 提供资源加载支持。Lucia Native 是独立社区工具，与上述项目及 Rockstar Games、Take-Two 没有隶属关系。仅面向单人故事模式。
