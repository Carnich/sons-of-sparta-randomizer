#include "sos_ap_log.h"

#include <array>
#include <atomic>
#include <chrono>
#include <cinttypes>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <ctime>
#include <memory>
#include <string>
#include <thread>
#include <type_traits>

#include "sos_ap_hooks.h"

namespace {

// IL2CPP object layout: a List<T> keeps its array at +0x10 and its size at +0x18; an array's elements start at +0x20. mod/ap_sites.py checks the game's own fields below.
constexpr size_t kListItems = 0x10, kListSize = 0x18, kArrayData = 0x20;
constexpr size_t kInstanceItem = 0x20, kInstanceCount = 0x28, kItemName = 0x18, kItemType = 0x50, kSkillIds = 0x10;

constexpr size_t kChainMax = 12, kTextMax = 96;
constexpr size_t kQueueSize = 8192;  // a power of two; loading a save sets every flag it holds at once
constexpr uint64_t kFrameStep = 64 * 1024, kStackSpan = 256 * 1024;

struct Event {
    const char* kind = "";
    int value = 0;       // the change type, or the item type
    int64_t count = 0;
    uint64_t ms = 0;
    uint32_t chain[kChainMax] = {};  // return addresses as image offsets, innermost first
    uint32_t depth = 0;
    char text[kTextMax] = "";
    char more[kTextMax] = "";
};

// A bounded queue (D. Vyukov's): any thread adds without waiting, the one writer thread takes. A full queue drops the
// event and counts it, so a hook never blocks the game.
struct Slot {
    std::atomic<size_t> turn;
    Event event;
};
std::unique_ptr<Slot[]> g_queue;
std::atomic<size_t> g_tail{0};
std::atomic<uint32_t> g_dropped{0};

uintptr_t g_image;
uint64_t g_size;
std::chrono::steady_clock::time_point g_start;

void Push(const Event& event) {
    size_t tail = g_tail.load(std::memory_order_relaxed);
    for (;;) {
        Slot& slot = g_queue[tail & (kQueueSize - 1)];
        const auto turn = intptr_t(slot.turn.load(std::memory_order_acquire)) - intptr_t(tail);
        if (turn == 0) {
            if (!g_tail.compare_exchange_weak(tail, tail + 1, std::memory_order_relaxed)) continue;
            slot.event = event;
            slot.turn.store(tail + 1, std::memory_order_release);
            return;
        }
        if (turn < 0) {
            g_dropped.fetch_add(1, std::memory_order_relaxed);
            return;
        }
        tail = g_tail.load(std::memory_order_relaxed);
    }
}

template <typename T> T Read(uint64_t address) { return sos_ap_read<T>(address); }

void CopyString(uint64_t string, char (&out)[kTextMax]) { sos_ap_copy_string(string, out, kTextMax); }

// The callers, from the return address and then the rbp chain the game's methods keep. It ends at the first frame that is
// not above the last one or whose return address is outside the game's image.
void CopyChain(const SosCheatContext* context, Event& event) {
    const uint64_t rsp = sos_cheat_guest_rsp(context);
    uint64_t at = Read<uint64_t>(rsp), frame = context->rbp, last = rsp;
    while (event.depth < kChainMax && at > g_image && at - g_image < g_size) {
        event.chain[event.depth++] = uint32_t(at - g_image);
        if ((frame & 7u) || frame <= last || frame - last > kFrameStep || frame - rsp > kStackSpan) break;
        at = Read<uint64_t>(frame + 8);
        last = frame;
        frame = Read<uint64_t>(frame);
    }
}

uint64_t Now() {
    return uint64_t(std::chrono::duration_cast<std::chrono::milliseconds>(std::chrono::steady_clock::now() - g_start).count());
}

Event Begin(const char* kind, const SosCheatContext* context) {
    Event event;
    event.kind = kind;
    event.ms = Now();
    CopyChain(context, event);
    return event;
}

void CopyItem(uint64_t item, Event& event) {
    if (!item) return;
    CopyString(Read<uint64_t>(item + kItemName), event.text);
    event.value = Read<int32_t>(item + kItemType);
}

// Handlers: rdi is `this`, then rsi, rdx, rcx. They return 0, so the game's own method runs, unless the swap says otherwise.
SOS_CHEAT_SYSV int SetFlag(SosCheatContext* context, SosCheatVector*) {
    Event event = Begin("SET_FLAG", context);
    CopyString(context->rsi, event.text);
    event.value = int(uint32_t(context->rcx));
    // Some objects set the same flag in every frame; one line is enough.
    static char last[sizeof(event.text)];  // only the game thread comes here
    if (event.value != 0 || std::strcmp(last, event.text)) Push(event);
    std::snprintf(last, sizeof(last), "%s", event.text);
    if (!sos_ap_swap_flag_set(context->rsi, context->rdx, event.value)) return 0;
    context->rax = 0;  // SetFlagTrue's own answer when nothing changed
    return 1;
}

SOS_CHEAT_SYSV int FlagAdded(SosCheatContext* context, SosCheatVector*) {
    Event event = Begin("FLAG_ADDED", context);
    CopyString(context->rdx, event.text);
    Push(event);
    return 0;
}

SOS_CHEAT_SYSV int RemoveFlag(SosCheatContext* context, SosCheatVector*) {
    Event event = Begin("REMOVE_FLAG", context);
    CopyString(context->rsi, event.text);
    Push(event);
    return 0;
}

SOS_CHEAT_SYSV int MicroFlag(SosCheatContext* context, SosCheatVector*) {
    if (sos_ap_swap_hides_card(context->rdi, context->rsi, context->rdx)) return 1;
    sos_ap_swap_marked(context->rsi, context->rdx);
    Event event = Begin("MICRO_FLAG", context);
    CopyString(context->rsi, event.text);
    CopyString(context->rdx, event.more);
    Push(event);
    return 0;
}

// PlayerController.TickControls(this, seconds)
SOS_CHEAT_SYSV int Tick(SosCheatContext* context, SosCheatVector*) {
    sos_ap_swap_tick(context->rdi);
    sos_ap_test_tick(context->rdi);
    return 0;
}

SOS_CHEAT_SYSV int FlagsLoaded(SosCheatContext* context, SosCheatVector*) {
    Push(Begin("FLAGS_LOADED", context));
    return 0;
}

SOS_CHEAT_SYSV int AddItem(SosCheatContext* context, SosCheatVector*) {
    Event event = Begin("ADD_ITEM", context);
    if (context->rsi) {
        CopyItem(Read<uint64_t>(context->rsi + kInstanceItem), event);
        event.count = Read<int64_t>(context->rsi + kInstanceCount);
    }
    Push(event);
    return 0;
}

SOS_CHEAT_SYSV int Wallet(SosCheatContext* context, SosCheatVector*) {
    Event event = Begin("WALLET", context);
    CopyItem(context->rsi, event);
    event.count = int64_t(context->rdx);
    Push(event);
    return 0;
}

SOS_CHEAT_SYSV int AddSkill(SosCheatContext* context, SosCheatVector*) {
    Event event = Begin("ADD_SKILL", context);
    const uint64_t list = context->rdi ? Read<uint64_t>(context->rdi + kSkillIds) : 0;
    const uint64_t items = list ? Read<uint64_t>(list + kListItems) : 0;
    event.count = list ? Read<int32_t>(list + kListSize) : 0;
    if (items && event.count > 0) CopyString(Read<uint64_t>(items + kArrayData), event.text);
    if (items && event.count > 1) CopyString(Read<uint64_t>(items + kArrayData + 8), event.more);
    Push(event);
    return 0;
}

SOS_CHEAT_SYSV int GrantReward(SosCheatContext* context, SosCheatVector*) {
    Event event = Begin("GRANT_REWARD", context);
    event.value = int(uint32_t(context->rdx));
    Push(event);
    return 0;
}

constexpr char kProblem[] = "PROBLEM", kMessage[] = "MESSAGE";

void Notice(const std::string& text) { sos_ap_host_notice(text.c_str()); }

void Problem(const char* text, const char* more) {
    const char* seed = std::getenv("SOS_AP_SEED");
    std::string path = seed ? seed : "";
    const size_t slash = path.find_last_of("/\\");
    path = (slash == std::string::npos ? "" : path.substr(0, slash + 1)) + "ap_errors.txt";
    bool saved = false;
    if (FILE* file = std::fopen(path.c_str(), "a")) {
        char when[32] = "";
        const std::time_t now = std::time(nullptr);
        std::strftime(when, sizeof(when), "%Y-%m-%d %H:%M:%S", std::localtime(&now));
        std::fprintf(file, "%s  %s: %s\n", when, text, more);
        saved = std::fclose(file) == 0;
    }
    Notice(std::string("Randomizer problem: ") + text + "\n" + more + (saved ? "\nPlease report it. Saved in ap_errors.txt" : ""));
}

void Write(const Event& event) {
    if (event.kind == kProblem) Problem(event.text, event.more);
    if (event.kind == kMessage) Notice(event.text);
    char chain[kChainMax * 9 + 1] = "";
    size_t used = 0;
    for (uint32_t i = 0; i < event.depth; ++i) {
        used += size_t(std::snprintf(chain + used, sizeof(chain) - used, "%s%x", i ? "," : "", event.chain[i]));
    }
    char line[1024];
    std::snprintf(line, sizeof(line), "AP log: t=%" PRIu64 ".%03u %s id=\"%s\" more=\"%s\" value=%d count=%" PRId64 " chain=%s", event.ms / 1000,
                  unsigned(event.ms % 1000), event.kind, event.text, event.more, event.value, event.count, chain);
    sos_ap_host_log(line);
}

void Writer() {
    size_t head = 0, written = 0;
    for (;;) {
        for (;; ++head) {
            Slot& slot = g_queue[head & (kQueueSize - 1)];
            if (slot.turn.load(std::memory_order_acquire) != head + 1) break;
            const Event event = slot.event;
            slot.turn.store(head + kQueueSize, std::memory_order_release);
            Write(event);
            // Loading a save sets every flag it holds at once: let the port's own queue empty in between.
            if (++written % 256 == 0) std::this_thread::sleep_for(std::chrono::milliseconds(1));
        }
        if (const uint32_t dropped = g_dropped.exchange(0, std::memory_order_relaxed)) {
            sos_ap_host_log(("AP log: " + std::to_string(dropped) + " events lost, the queue was full").c_str());
        }
        sos_ap_swap_watch();
        std::this_thread::sleep_for(std::chrono::milliseconds(50));
    }
}

const SosApHook kHooks[AP_SITE_COUNT] = {
    {"SET_FLAG", SetFlag, true},       {"FLAG_ADDED", FlagAdded, false},     {"REMOVE_FLAG", RemoveFlag, false},
    {"MICRO_FLAG", MicroFlag, true},   {"FLAGS_LOADED", FlagsLoaded, false}, {"ADD_ITEM", AddItem, false},
    {"WALLET", Wallet, false},          {"ADD_SKILL", AddSkill, false},       {"GRANT_REWARD", GrantReward, false},
    {"TICK", Tick, false},
};

} // namespace

