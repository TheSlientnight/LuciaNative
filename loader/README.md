# ViceRPF for Vodka Native and Legacy

Lucia Native ships a Windows x64 build of [ViceRPF Modloader](https://github.com/0x000NULL/vicerpf-modloader/tree/ecbdffa56110424330567a96c75d49c1ed5788db) by Ethan Aldrich. The original [MIT license](../src/support/LICENSE) and [component notices](../src/support/THIRD_PARTY_NOTICES.md) apply to the respective upstream components.

## What changed

Vodka Continued 1.1.4 [starts a cached executable](https://git.gtahub.st/ClemEsBot1/vodka-continued/src/commit/0209b943fd2b52faa66b208bb5c160a4d9d41fc4/native/apps/launcher/src/main.rs#L1232) and [passes the actual game directory](https://git.gtahub.st/ClemEsBot1/vodka-continued/src/commit/0209b943fd2b52faa66b208bb5c160a4d9d41fc4/native/apps/launcher/src/main.rs#L1283) in `LARP_GAME_DIR`. The upstream main-image branch derived its lookup key from the cache and left the original data directory unset. The loader would skip even valid patches.

[apply_loader.py](apply_loader.py) adds a resolver in that branch for `larp.exe`. It checks the absolute local path and the presence of `anim.rpf` and `packs.rpf`, then sets the original directory and normalized lookup key. An invalid explicit path leaves the patches unused. With no variable the original parser remains available. Legacy keeps the upstream resolution path. The patch format, stock byte checks, range application and archive integrity behavior are unchanged.

## Rebuild on Windows x64

Use Python 3.12 with assertions enabled. Extract these sources and tools into an empty scratch directory. The table lists the expected folder names and SHA-256 of each upstream ZIP as downloaded for v0.1.0.

| Folder | Input | SHA-256 |
| --- | --- | --- |
| `loader` | [ViceRPF ecbdffa](https://codeload.github.com/0x000NULL/vicerpf-modloader/zip/ecbdffa56110424330567a96c75d49c1ed5788db) | `9d507b0cd56393e163946e3e02e9144c37a3e42976180e0fb03421cdd5b6b55c` |
| `dep` | [MinHook v1.3.3](https://codeload.github.com/TsudaKageyu/minhook/zip/refs/tags/v1.3.3) | `7c20d5101b50fb83296f3a3ee3889b0fb52a969c445fe41bc6f810853cc271b7` |
| `llvm` | [LLVM-MinGW 20261215 UCRT x86_64](https://github.com/mstorsjo/llvm-mingw/releases/download/20261215/llvm-mingw-20261215-ucrt-x86_64.zip) | `3a8a99a53ba23f48e8f9c41214e3170a97aeb1b0b7d9dd2eb4e2c514669a2797` |

Run from this directory. The script only builds into the scratch directory. It verifies the upstream source hash and the resulting DLL before compiling two offline test programs.

```powershell
.\build.ps1 -Root 'D:\Scratch\LuciaBuild' -Python 'python.exe'
Get-FileHash -Algorithm SHA256 -LiteralPath 'D:\Scratch\LuciaBuild\build\vicerpf_mods.dll'
```

Expected DLL digest for v0.1.0 and v0.1.1 is `648f3f5ffa1f3d03bf9da1648b0c91e4bcc23682ad9207480f086f80fcfd996a`. This matches [the bundled copy](../src/support/vicerpf_mods.dll).

## Offline verification

The optional regression suite requires your own matching installation and a complete local appearance patch. Use the same fresh build directory on a volume that supports sparse files. Supply the [original Beta 2 DLL](https://github.com/TheSlientnight/LuciaNative/blob/v0.1.0-beta.2/src/support/vicerpf_mods.dll) separately. The suite checks the original and updated digests and exercises only the locally built stand-ins. Do not use a game executable as a test fixture.

```powershell
python -B .\offline.py 'D:\Scratch\LuciaBuild' 'D:\Games\GTA VI' 'D:\Games\vodka\mods\loose\Lucia919Native' 'D:\Scratch\beta2\vicerpf_mods.dll' 'D:\Scratch\LuciaBuild\build\vicerpf_mods.dll'
```

The 11 cases cover the previous failure, Native, Legacy, extra arguments, Unicode and extended paths, missing or invalid directories, and reopened file handles. The test compares actual bytes on either side of each range. The number of ranges depends on the appearance. Keep the scratch data private and discard it after checking the results. The test does not establish how every outfit or cutscene looks in game.
