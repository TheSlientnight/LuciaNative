"""Apply the one-time directory resolver to the pinned, unmodified ViceRPF source."""
import hashlib
from pathlib import Path
import sys

PIN = '6dde121e15c89dd48b9ea00e694dcf3767dad2f3254f128d2c13eb8c5add7676'

NATIVE = r'''
// Lucia Native compatibility, 2026-12. Only the main-image branch can enter
// here. Vodka Continued starts a cached larp.exe and passes the game the
// selected resource directory in LARP_GAME_DIR (not LARP_CACHE_DIR).
bool g_vodkaNative = false;

bool readVodkaNativeRoot(const wchar_t* image) {
    const std::wstring exe = lower(image);
    if (!endsWith(exe, L"\\larp.exe")) return false;
    const DWORD capacity = GetEnvironmentVariableW(L"LARP_GAME_DIR", nullptr, 0);
    if (!capacity) {
        logf(L"Vodka Native: no LARP_GAME_DIR; keeping the original argument resolver");
        return false;
    }
    // An explicit but bad root must never select an unrelated install.
    g_vodkaNative = true;
    std::wstring root(capacity, L'\0');
    const DWORD count = GetEnvironmentVariableW(L"LARP_GAME_DIR", root.data(), capacity);
    if (!count || count >= capacity) {
        logf(L"Vodka Native: LARP_GAME_DIR changed during startup; no game folder selected");
        return true;
    }
    root.resize(count);
    std::replace(root.begin(), root.end(), L'/', kSep);
    const size_t drive = root.compare(0, 4, L"\\\\?\\") == 0 ? 4 : 0;
    if (root.size() < drive + 3 || !((root[drive] >= L'A' && root[drive] <= L'Z') ||
                                      (root[drive] >= L'a' && root[drive] <= L'z')) ||
        root[drive+1] != L':' || root[drive+2] != kSep ||
        root.find(L':', drive+2) != std::wstring::npos) {
        logf(L"Vodka Native: LARP_GAME_DIR must be an absolute local path; no game folder selected");
        return true;
    }
    while (!root.empty() && root.back() == kSep) root.pop_back();
    for (const wchar_t* name : {L"\\anim.rpf", L"\\packs.rpf"}) {
        const DWORD attr = GetFileAttributesW((root + name).c_str());
        if (attr == INVALID_FILE_ATTRIBUTES || (attr & FILE_ATTRIBUTE_DIRECTORY)) {
            logf(L"Vodka Native: missing %s under LARP_GAME_DIR; no game folder selected", name);
            return true;
        }
    }
    g_gameFolder = root;  // original wide path used by addPatch and stock-byte checks
    g_gameDir = normParts(root.c_str());  // matching key for real and virtual G: opens
    logf(L"Vodka Native: game folder from LARP_GAME_DIR: %s", g_gameFolder.c_str());
    return true;
}
'''

def patch(source, dest):
    data = Path(source).read_bytes().replace(b'\r\n', b'\n')
    if hashlib.sha256(data).hexdigest() != PIN:
        raise ValueError('Expected the pristine ecbdffa56110424330567a96c75d49c1ed5788db source.')
    code = data.decode('utf-8')
    changes = [
        ('DWORD g_entryRva = 0,', NATIVE + '\nDWORD g_entryRva = 0,'),
        ('for (size_t i = 1; i < args.size() && !fileView; i++)',
         'for (size_t i = 1; !g_vodkaNative && i < args.size() && !fileView; i++)'),
        ('if (n > 0 && n < MAX_PATH * 4) {\n                std::wstring p = normParts(exePath);',
         'if (n > 0 && n < MAX_PATH * 4 && !readVodkaNativeRoot(exePath)) {\n                std::wstring p = normParts(exePath);'),
    ]
    for before, after in changes:
        if code.count(before) != 1:
            raise ValueError('Unexpected source layout')
        code = code.replace(before, after)
    with Path(dest).open('xb') as fp:
        fp.write(code.encode('utf-8'))

if __name__ == '__main__':
    patch(*sys.argv[1:])
