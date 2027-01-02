[简体中文](README.md) · [English](README.en.md) · [Releases](https://github.com/TheSlientnight/LuciaNative/releases)

# 版本记录 / Changelog

## [v0.1.2](https://github.com/TheSlientnight/LuciaNative/releases/tag/v0.1.2) · Eye and F5 testing / 眼睛与保存槽测试

### Test the eye fix with your existing save

- [#2](https://github.com/TheSlientnight/LuciaNative/issues/2) · Named ModMee F5 slots now open with the leading `# name` line intact. The slot label has no effect on the selected variant.
- [#3](https://github.com/TheSlientnight/LuciaNative/issues/3) · Some eye items have an empty base override. The importer now lets the matching parent supply the eye asset in both appearance tables. The 919 variants matching this pattern were **0, 4, 5, 9 and 18**. Variant 10 produced identical patch files to v0.1.1 in the comparison.
- **Use Lucia’s original eyes** keeps the selected head, brows, lashes and body. This option starts off for new imports. Full share cards only store the extra field when enabled and then require v0.1.2 or newer.
- The editor preserves an existing, recognized Tequila T2 loader. The ZIP still includes the v0.1.1 loader. Keep any unrecognized DLL in place.

With the game closed, open the original TXT or a full appearance card, choose **Appearance and body**, select the same variant and click **Build and install**. Keep **Use Lucia’s original eyes** off for the first test. If the eyes still look empty, check that option, rebuild and compare the same scene. Switching editors alone leaves installed patches unchanged. No new save is required.

**Verification** · The supplied files were tested offline. Both eye modes were built and read back for 919 #0. The in-game result on Tequila 1.1.0 is pending confirmation. A change in eye color on both protagonists is a separate symptom.

### 中文说明

- [#2](https://github.com/TheSlientnight/LuciaNative/issues/2) · 直接读取首行带 `# name` 的 ModMee 保存槽。名称只用于标识，不会用来猜测原型编号。
- [#3](https://github.com/TheSlientnight/LuciaNative/issues/3) · 对符合条件的空白眼睛记录，两张外观表都改为继承各自父级的资源。919 的 **0、4、5、9、18 号**符合该结构。10 号在对照测试中生成的补丁与 v0.1.1 逐字节一致。
- 新增 **使用露西亚原版眼睛**，默认关闭。开启后保留所选脸型、眉毛、睫毛和身材。只有开启时才会把这项选择写入完整分享卡，读取这种卡需要 v0.1.2 或更高版本。
- 编辑器识别并保留已经安装的指定 Tequila T2 加载器。压缩包内的加载器沿用 v0.1.1，遇到未知 DLL 仍会停止。

游戏关闭时，用原始 TXT 或完整外观卡选择 **原型外观与身材**，选回原来的编号，先不勾选原版眼睛，点 **生成并安装**。如果仍然缺眼，再勾选原版眼睛，重新生成并在同一场景对比。仅更换编辑器不会改变旧补丁。无需新开存档。

**验证范围** · 已用原帖附件完成离线测试，回读了 919 的 0 号两种眼睛方案。Tequila 1.1.0 实机显示仍待确认。两位主角同时出现眼睛偏色属于另一种现象。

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
