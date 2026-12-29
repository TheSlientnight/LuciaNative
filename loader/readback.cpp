// Offline smoke test, not part of the loader. All binaries this test loads
// are compiled locally. The original archives are only opened for reading.
#include <windows.h>
#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <string>
#include <vector>
namespace fs = std::filesystem;
using Buffer = std::vector<uint8_t>;
using OpenFn = HANDLE (*)(const wchar_t*);
#ifdef TEST_MAIN_IMAGE
// Same size convention as the upstream offline test/fakegame.cpp.
static volatile char fixture[65 << 20];
#endif

struct Block {
    char magic[8];
    uint64_t offset, size;
    uint32_t length, reserved;
    uint64_t digest;
};
static_assert(sizeof(Block) == 40);
struct Check {
    fs::path file, patch;
    Block header{};
    Buffer raw, replacement;
};
static HANDLE openRead(const wchar_t* path) {
    return CreateFileW(path, GENERIC_READ, FILE_SHARE_READ, nullptr, OPEN_EXISTING, 0, nullptr);
}
static Buffer readAt(const Check& c, OpenFn open, bool reopen) {
    auto h = open(c.file.c_str());
    if (h == INVALID_HANDLE_VALUE) return {};
    if (reopen) {
        HANDLE h2 = ReOpenFile(h, GENERIC_READ, FILE_SHARE_READ, 0);
        CloseHandle(h);
        h = h2;
        if (h == INVALID_HANDLE_VALUE) return {};
    }
    LARGE_INTEGER pos{};
    pos.QuadPart = c.header.offset - 8;
    Buffer b(c.header.length + 16);
    DWORD len = 0;
    const bool ok = SetFilePointerEx(h, pos, nullptr, FILE_BEGIN) &&
                    ReadFile(h,b.data(),DWORD(b.size()),&len,nullptr) && len == b.size();
    CloseHandle(h);
    if (!ok) return {};
    return b;
}
int wmain(int argc, wchar_t** argv) {
#ifdef TEST_MAIN_IMAGE
    fixture[0] = 1;
#endif
    const fs::path cwd = fs::current_path();
    const fs::path mods = cwd / L"mods";
    const fs::path loose = mods / L"loose" / L"Lucia919Native" / L"patch";
    const fs::path game = _wgetenv(L"TEST_RPF_ORIGINALS");
    if (!fs::exists(cwd / L"offline-only.marker") || !fs::exists(loose)) return 2;
    std::vector<Check> rows;
    for (const auto& arc : {L"anim.rpf",L"packs.rpf"}) {
        for (const auto& item : fs::directory_iterator(loose / arc)) {
            if (item.path().extension() != L".bin") continue;
            Check c;
            c.file = game / arc;
            c.patch = item.path().filename();
            std::ifstream input(item.path(), std::ios::binary);
            input.read(reinterpret_cast<char*>(&c.header),sizeof c.header);
            if (!input || memcmp(c.header.magic,"VPATCH01",8) || !c.header.length ||
                c.header.length > 1048576 || c.header.offset < 8) return 3;
            c.replacement.resize(c.header.length);
            input.read(reinterpret_cast<char*>(c.replacement.data()),c.header.length);
            if (!input) return 4;
            c.raw = readAt(c,openRead,false);
            if (c.raw.empty()) return 5;
            if (std::equal(c.replacement.begin(),c.replacement.end(),c.raw.begin()+8)) return 6;
            rows.push_back(std::move(c));
        }
    }
    if (rows.empty()) return 7;
    auto module = LoadLibraryW((mods / L"vicerpf_mods.dll").c_str());
    if (!module) return 8;
    OpenFn open = openRead;
#ifndef TEST_MAIN_IMAGE
    if (argc < 2) return 9;
    HMODULE fake = LoadLibraryW((cwd / L"larp-image-test.dll").c_str());
    if (!fake) return 10;
    open = reinterpret_cast<OpenFn>(GetProcAddress(fake, "openIt"));
    if (!open) return 11;
#endif
    const bool expectNew = _wgetenv(L"TEST_WANT_PATCHED") != nullptr;
    unsigned anim=0, packs=0, reopened=0;
    for (const auto& c : rows) {
        auto expect = c.raw;
        if (expectNew) {
            const auto start = c.header.offset-8, end = start + expect.size();
            for (const auto& z : rows) {
                if (z.file != c.file) continue;
                auto from = (std::max)(start,z.header.offset);
                auto to = (std::min)(end,z.header.offset+z.replacement.size());
                if (from < to) std::copy_n(z.replacement.data()+(from-z.header.offset),to-from,expect.data()+(from-start));
            }
        }
        for (bool again : {false,true}) {
            const auto got = readAt(c,open,again);
            if (got != expect) {
                fwprintf(stderr,L"Mismatch %ls reopen=%d bytes=%zu\n",c.patch.c_str(),int(again),got.size());
                return 12;
            }
            if (again) ++reopened;
        }
        if (c.file.filename() == L"anim.rpf") ++anim; else ++packs;
    }
    printf("Expected %s bytes: anim=%u packs=%u reopened=%u OK\n",expectNew?"patched":"stock",anim,packs,reopened);
    return 0;
}