void sos_ap_log_note(const char* kind, const char* text, const char* more, int value) {
    if (!g_queue) return;
    Event event;
    event.kind = kind;
    event.ms = Now();
    event.value = value;
    std::snprintf(event.text, sizeof(event.text), "%s", text);
    std::snprintf(event.more, sizeof(event.more), "%s", more);
    Push(event);
}

void sos_ap_log_problem(const char* text, const char* more) { sos_ap_log_note(kProblem, text, more, 0); }

void sos_ap_log_message(const char* text) { sos_ap_log_note(kMessage, text, "", 0); }

int sos_ap_log_install(uint8_t* image, uint64_t size, const char* build_key, uint8_t* stubs, size_t stubs_size,
                       char* message, size_t message_size) {
    const auto report = [=](const std::string& text, int hooks) {
        if (message && message_size) std::snprintf(message, message_size, "%s", text.c_str());
        return hooks;
    };
    static_assert(SOS_AP_LOG_STUB_BYTES >= SOS_CHEAT_STUB_SIZE * AP_SITE_COUNT + kSosApSwapStubBytes + kSosApTestStubBytes);
    if (!__builtin_cpu_supports("avx")) return report("AVX is required", 0);
    const SosApBuild* build = sos_ap_build(build_key, size);
    if (!build) return report("this game build is not supported", 0);
    if (!image || !stubs || stubs_size < SOS_AP_LOG_STUB_BYTES) return report("no room for the hooks", 0);
    // Everything a handler uses must exist before the first detour is live.
    g_queue = std::make_unique<Slot[]>(kQueueSize);
    for (size_t i = 0; i < kQueueSize; ++i) g_queue[i].turn.store(i, std::memory_order_relaxed);
    g_image = reinterpret_cast<uintptr_t>(image);
    g_size = size;
    g_start = std::chrono::steady_clock::now();
    // The swap goes first: it checks SetFlagTrue, which the log's own hook changes.
    std::string swap, why;
    const int swapped = sos_ap_swap_install(image, size, *build, stubs + AP_SITE_COUNT * SOS_CHEAT_STUB_SIZE, swap);
    if (swapped < 0) return report(swap, -1);
    std::string test;
    const int commands = sos_ap_test_install(image, size, *build, stubs + AP_SITE_COUNT * SOS_CHEAT_STUB_SIZE + kSosApSwapStubBytes, test);
    if (commands < 0) return report(test, -1);
    const int logged = sos_ap_install_hooks(image, size, build->sites, kSosApSiteNames, kHooks, AP_SITE_COUNT, stubs, why);
    if (logged < 0) return report(why, -1);
    if (logged || swapped || commands) std::thread(Writer).detach();
    std::string text = logged ? "on" : why;
    if (!swap.empty()) text += (swapped ? "; swap on: " : "; swap off: ") + swap;
    if (!test.empty()) text += (commands ? "; test commands on: " : "; test commands off: ") + test;
    if (swapped) Notice("Randomizer on: " + swap);
    else if (!swap.empty()) Problem("it is OFF, this is the normal game", swap.c_str());
    return report(text, logged + swapped + commands);
}
