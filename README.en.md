<p align="center">
  <img src="docs/images/hero.png" alt="Lucia Native · A companion for ModMee" width="100%">
</p>

<p align="center">
  <a href="README.md">简体中文</a>　·　<b>English</b>　·　<a href="docs/guide.en.md">Setup guide</a>　·　<a href="CHANGELOG.md">Changelog</a>　·　<a href="https://github.com/TheSlientnight/LuciaNative/issues/new/choose">Report an issue</a>
</p>

# Lucia Native

**Create a look in ModMee. Import it once. Use it in story mode.**

Lucia Native turns a saved Lucia character into a local appearance patch. Close the converter when installation finishes. The game continues to handle clothing stores, the wardrobe, haircuts, tattoos and wheel accessories. When you want a new look, import another character or roll back.

**[Download v0.1.1 for Windows x64](https://github.com/TheSlientnight/LuciaNative/releases/download/v0.1.1/LuciaNative-v0.1.1-win-x64.zip)**　·　[Release notes and checksum](https://github.com/TheSlientnight/LuciaNative/releases/tag/v0.1.1)　·　[Get ModMee](https://github.com/Modmee/modmee-character-editor/releases)

| System | Character creation | Interface | Version |
| --- | --- | --- | --- |
| Windows x64 · Vodka Continued (Native / Legacy) · game data `1.0.2.1` | [ModMee Character Editor](https://github.com/Modmee/modmee-character-editor) | English / 简体中文 | `v0.1.1` |

> [!IMPORTANT]
> **Use ModMee to design and save your character first.** If you already have a `.lucia.json` card or only want to adjust player heights, you can skip F5. ModMee, the game and the launcher are separate downloads. [Step-by-step guide →](docs/guide.en.md)

> **Named F5 slot won’t open, or eyes missing after import?** The [v0.1.2 test build](https://github.com/TheSlientnight/LuciaNative/releases/tag/v0.1.2) reads named slots and adjusts eye inheritance. Rebuild with **Appearance and body** to apply the change. Please share in-game results in [#3](https://github.com/TheSlientnight/LuciaNative/issues/3).

## Choose your language

Use **Language** in the upper right to switch between **English** and **简体中文**. **System** follows the Windows display language. Chinese Windows uses Simplified Chinese. Other languages use English. Switching keeps the current preview, file, variant and height selection.

**Already on v0.1.0?** Extract the new Windows ZIP to its own folder and run `LuciaNative.exe`. Keep your existing appearance, heights, share cards and rollback history. You can skip the loader update and character import.

## Upgrading from Beta 2

**Did Lucia revert to her original look after switching to Native?** The previous loader could treat the launch cache as the game folder and skip valid appearance and height patches. Since v0.1.0, the loader uses the game directory selected by Vodka Continued. Native and Legacy share the same installed look.

1. Close the game. Extract the new Windows ZIP and run `LuciaNative.exe`.
2. Under **Loader folder**, select your existing `vodka` folder. Click **Update loader** and check the path.
3. Confirm and launch normally. Your appearance, both height settings and rollback history stay in place. No re-import is needed.

Extracting the ZIP alone leaves an existing DLL unchanged. A first install adds the new loader automatically. If the tool says both modes are already supported, you are up to date.

## Pick the right input

| What you want | Click | Input |
| --- | --- | --- |
| Your current F5 character | **Load current ModMee character** | Keep the active configuration and its sidecar files together |
| A specific F5 save slot | **Open file** | `vodka\plugins\modmee_saved\character_d058819f_NUMBER.txt` |
| A friend's card | **Open file** | `*.lucia.json` |
| Height changes only | **Adjust heights** | No profile needed |

**Slot and variant are independent.** The example below uses saved slot `3` and model variant `#10`. If you want a particular slot, select that TXT file directly. Selecting a configuration directory gives the active character priority.

![v0.1.1 showing an example from slot 3 and model variant 10](docs/images/preview-en.png)

## First install

1. **Save in ModMee.** In story mode as Lucia, open **F5 → Saved characters → Save current character**. Note the native variant number, then exit the game.
2. **Extract the Windows ZIP** to its own folder and run `LuciaNative.exe`. Point **Game files** to the directory containing `packs.rpf` and `anim.rpf`. For **Loader folder**, select the `vodka` directory itself.
3. **Select an input.** Use **Appearance and body** to import the compatible base look and body. **Body and height only** keeps the face from your current native package, or the original face on a first install.
4. **Review and install.** Check the variant, height, body count and any limitations. With the game closed, click **Build and install**. Close the tool and start the game normally.
5. **Test the result.** Check Lucia as the player and from Jason's perspective. Try changing clothes and reloading. Check for two tools applying different looks if ModMee still controls the same character.

[Full walkthrough, recovery and troubleshooting →](docs/guide.en.md)

## What carries over

| Feature | v0.1.1 support |
| --- | --- |
| Lucia's base appearance | Compatible female head, eyes, brows, lashes, torso and supported makeup from the selected variant |
| Body | Recognized body controls and base defaults, plus values from a matching current snapshot when available |
| Heights | Separate scale controls for Lucia and Jason. Heels and posture affect the result |
| Sharing | **Save share card** saves a small JSON card. Each recipient builds the patch from their own game files |
| Rollback | **Undo last install** restores the previous package in the same vodka installation, one step at a time |

Individual face sliders, precise dye colors, skin warmth, additional makeup, muscle textures and dynamic effects may differ. Hair, clothing, tattoos and wheel accessories stay under game control. Special actors and every cutscene have not been tested individually.

## How it works

The converter resolves the source variant, combines supported parameters and builds verified patch ranges offline. On the next launch, [ViceRPF Modloader](https://github.com/0x000NULL/vicerpf-modloader) applies those ranges when the game reads the relevant resources. The converter doesn't poll the player, request repeated outfit changes or take over the wardrobe. Import again after editing your character in F5.

> [!NOTE]
> A patch applies to **all saves using that installation**. The original game archives, saves and ModMee settings remain untouched. If a variant, archive, compression limit or conflict blocks the build, keep the error message and avoid mixing individual `.bin` files.

## Downloads and support

- Download `LuciaNative-v0.1.1-win-x64.zip` under Releases. GitHub's automatic source archives contain no ready-to-run EXE.
- [SHA-256](docs/LuciaNative-v0.1.1-win-x64.sha256) · [Offline guide PDF](https://github.com/TheSlientnight/LuciaNative/releases/download/v0.1.1/LuciaNative-v0.1.1-guide.pdf) · [Build notes in Chinese](src/BUILD.md) · [Loader build](loader/README.md) · [Third-party notices](NOTICE.md)
- [Report an issue](https://github.com/TheSlientnight/LuciaNative/issues/new/choose) with your tool, game and ModMee versions, input method, variant number and exact error. Redact personal paths. Do not attach saves, complete plugin folders or game assets.

Thanks to [ModMee](https://github.com/Modmee/modmee-character-editor) for the editor and [ViceRPF Modloader](https://github.com/0x000NULL/vicerpf-modloader) for loading support. This independent community tool is unaffiliated with those projects, Rockstar Games and Take-Two. Single-player story mode only.
