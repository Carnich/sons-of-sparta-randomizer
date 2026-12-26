/* Shared by the Archipelago hooks: verified method-entry detours that go in all together or not at all. */
#pragma once

#include <cstddef>
#include <cstdint>
#include <cstring>
#include <string>

#include "sos_ap_sites.h"

constexpr size_t kSosApBridgeBytes = 32;  // of one bridge, see sos_ap_bridge

struct SosApHook {
    const char* name;
    SosCheatHandler handler;
    bool can_return;  // a nonzero handler result returns to the caller with the context's rax: the method does not run
};

/* `stubs` needs SOS_CHEAT_STUB_SIZE bytes for each hook. Returns `count`, 0 when nothing was changed, or -1 when a
 * rollback failed and the image must not run; `why` then has the reason. The handlers must be in the order of the table that
 * the generator wrote, which `names` has: a handler on the wrong method crashes the game. */
int sos_ap_install_hooks(uint8_t* image, uint64_t size, const SosCheatSite* sites, const char* const* names, const SosApHook* hooks, size_t count,
                         uint8_t* stubs, std::string& why);
bool sos_ap_function_matches(const uint8_t* image, uint64_t size, const SosCheatFunction& function);
const SosApBuild* sos_ap_build(const char* build_key, uint64_t size);

/* Every call of ours into the game goes through one of these: push rbp; xor ebp, ebp; mov r11, function; call r11; pop rbp; ret.
 * When a C# error is made, even one that the game catches itself, the game walks the whole stack to describe it. It cannot read
 * our own functions and trusts rbp there, which holds anything: that crashed. A zero in rbp ends the walk.
 * Only for functions without arguments on the stack (at most six whole numbers). */
uint8_t* sos_ap_bridge(uint8_t* at, const uint8_t* function);

/* What the mod asks of the port, through its mod loader (sos_ap_mod.cpp). From any thread and without waiting. */
void sos_ap_host_log(const char* line);
void sos_ap_host_notice(const char* text);
/* The save in play holds something the randomizer gave: it can never be ranked, exactly as after a cheat. */
void sos_ap_save_changed();

/* Adds a line to the reward log, from any thread and without waiting. `kind` must outlive the process. */
void sos_ap_log_note(const char* kind, const char* text, const char* more, int value);

/* Something the player and we must know about: a line in the log and in ap_errors.txt next to the seed file, and a message on
 * the screen. From any thread and without waiting. */
void sos_ap_log_problem(const char* text, const char* more);

/* A message for the player on the screen. From any thread and without waiting. */
void sos_ap_log_message(const char* text);

/* The randomizer, on when SOS_AP_SEED names a seed file: 0 and a reason when it is not asked for or cannot be
 * installed. Called by the reward log, before its own hooks are live. */
constexpr size_t kSosApBridges = 96;
constexpr size_t kSosApSwapStubBytes = AP_SWAP_COUNT * SOS_CHEAT_STUB_SIZE + kSosApBridges * kSosApBridgeBytes;
int sos_ap_swap_install(uint8_t* image, uint64_t size, const SosApBuild& build, uint8_t* stubs, std::string& why);
/* Gives one thing of any kind, as a place of the seed would: null, or why not. On the game thread; only for test runs. */
const char* sos_ap_swap_give(uint64_t player, const char* kind, const char* id, int count);
/* While true, no flag shows a card that fills the screen. Test runs set hundreds of flags at once. On the game thread. */
void sos_ap_swap_quiet(bool quiet);

/* Commands for test runs, from the file that SOS_AP_COMMANDS names (sos_ap_test.cpp): 0 and a reason when it is not asked for
 * or cannot be installed. Called by the reward log, before its own hooks are live. */
constexpr size_t kSosApTestBridges = AP_TEST_FN_COUNT + 19;
constexpr size_t kSosApTestStubBytes = kSosApTestBridges * kSosApBridgeBytes;
int sos_ap_test_install(uint8_t* image, uint64_t size, const SosApBuild& build, uint8_t* stubs, std::string& why);
/* Every frame of a PlayerController, from the one hook on it (AP_SITE_TICK); on the game thread. */
constexpr size_t kSosApPlayerIndex = 0xc0;  // PlayerController.myPlayerIdx, checked by mod/ap_sites.py
void sos_ap_test_tick(uint64_t controller);
void sos_ap_swap_tick(uint64_t controller);
/* The game has just been asked to add this micro flag; on the game thread. It may be a place of the seed, which the next frame pays. */
void sos_ap_swap_marked(uint64_t flag, uint64_t category);
/* The game is about to set a flag (SetFlagTrue's arguments); on the game thread. True when the flag is itself a thing of the
 * seed that this moment of the story would have given: its place was paid instead, and the flag must not be set. */
bool sos_ap_swap_flag_set(uint64_t flag, uint64_t player, int change);
/* The game is about to add a micro flag (AddMicroFlag's arguments); on the game thread. True when that would show the tutorial
 * card of a tool that the player does not have yet: the flag must then not be added. */
bool sos_ap_swap_hides_card(uint64_t flags, uint64_t flag, uint64_t category);
/* Reports rewards that waited too long for their flag; from the log's writer thread. */
void sos_ap_swap_watch();

template <typename T> T sos_ap_read(uint64_t address) {
    T value;
    std::memcpy(&value, reinterpret_cast<const void*>(uintptr_t(address)), sizeof(value));
    return value;
}
/* An IL2CPP string's text; anything that is not printable ASCII, and a quote, becomes '?'. */
void sos_ap_copy_string(uint64_t string, char* out, size_t capacity);
