[简体中文](README.md) · [English](README.en.md) · [Releases](https://github.com/TheSlientnight/LuciaNative/releases)

# 版本记录 / Changelog

## [v0.1.1](https://github.com/TheSlientnight/LuciaNative/releases/tag/v0.1.1) · English / 简体中文

- 根据 [#1](https://github.com/TheSlientnight/LuciaNative/issues/1) 的建议新增英文界面。右上角可随时切换语言，保留当前角色预览、原型编号和身高选项。
- 首次按 Windows 显示语言选择中文或英文。手动选择会保存在当前 Windows 账号下。
- 导入限制、双人身高、安装确认、加载器更新、回退和命令行报告均支持英文。同步更新两种语言的图文教程与离线 PDF。
- 从 v0.1.0 升级只需打开新版编辑器。加载器和分享卡格式沿用上一版。

### English

- Added an English interface in response to [#1](https://github.com/TheSlientnight/LuciaNative/issues/1). Switch languages in the upper right without losing your preview, variant or height selection.
- The app follows the Windows display language on first launch. A manual choice is saved for your Windows account.
- English covers import limitations, height controls, installation, loader updates, rollback and command-line reports. Both guides and the offline PDF use the current labels.
- Upgrading from v0.1.0 only requires the new editor. The loader and share card formats are unchanged.

## [v0.1.0](https://github.com/TheSlientnight/LuciaNative/releases/tag/v0.1.0) · Native + Legacy

**升级提示**　已使用 Beta 2 的玩家请在游戏关闭时运行新工具，选择原来的 `vodka` 根目录，点击 **更新加载器**。无需重新导入外观。首次安装会自动添加新版。

- 修复 Vodka Continued 的 Native 启动方式下，缓存目录导致露西亚外观和双人身高补丁被跳过的问题。Legacy 继续沿用原先的加载流程。
- 新增独立的加载器升级入口，校验并备份识别出的旧版 DLL。保留已安装的外观、身高和回退记录，拒绝覆盖未知 DLL。
- 更新中英文使用指南、界面示例和日志排查步骤。适用 Windows x64、游戏资源 `1.0.2.1` 和单人故事模式。已在 Vodka Continued 1.1.4 上核对 Native 加载。

**Upgrading from Beta 2**　Close the game, open the new app, select the same `vodka` root and click **更新加载器** (Update loader). No re-import is required. First installs include the new loader.

- Fixed an issue where Native mode could look in the launch cache and skip appearance and height patches. The Legacy path is unchanged.
- Added a verified loader upgrade with a backup. It preserves the installed look, both heights and rollback history. Unknown DLLs are left alone.
- Updated both guides with screenshots, upgrade steps and a log reference. For Windows x64, matching `1.0.2.1` game data and single-player story mode. Native loading was checked on Vodka Continued 1.1.4.

## [v0.1.0-beta.2](https://github.com/TheSlientnight/LuciaNative/releases/tag/v0.1.0-beta.2)

**双人身高**　选择游戏资源和 vodka 目录后就能调整两位主角。单独改身高时沿用当前外观，窗口显示按平底鞋估算的身高差。应用前会显示两人的前后数值。

**角色导入**　导入新的露西亚时保留杰森的独立身高。已有独立外观时，可以保留当前露西亚身高或采用新文件中的数值。分享卡仍只包含露西亚的可转换数据。

**版本兼容**　可以读取受支持的早期外观包。启用双人身高后，请用 Beta 2 或兼容的后续版本回退，Beta 1 无法识别杰森新增的资源块。

### English

- Adjust Lucia and Jason independently. The dialog shows an estimated height gap in flat shoes and both values before confirmation.
- Retain Jason's height when importing Lucia. Choose whether to keep Lucia's existing height or use the value from the incoming profile. Cards still contain Lucia data only.
- Use Beta 2 or a compatible later version for rollback after enabling both heights. Beta 1 cannot read the extra Jason blocks.

## 0.1.0-beta.1

早期测试版本支持导入兼容的 ModMee 角色、仅更新身材、保存 JSON 分享卡、在本地生成补丁和回退。此处只记录历史功能。

The earlier test build introduced compatible ModMee imports, body-only updates, JSON cards, local patch generation and rollback.
