[← Home](../README.en.md) · [中文教程](guide.zh-CN.md) · [Get v0.1.1](https://github.com/TheSlientnight/LuciaNative/releases/tag/v0.1.1)

# From ModMee to story mode

Create and save your Lucia in **ModMee**, then run **Lucia Native** once to build a local patch. Already have a `.lucia.json` card? Start at step 2. For height changes, set the two paths in step 2 and jump to [Height controls](#height-controls).

> [!IMPORTANT]
> v0.1.1 targets Windows x64, an existing vodka installation and matching `1.0.2.1` game data. Install and roll back with the game closed. The result applies to **all saves** using this installation. Single-player story mode only.

## Testing v0.1.2

For [named F5 slots or missing eyes](https://github.com/TheSlientnight/LuciaNative/releases/tag/v0.1.2), use the test ZIP in that release. The screenshots and stable downloads below still show v0.1.1.

1. Open the original TXT, including any leading `# name`, or a full appearance card. Select **Appearance and body**. The number in the filename identifies a save slot. Pick the variant you used in ModMee.
2. With **Use Lucia’s original eyes** off, use **Build and install** with the game closed. Existing patches only change after a rebuild.
3. If eyes still look empty, repeat with the checkbox on and compare the same scene. The character keeps the selected face, brows, lashes and body. A card saved with this option on needs v0.1.2 or newer. **Body and height only** leaves the eyes alone.

The editor keeps an existing recognized Tequila T2 loader. It ships the same loader as v0.1.1. If the loader check fails, keep your DLL and report the exact message.

## Choose your language

Use **Language** in the upper right to switch between **English** and **简体中文**. **System** follows the Windows display language. Chinese Windows uses Simplified Chinese. Other languages use English. Switching keeps the current preview, file, variant and height selection.

**Already on v0.1.0?** Extract the new Windows ZIP to its own folder and run `LuciaNative.exe`. Keep your existing appearance, heights, share cards and rollback history. You can skip the loader update and character import.

The app saves your choice in `%LOCALAPPDATA%\LuciaNative\language.txt`. Choose **System** to follow Windows again. If the setting cannot be saved, the change lasts for this session. Windows controls the language of standard file dialogs and system buttons.

## Upgrading from Beta 2

**Did Lucia revert to her original look after switching to Native?** The previous loader could treat the launch cache as the game folder and skip valid appearance and height patches. Since v0.1.0, the loader uses the game directory selected by Vodka Continued. Native and Legacy share the same installed look.

1. Close the game. Extract the new Windows ZIP and run `LuciaNative.exe`.
2. Under **Loader folder**, select your existing `vodka` folder. Click **Update loader** and check the path.
3. Confirm and launch normally. Your appearance, both height settings and rollback history stay in place. No re-import is needed.

Extracting the ZIP alone leaves an existing DLL unchanged. A first install adds the new loader automatically. If the tool says both modes are already supported, you are up to date.

The updater checks the old DLL by SHA-256 and backs up a recognized copy to `vodka\.LuciaNative-loader-backup\vicerpf_mods.beta.2.bak`. Other resource mods may share this loader. An unknown DLL is left untouched. Verify its source before proceeding.

**Check the latest launch** in `vodka\mods\vicerpf_mods.log`. In Native mode, `Vodka Native: game folder from LARP_GAME_DIR` should point to the original game data. Search for `Lucia919Native`.

| Log entry | Meaning |
| --- | --- |
| `ready` | The patch passed validation against the original bytes. |
| `used` | The game read a patched range. Different scenes read different ranges, sometimes more than once. |
| `not used` | The loader skipped this block. Check the reason on the same line and redact private paths before posting it. |

**Downgrade**　The rollback button manages appearance history. To restore the previous loader, close the game, move the current DLL outside `mods` and copy the backup to `vodka\mods\vicerpf_mods.dll`. Keep one active copy. Downgrading brings back the Native path issue.

## 1. Save a Lucia character in ModMee

1. Follow the [ModMee setup guide](https://github.com/Modmee/modmee-character-editor). It is a separate tool.
2. In story mode, switch to Lucia, open F5, pick a compatible female base model and adjust her body. Note the **model variant**.
3. Use **F5 → Saved characters → Save current character**. Note the **save slot**. Once saved, exit the game normally.
4. Look in `vodka\plugins\modmee_saved` for the matching `character_d058819f_NUMBER.txt`. Keep the original so you can edit it in ModMee later.

**Example** — You used variant `#10` of the 919 model and saved in slot `3`. Select `character_d058819f_3.txt`. If the converter asks for a variant, select `10`. The slot is a file number. The variant describes the base look.

Newer ModMee releases also have [other sharing formats](https://github.com/Modmee/modmee-character-editor/blob/main/CHARACTER-SHARING.md). v0.1.1 cannot read `.mmchar` or `.mmnpc` directly. Renaming the extension will not convert them. If ModMee can load the character, save it again as Lucia and check for a supported TXT.

## 2. Get the app and set the two paths

Under **Assets** on the [release page](https://github.com/TheSlientnight/LuciaNative/releases/tag/v0.1.1), download `LuciaNative-v0.1.1-win-x64.zip`, extract it to a separate folder and open `LuciaNative.exe`. The Windows package includes the Python runtime. Keep the EXE outside `mods` and `plugins`.

<details>
<summary>Optional download check with PowerShell</summary>

Run the following in your downloads folder and compare the output with the [published SHA-256](LuciaNative-v0.1.1-win-x64.sha256). If they differ, stop and download a fresh copy.

```powershell
Get-FileHash -Algorithm SHA256 -LiteralPath '.\LuciaNative-v0.1.1-win-x64.zip'
```

</details>

| Label | Select | Example |
| --- | --- | --- |
| Game files | Folder containing `packs.rpf` and `anim.rpf` | `D:\Games\GTA VI` |
| Loader folder | The vodka folder containing `mods` or `plugins` | `D:\Games\vodka` |

**Browse** opens a folder picker. The app fills in paths automatically only when it finds a single matching installation. Verify both paths if you have multiple copies.

## 3. Choose the input and check the preview

| Input | Button and file |
| --- | --- |
| Current ModMee character | **Load current ModMee character** first tries `plugins\modmee_character.txt`, then Lucia's world snapshot. |
| Particular F5 slot | **Open file** opens the TXT from step 1. Files starting with `character_072b3ff4_` belong to Jason. His face and body are outside the importer's scope. |
| Shared character | **Open file** opens a `.lucia.json` from Lucia Native. |
| Configuration folder | **Open profile folder** reads the active character first. To select a specific slot, point directly at its TXT. |
| Saved Lucia state | Select `modmee_world_d058819f.txt` directly. If multiple models match the snapshot, use a profile that identifies the base model. |

![Example of the English interface showing the input paths, saved slot 3, variant 10 and the install button](images/preview-en.png)

Check the file name, **Preset** (model and variant), **Height scale** and **Body controls**. **Import limitations** lists conversion limits. The app previews data without rendering a 3D model. In this sample, one manual edit and zero snapshot matches still yield 26 controls because the selected model supplies defaults.

- Variant numbers start at zero. If several options appear, refer to the original selection in F5.
- Leave the matching `modmee.ini` and `modmee_src_look_*.txt` or corresponding `modmee_people` files together. A matching world snapshot can supply more body values. Old slots do not automatically inherit today's snapshot.
- Click **Reload** to reload after changing files.

<details>
<summary>Other accepted inputs and size limits</summary>

The importer understands ModMee `profile 2` and `character 1` texts, identifiable part caches and Lucia `world 2` snapshots. A ZIP may contain one profile with its companion files in their relative locations. Limits are 128 entries, 8 MiB both compressed and expanded, 256 KiB per configuration file, Store or Deflate. Lucia Native cards may be up to 64 KiB.

</details>

## 4. Build and install

| Button or mode | Effect |
| --- | --- |
| **Appearance and body** | Rebuild from the selected model and body. Includes supported eye and lip makeup. Previous custom additions such as a separate color patch may be lost. |
| **Body and height only** | Keep the face and makeup of the current compatible package and retain unspecified body values. A first install keeps the original face. |
| **Adjust heights** | Adjust player heights independently while keeping the existing look. |
| **Keep Lucia’s height** | Keep Lucia's current scale. Clear this to use the scale in the incoming profile. Jason's existing height is preserved when importing Lucia. |

With the game closed, click **Build and install**. Confirm the destination. Wait for a successful readback and installation, close the app and launch the game as usual. **Export to folder** only exports a local copy for inspection.

## 5. Check the result

Compare Lucia under similar lighting and posture. Change outfits, check sleepwear, view her from Jason's perspective and reload a save. New F5 edits take effect in the patch only after another import.

Lucia Native leaves ModMee's settings unchanged. If another tool keeps applying a competing appearance, check its automatic appearance settings. Keep your original character files for future edits.

Clothing, accessories, hairstyles, dye and tattoos stay under game control. Individual face sliders, skin warmth, muscle materials, extra makeup and dynamic effects may differ. Special story doubles, pre-rendered footage and every cutscene are outside the tested coverage.

## Height controls

![Height dialog, Lucia on top and Jason below, showing the estimated flat-shoe difference](images/height-en.png)

Click **Adjust heights**. Manual scales range from `0.942–1.250` for Lucia and `1.027–1.250` for Jason, in `0.001` steps. They use different scales. Equal numbers do not mean equal height. The estimated gap assumes flat shoes. Heels, terrain and stance affect what you see.

**Defaults** resets the fields. **Apply heights** applies the values after confirmation. Height changes cover the models and ordinary outfits while preserving special story proportions. To remove an installation entirely, use rollback.

## Share a character

**Sender** — After checking the preview, click **Save share card**. Send only the `.lucia.json`. It contains the supported Lucia settings and excludes Jason's height. Keep the ModMee originals for editing.

**Recipient** — Choose both local folders, open the card with **Open file**, review it and click **Build and install**. Body-only cards automatically preserve the recipient's existing face.

Do not share personal settings, `plugins`, saves, game archives, the local export folder or `.bin` files. Generated blocks may contain game data.

## Rollback and troubleshooting

Close the game and choose the same vodka directory. Click **Undo last install** to undo one installation at a time. Rolling back the first install removes the appearance if there was no previous package. A newly added loader is removed only if other loose mods do not need it.

| Location | Purpose |
| --- | --- |
| `vodka\mods\vicerpf_mods.dll` | Loader. Added if missing. An unrecognized existing DLL stops installation. |
| `vodka\mods\loose\Lucia919Native\patch` | Live patch. The legacy folder name supports upgrades and works with other compatible models. |
| `vodka\.Lucia919Native-history` | Verified rollback history. Keep it intact. |

> [!WARNING]
> After updating the loader, use v0.1.0 or a compatible later version to manage appearance and heights. Beta 1 does not recognize the additional Jason blocks. Avoid deleting individual files.

| Symptom | Next step |
| --- | --- |
| Incompatible head, eyes or skeleton | Check the chosen model. If you selected a folder, try the specific slot TXT and confirm the variant. A genuinely incompatible model may still work in body-only mode, which preserves the face. |
| Missing face or visible teeth only | Roll back to a known good appearance first. Check the game build, input and other patches. Avoid combining individual `.bin` files. |
| Fewer controls than expected | Check whether you opened an old slot or whether the current snapshot matches. |
| No visible change | Confirm you used **Build and install**, selected the active vodka directory and have no competing appearance override. |
| Compression, conflicting resources or unknown DLL | Keep the exact error and file name. Avoid overwriting the loader or editing game archives. |
| History mismatch or interrupted rollback | Leave the current files and backups in place and report the error. |

[File an issue](https://github.com/TheSlientnight/LuciaNative/issues/new/choose) with versions, source type, model variant, steps and the exact error. Redact account names and personal paths.
