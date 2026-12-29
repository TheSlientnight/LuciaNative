# Rebuild the loader and the offline probes from pinned, locally staged sources.
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$Root,
    [string]$Python = 'python.exe'
)
$ErrorActionPreference = 'Stop'
$rootPath = (Resolve-Path -LiteralPath $Root).Path
$bin = Join-Path $rootPath 'llvm\bin'
$cc = Join-Path $bin 'x86_64-w64-mingw32-clang.exe'
$cxx = Join-Path $bin 'x86_64-w64-mingw32-clang++.exe'
$dest = Join-Path $rootPath 'build'
$opts = @('-DNOMINMAX','-DWIN32_LEAN_AND_MEAN','-O2','-I../dep/include')
foreach ($file in @($cc,$cxx,"$rootPath\dep\include\MinHook.h","$rootPath\loader\vicerpf_mods.cpp")) {
    if (!(Test-Path -LiteralPath $file -PathType Leaf)) { throw "Missing $file" }
}
if (Test-Path -LiteralPath $dest) { throw 'Use a clean build directory.' }
New-Item -ItemType Directory -Path $dest | Out-Null
$oldPath, $oldTemp, $oldTmp = $env:PATH, $env:TEMP, $env:TMP
Push-Location -LiteralPath $dest
try {
    $env:PATH = "$bin;$oldPath"
    $env:TEMP = $dest
    $env:TMP = $dest
    & $Python -B "$PSScriptRoot\apply_loader.py" ../loader/vicerpf_mods.cpp vicerpf_mods.cpp
    if ($LASTEXITCODE) { throw 'Source version or patch mismatch.' }
    & $cc @opts -c ../dep/src/buffer.c ../dep/src/hook.c ../dep/src/trampoline.c ../dep/src/hde/hde64.c
    if ($LASTEXITCODE) { throw 'MinHook build failed.' }
    & $cxx @opts -std=c++17 -shared -static -s '-Wl,--no-insert-timestamp' vicerpf_mods.cpp buffer.o hook.o trampoline.o hde64.o -o vicerpf_mods.dll
    if ($LASTEXITCODE) { throw 'Loader build failed.' }
    $digest = (Get-FileHash -LiteralPath 'vicerpf_mods.dll' -Algorithm SHA256).Hash
    if ($digest -ne '648f3f5ffa1f3d03bf9da1648b0c91e4bcc23682ad9207480f086f80fcfd996a') {
        throw "Unrecognised build $digest. Verify the compiler and source versions before use."
    }
    & $cxx @opts -std=c++17 -static -s -shared ../loader/test/fakegame.cpp -o larp-image-test.dll
    if ($LASTEXITCODE) { throw 'Upstream fixture build failed.' }
    & $cxx @opts -std=c++17 -static -municode -DTEST_MAIN_IMAGE '-Wl,--pdb=game_luciafixture_master.pdb' "$PSScriptRoot\readback.cpp" -o native-probe.exe
    if ($LASTEXITCODE) { throw 'Native fixture build failed.' }
    & $cxx @opts -std=c++17 -static -municode -s "$PSScriptRoot\readback.cpp" -o legacy-probe.exe
    if ($LASTEXITCODE) { throw 'Legacy fixture build failed.' }
    Write-Output "N1 verified. SHA-256 $digest"
}
finally {
    Pop-Location
    $env:PATH = $oldPath
    $env:TEMP = $oldTemp
    $env:TMP = $oldTmp
}
