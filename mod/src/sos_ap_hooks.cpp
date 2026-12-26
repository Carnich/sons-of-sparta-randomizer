#include "sos_ap_hooks.h"

#include <vector>

namespace {

constexpr size_t kStringLength = 0x10, kStringText = 0x14;

uint64_t Fnv(const uint8_t* data, size_t size) {
    uint64_t hash = UINT64_C(0xcbf29ce484222325);
    for (size_t i = 0; i < size; ++i) hash = (hash ^ data[i]) * UINT64_C(0x100000001b3);
    return hash;
}

bool Verify(const uint8_t* image, uint64_t size, const SosCheatSite& site) {
    const bool entry = site.rva == site.method.begin && site.length == 6;
    const bool short_method = site.rva == site.method.begin + 5 && site.length == 8;  // SHORT in mod/ap_sites.py
    // LIST_CHECK there: one `mov rdx, [rip + x]` in the middle. METER_CHECK: `mov rdi, [r14 + 0x10]; test rdi, rdi`
    const bool inside = site.rva > site.method.begin && site.rva + site.length < site.method.end && site.length == 7;
    // EFFECT_CHECK: `mov rdi, [rip + x]`
    const bool load = inside && site.rip_displacement == 3 &&
                      (std::memcmp(site.original, "\x48\x8b\x15", 3) == 0 || std::memcmp(site.original, "\x48\x8b\x3d", 3) == 0);
    const bool meter = inside && std::memcmp(site.original, "\x49\x8b\x7e\x10\x48\x85\xff", 7) == 0;
    return (entry || short_method || load || meter) && site.executed == site.length &&
           site.rva % SOS_CHEAT_ATOMIC_BLOCK + site.length <= SOS_CHEAT_ATOMIC_BLOCK && (load || site.rip_displacement < 0) &&
           !site.relative_branch && sos_ap_function_matches(image, size, {site.method.begin, site.method.end, site.method_hash}) &&
           std::memcmp(image + site.rva, site.original, site.length) == 0;
}

} // namespace

bool sos_ap_function_matches(const uint8_t* image, uint64_t size, const SosCheatFunction& function) {
    return function.begin < function.end && function.end <= size &&
           Fnv(image + function.begin, function.end - function.begin) == function.hash;
}

const SosApBuild* sos_ap_build(const char* build_key, uint64_t size) {
    for (const auto* build : kApBuilds) {
        if (build_key && std::strcmp(build_key, build->build) == 0 && size == build->image_size) return build;
    }
    return nullptr;
}

void sos_ap_copy_string(uint64_t string, char* out, size_t capacity) {
    size_t n = 0;
    const auto length = string ? sos_ap_read<int32_t>(string + kStringLength) : 0;
    for (int32_t i = 0; i < length && n + 1 < capacity; ++i) {
        const auto c = sos_ap_read<uint16_t>(string + kStringText + 2u * uint32_t(i));
        out[n++] = c >= 0x20 && c < 0x7f && c != '"' ? char(c) : '?';
    }
    out[n] = 0;
}

uint8_t* sos_ap_bridge(uint8_t* at, const uint8_t* function) {
    static_assert(kSosApBridgeBytes >= 18);
    const uint64_t target = reinterpret_cast<uintptr_t>(function);
    const uint8_t before[] = {0x55, 0x31, 0xed, 0x49, 0xbb}, after[] = {0x41, 0xff, 0xd3, 0x5d, 0xc3};
    std::memcpy(at, before, sizeof(before));
    std::memcpy(at + sizeof(before), &target, sizeof(target));
    std::memcpy(at + sizeof(before) + sizeof(target), after, sizeof(after));
    return at;
}

int sos_ap_install_hooks(uint8_t* image, uint64_t size, const SosCheatSite* sites, const char* const* names, const SosApHook* hooks, size_t count,
                         uint8_t* stubs, std::string& why) {
    std::vector<SosCheatDetour> detours(count);
    for (size_t i = 0; i < count; ++i) {
        if (std::strcmp(names[i], hooks[i].name) != 0) {
            why = std::string("the handlers are in the wrong order at ") + hooks[i].name;
            return 0;
        }
        if (!Verify(image, size, sites[i])) {
            why = std::string("the game code does not match at ") + hooks[i].name;
            return 0;
        }
        uint8_t* stub = stubs + i * SOS_CHEAT_STUB_SIZE;
        const auto build = hooks[i].can_return ? sos_cheat_stub_build_with_return : sos_cheat_stub_build;
        if (!build(stub, SOS_CHEAT_STUB_SIZE, image, &sites[i], hooks[i].handler) ||
            !sos_cheat_detour_prepare(&detours[i], image, &sites[i], stub)) {
            why = std::string("no stub could be prepared for ") + hooks[i].name;
            return 0;
        }
    }
    for (size_t i = 0; i < count; ++i) {
        if (sos_cheat_detour_write(&detours[i], 1) == SOS_CHEAT_WRITE_DONE) continue;
        bool restored = true;
        while (i > 0) {
            if (sos_cheat_detour_write(&detours[--i], 0) != SOS_CHEAT_WRITE_DONE) restored = false;
        }
        why = restored ? "the hooks could not be installed" : "rollback failed";
        return restored ? 0 : -1;
    }
    return int(count);
}
