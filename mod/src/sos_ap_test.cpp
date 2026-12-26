// Commands for a running test copy, so that a test does not need a restart for every spot or step of the story. Off unless
// SOS_AP_COMMANDS names a file; play.cmd never sets it. The file is replaced as a whole by research/tools/test/game_live.py:
//   <number>                              a new number is a new batch
//   go <tab> <area> <tab> <x> <tab> <y>   loads the area, also when it is this one, and puts the player there
//   flag|unflag <tab> <flag>              changes the save without a reward, as when a save is loaded
//   gain <tab> <flag>                     the same as when the story sets it
//   micro|unmicro <tab> <category> <tab> <flag>
//   give <tab> item|flag|tool <tab> <ID> <tab> <count>      as a place of the seed would
//   take <tab> <item>                     all of that item, out of the wallet
//   where                                 the area and the position, into the log
//   dump <tab> <file>                     all flags of the save, as the game's own text
//   look <tab> <file> <tab> <path> ...    writes 1 or 0 for each path: whether that object is there and switched on
//   near <tab> <file> <tab> <x> <tab> <y> lists what lives or does something this far around the player, also what is switched off: a line of
//                                         <number> <tab> <on: 2 seen, 1 but under something off, 0 off> <tab> <x> <tab> <y> <tab> <kinds> <tab> <path>
//   switch <tab> <number> <tab> <name> <tab> 0|1    switches that object off or on; the name is a check
//   end
// A thread of ours reads the file. The commands run on the game's thread, in the frame of the player's controller. The answers are
// lines of kind TEST in the log; the last one of a batch is "done <number>", with the number of failures.
#include <algorithm>
#include <atomic>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <iterator>
#include <mutex>
#include <sstream>
#include <thread>
#include <vector>

#include "runtime_cheats.h"  // only its types
#include "sos_ap_hooks.h"

namespace {

using Clock = std::chrono::steady_clock;
using Command = std::vector<std::string>;

struct Spot {
    float x, y, z;
};

constexpr size_t kNative = 0x10;  // UnityEngine.Object
constexpr size_t kTextLength = 0x10, kTextStart = 0x14;
constexpr size_t kPerFrame = 40;
constexpr size_t kArraySize = 0x18, kListStart = 0x20, kMostListed = 600;  // an array of the game
constexpr int kDeepest = 40;
// What makes an object worth listing [level files]: people and animals, scenes, what starts when somebody walks in, sounds, what looks at a flag.
constexpr const char* kKinds[] = {"ActionPerformer", "FSMOwner", "Animator", "PlayableDirector", "CampfireDirector", "InvokeEventModuleOnTriggerEnter2D", "PropTriggerEventModule",
                                  "AutoInteractTrigger", "StudioEventEmitter", "ToggleByUnlockCheck", "FlaggedInteractable", "ModularInteractableBehaviour", "AltarInteractable", "ContainerBehaviour"};
constexpr float kFade = 0.1f;  // seconds, as in the developers' own jumps
constexpr std::chrono::milliseconds kLeast{1500}, kLeastElsewhere{300}, kMost{30000};  // to the same area; to another one
constexpr int kFromGameplay = 0, kFromLoad = 1;

struct {
    void*(SOS_CHEAT_SYSV* pawn)(uint64_t controller, const void*);
    // The position is a struct of three floats: x and y together in one register, z in the next.
    void(SOS_CHEAT_SYSV* travel)(uint64_t player, void* scene, double xy, float z, float to_black, float from_black, uint8_t destroy, void* preset, const void*);
    uint8_t(SOS_CHEAT_SYSV* set_flag)(void* flags, void* id, uint64_t player, int change, const void*);
    void(SOS_CHEAT_SYSV* remove_flag)(void* flags, void* id, uint64_t player, const void*);
    uint8_t(SOS_CHEAT_SYSV* has_flag)(void* flags, void* id, const void*);
    void(SOS_CHEAT_SYSV* add_micro)(void* flags, void* id, void* category, const void*);
    void(SOS_CHEAT_SYSV* remove_micro)(void* flags, void* id, void* category, const void*);
    void*(SOS_CHEAT_SYSV* flags_text)(void* flags, const void*);
    void*(SOS_CHEAT_SYSV* player_flags)(uint64_t player, const void*);
    int32_t(SOS_CHEAT_SYSV* active_scene)(const void*);
    void*(SOS_CHEAT_SYSV* scene_name)(int32_t* scene, const void*);
    void*(SOS_CHEAT_SYSV* find_active)(void* path, const void*);
    void*(SOS_CHEAT_SYSV* transform)(uint64_t object, const void*);
    Spot(SOS_CHEAT_SYSV* position)(void* transform, const void*);
    void*(SOS_CHEAT_SYSV* find_part)(uint64_t object, void* type, const void*);
    void(SOS_CHEAT_SYSV* put)(void* movement, double xy, const void*);  // x and y together in one register
    void(SOS_CHEAT_SYSV* set_active)(void* object, uint8_t on, const void*);
    int32_t(SOS_CHEAT_SYSV* scene_count)(const void*);
    int32_t(SOS_CHEAT_SYSV* scene_at)(int32_t index, const void*);
    void*(SOS_CHEAT_SYSV* roots)(int32_t* scene, const void*);
    int32_t(SOS_CHEAT_SYSV* child_count)(void* transform, const void*);
    void*(SOS_CHEAT_SYSV* child)(void* transform, int32_t index, const void*);
    uint8_t(SOS_CHEAT_SYSV* is_on)(void* object, const void*);
    decltype(SosCheatBindings::get_game_object) object_of;
    decltype(SosCheatBindings::object_name) object_name;
    float(SOS_CHEAT_SYSV* get_speed)(const void*);
    void(SOS_CHEAT_SYSV* set_speed)(float speed, const void*);
    int64_t(SOS_CHEAT_SYSV* wallet_has)(void* wallet, void* item, const void*);
    uint8_t(SOS_CHEAT_SYSV* wallet_take)(void* wallet, void* item, int64_t count, const void*);
    decltype(SosCheatBindings::try_get_wallet) wallet;
    decltype(SosCheatBindings::item_by_id) item_by_id;
    decltype(SosCheatBindings::is_player) is_player;
    decltype(SosCheatBindings::string_new) string_new;
} game;

// Between the reader and the game's thread, which never waits: when the lock is taken it looks again in the next frame.
std::mutex g_mutex;
std::vector<Command> g_new;                      // a whole batch; its first entry is the number
std::vector<std::pair<std::string, std::string>> g_files;  // path and text, for the reader to write
std::atomic<bool> g_sent{false};

// Only the game's thread uses these.
std::vector<Command> g_batch;
size_t g_next = 0;
int g_failed = 0;
bool g_on = false;   // set once, before the first hook is live
float g_speed = 1;  // the game's own speed is raised to this; its pauses and slow moments stay
struct {
    bool on = false;
    std::string scene;
    float x = 0, y = 0;
    Clock::time_point since;
    std::chrono::milliseconds least{};
} g_trip;

bool Living(uint64_t object) { return object && sos_ap_read<uint64_t>(object + kNative); }

std::string SceneName() {
    int32_t scene = game.active_scene(nullptr);
    char name[96];
    sos_ap_copy_string(reinterpret_cast<uintptr_t>(game.scene_name(&scene, nullptr)), name, sizeof(name));
    return name;
}

Spot Where(uint64_t player) { return game.position(game.transform(player, nullptr), nullptr); }

void Say(const std::string& what, const std::string& answer, int value = 0) { sos_ap_log_note("TEST", what.c_str(), answer.c_str(), value); }

std::string Here(uint64_t player) {
    const Spot at = Where(player);
    char text[64];
    std::snprintf(text, sizeof(text), " %.2f %.2f", double(at.x), double(at.y));
    return SceneName() + text;
}

std::string NameOf(void* object) {
    char name[160];
    sos_ap_copy_string(reinterpret_cast<uintptr_t>(game.object_name(object, nullptr)), name, sizeof(name));
    return name;
}

struct Around {
    Spot at;
    float x, y;
    void* kinds[std::size(kKinds)];
    std::vector<std::string> found;
};

void ListAround(Around& around, void* object, void* transform, const std::string& number, const std::string& above, bool seen, int deep) {
    if (!Living(uint64_t(object)) || !Living(uint64_t(transform)) || deep > kDeepest || around.found.size() >= kMostListed) return;
    const bool on = game.is_on(object, nullptr) != 0;
    const std::string path = above + NameOf(object);
    const Spot at = game.position(transform, nullptr);
    if (std::fabs(at.x - around.at.x) <= around.x && std::fabs(at.y - around.at.y) <= around.y) {
        std::string kinds;
        for (size_t i = 0; i < std::size(kKinds); ++i) {
            if (around.kinds[i] && Living(uint64_t(game.find_part(uint64_t(object), around.kinds[i], nullptr)))) kinds += (kinds.empty() ? "" : ",") + std::string(kKinds[i]);
        }
        char spot[64];
        std::snprintf(spot, sizeof(spot), "\t%c\t%.2f\t%.2f\t", !on ? '0' : seen ? '2' : '1', double(at.x), double(at.y));
        if (!kinds.empty()) around.found.push_back(number + spot + kinds + "\t" + path);
    }
    const int32_t children = game.child_count(transform, nullptr);
    for (int32_t i = 0; i < children; ++i) {
        void* below = game.child(transform, i, nullptr);
        if (Living(uint64_t(below))) ListAround(around, game.object_of(below, nullptr), below, number + "/" + std::to_string(i), path + "/", seen && on, deep + 1);
    }
}

// The object with this number: the scene, which of its topmost objects, and from there which child each time.
void* Numbered(const std::string& number) {
    std::vector<int32_t> steps;
    std::istringstream text(number);
    for (std::string step; std::getline(text, step, '/');) steps.push_back(std::atoi(step.c_str()));
    if (steps.size() < 2 || steps[0] < 0 || steps[0] >= game.scene_count(nullptr)) return nullptr;
    int32_t scene = game.scene_at(steps[0], nullptr);
    const auto roots = reinterpret_cast<uintptr_t>(game.roots(&scene, nullptr));
    if (!roots || steps[1] < 0 || steps[1] >= sos_ap_read<int32_t>(roots + kArraySize)) return nullptr;
    void* object = sos_ap_read<void*>(roots + kListStart + 8 * size_t(steps[1]));
    for (size_t i = 2; i < steps.size(); ++i) {
        void* transform = Living(uint64_t(object)) ? game.transform(uint64_t(object), nullptr) : nullptr;
        if (!Living(uint64_t(transform)) || steps[i] < 0 || steps[i] >= game.child_count(transform, nullptr)) return nullptr;
        void* below = game.child(transform, steps[i], nullptr);
        object = Living(uint64_t(below)) ? game.object_of(below, nullptr) : nullptr;
    }
    return Living(uint64_t(object)) ? object : nullptr;
}

// Null when it worked, or what went wrong.
const char* Run(const Command& command, uint64_t player) {
    const std::string& verb = command[0];
    const size_t words = command.size();
    void* flags = game.player_flags(player, nullptr);
    if (!flags) return "the player has no flags";
    if (verb == "where" && words == 1) return Say("where", Here(player)), nullptr;
    if (verb == "speed" && words == 2) {
        g_speed = std::clamp(std::strtof(command[1].c_str(), nullptr), 1.0f, 20.0f);
        return game.set_speed(g_speed, nullptr), nullptr;
    }
    if (verb == "put" && words == 3) {  // in the area where he is, without loading it again
        const float at[2] = {std::strtof(command[1].c_str(), nullptr), std::strtof(command[2].c_str(), nullptr)};
        if (!std::isfinite(at[0]) || !std::isfinite(at[1])) return "not a position";
        void* type = game.string_new("PlayerMovement");
        void* movement = type ? game.find_part(player, type, nullptr) : nullptr;
        if (!Living(reinterpret_cast<uintptr_t>(movement))) return "the player cannot move";
        double xy;
        std::memcpy(&xy, at, sizeof(xy));
        return game.put(movement, xy, nullptr), nullptr;
    }
    if (verb == "go" && words == 4) {
        char *after_x = nullptr, *after_y = nullptr;
        const float at[2] = {std::strtof(command[2].c_str(), &after_x), std::strtof(command[3].c_str(), &after_y)};
        if (*after_x || *after_y || !std::isfinite(at[0]) || !std::isfinite(at[1])) return "not a position";
        void* scene = game.string_new(command[1].c_str());
        if (!scene) return "no text";
        double xy;
        std::memcpy(&xy, at, sizeof(xy));
        g_trip = {true, command[1], at[0], at[1], Clock::now(), SceneName() == command[1] ? kLeast : kLeastElsewhere};
        game.travel(player, scene, xy, 0, kFade, kFade, 1, nullptr, nullptr);
        return nullptr;
    }
    if (verb == "dump" && words == 2) {
        const auto text = reinterpret_cast<uintptr_t>(game.flags_text(flags, nullptr));
        if (!text) return "no text";
        std::string out(size_t(std::max(0, sos_ap_read<int32_t>(text + kTextLength))), '?');
        for (size_t i = 0; i < out.size(); ++i) {
            if (const auto c = sos_ap_read<uint16_t>(text + kTextStart + 2 * i); c < 0x80) out[i] = char(c);
        }
        const std::scoped_lock lock{g_mutex};  // the reader only holds it to move a list
        g_files.emplace_back(command[1], std::move(out));
        return nullptr;
    }
    if (verb == "look" && words > 2) {
        std::string out;
        for (size_t i = 2; i < words; ++i) {
            void* name = game.string_new(command[i].c_str());
            out += name && Living(reinterpret_cast<uintptr_t>(game.find_active(name, nullptr))) ? '1' : '0';
        }
        const std::scoped_lock lock{g_mutex};
        g_files.emplace_back(command[1], std::move(out));
        return nullptr;
    }
    if (verb == "near" && words == 4) {
        Around around{Where(player), std::strtof(command[2].c_str(), nullptr), std::strtof(command[3].c_str(), nullptr), {}, {}};
        for (size_t i = 0; i < std::size(kKinds); ++i) around.kinds[i] = game.string_new(kKinds[i]);
        for (int32_t s = 0; s < game.scene_count(nullptr); ++s) {
            int32_t scene = game.scene_at(s, nullptr);
            const auto roots = reinterpret_cast<uintptr_t>(game.roots(&scene, nullptr));
            for (int32_t i = 0; roots && i < sos_ap_read<int32_t>(roots + kArraySize); ++i) {
                void* object = sos_ap_read<void*>(roots + kListStart + 8 * size_t(i));
                if (Living(uint64_t(object))) ListAround(around, object, game.transform(uint64_t(object), nullptr), std::to_string(s) + "/" + std::to_string(i), "", true, 0);
            }
        }
        std::string out;
        for (const std::string& line : around.found) out += line + "\n";
        const std::scoped_lock lock{g_mutex};
        g_files.emplace_back(command[1], std::move(out));
        return nullptr;
    }
    if (verb == "switch" && words == 4 && (command[3] == "0" || command[3] == "1")) {
        void* object = Numbered(command[1]);
        if (!object || NameOf(object) != command[2]) return "that object is not there any more";
        return game.set_active(object, command[3] == "1", nullptr), nullptr;
    }
    if (verb == "give" && words == 4) {
        const char* wrong = sos_ap_swap_give(player, command[1].c_str(), command[2].c_str(), std::atoi(command[3].c_str()));
        if (!wrong) sos_ap_save_changed();
        return wrong;
    }
    if (verb == "take" && words == 2) {
        void* name = game.string_new(command[1].c_str());
        void* item = name ? game.item_by_id(name, nullptr) : nullptr;
        void* wallet = game.wallet(reinterpret_cast<void*>(uintptr_t(player)), nullptr);
        if (!wallet || !Living(reinterpret_cast<uintptr_t>(item))) return "no such item, or no wallet";
        const int64_t count = game.wallet_has(wallet, item, nullptr);
        return count > 0 && !game.wallet_take(wallet, item, count, nullptr) ? "it could not be taken" : nullptr;
    }
    const bool micro = verb == "micro" || verb == "unmicro";
    if ((!micro && verb != "flag" && verb != "unflag" && verb != "gain") || words != (micro ? 3 : 2)) return "unknown command";
    void* id = game.string_new(command.back().c_str());
    void* category = micro ? game.string_new(command[1].c_str()) : nullptr;
    if (!id || (micro && !category)) return "no text";
    sos_ap_save_changed();
    if (verb == "micro") return game.add_micro(flags, id, category, nullptr), nullptr;
    if (verb == "unmicro") return game.remove_micro(flags, id, category, nullptr), nullptr;
    sos_ap_swap_quiet(verb != "gain");
    if (verb == "unflag") game.remove_flag(flags, id, player, nullptr);
    else game.set_flag(flags, id, player, verb == "gain" ? kFromGameplay : kFromLoad, nullptr);
    sos_ap_swap_quiet(false);
    // A flag that is a thing of the seed is not set by `gain`: its place is paid instead.
    if (verb != "gain" && (game.has_flag(flags, id, nullptr) != 0) != (verb == "flag")) return "the flag did not change";
    return nullptr;
}

// True while a trip is still going.
bool Travelling(uint64_t player) {
    if (!g_trip.on) return false;
    const auto taken = Clock::now() - g_trip.since;
    if (taken < g_trip.least) return true;
    const Spot at = Where(player);
    const bool there = SceneName() == g_trip.scene && std::fabs(at.x - g_trip.x) < 3;
    if (!there && taken < kMost) return true;
    g_trip.on = false;
    if (!there) ++g_failed;
    Say(there ? "arrived" : "NOT arrived", Here(player), int(std::chrono::duration_cast<std::chrono::milliseconds>(taken).count()));
    return false;
}

void Tick(uint64_t controller) {
    if (g_speed > 1 && game.get_speed(nullptr) == 1) game.set_speed(g_speed, nullptr);
    if (g_batch.empty() && !g_sent.load(std::memory_order_acquire)) return;
    if (!Living(controller) || sos_ap_read<int32_t>(controller + kSosApPlayerIndex) != 0) return;
    void* pawn = game.pawn(controller, nullptr);
    const uint64_t player = reinterpret_cast<uintptr_t>(pawn);
    if (!Living(player) || !game.is_player(pawn, nullptr)) return;
    if (g_batch.empty()) {
        const std::unique_lock lock{g_mutex, std::try_to_lock};
        if (!lock) return;
        g_batch.swap(g_new);
        g_sent.store(false, std::memory_order_release);
        if (g_batch.empty()) return;
        g_next = 1;
        g_failed = 0;
    }
    for (size_t n = 0; n < kPerFrame; ++n) {
        if (Travelling(player)) return;
        if (g_next == g_batch.size()) {
            Say("done " + g_batch[0][0], "", g_failed);
            g_batch.clear();
            return;
        }
        const Command command = g_batch[g_next++];
        if (const char* wrong = Run(command, player)) {
            ++g_failed;
            Say("FAILED " + command[0] + (command.size() > 1 ? " " + command.back() : ""), wrong);
        }
    }
}

// A complete file with another number than `last`, or nothing.
std::vector<Command> ReadCommands(const std::string& path, const std::string& last) {
    std::ifstream file(path);
    std::vector<Command> out;
    std::string line;
    while (std::getline(file, line)) {
        if (!line.empty() && line.back() == '\r') line.pop_back();
        if (line == "end") return out.empty() || out[0][0].empty() || out[0][0] == last ? std::vector<Command>{} : out;
        Command words;
        size_t from = 0;
        for (size_t tab; (tab = line.find('\t', from)) != std::string::npos; from = tab + 1) words.push_back(line.substr(from, tab - from));
        words.push_back(line.substr(from));
        out.push_back(std::move(words));
    }
    return {};
}

void Reader(const std::string path) {
    std::string last;
    for (;; std::this_thread::sleep_for(std::chrono::milliseconds(40))) {
        std::vector<std::pair<std::string, std::string>> files;
        {
            const std::scoped_lock lock{g_mutex};
            files.swap(g_files);
        }
        for (const auto& [name, text] : files) {
            const std::string part = name + ".part";
            std::ofstream(part, std::ios::binary) << text;
            std::remove(name.c_str());
            std::rename(part.c_str(), name.c_str());
        }
        if (g_sent.load(std::memory_order_acquire)) continue;
        auto batch = ReadCommands(path, last);
        if (batch.empty()) continue;
        last = batch[0][0];
        const std::scoped_lock lock{g_mutex};
        g_new = std::move(batch);
        g_sent.store(true, std::memory_order_release);
    }
}

} // namespace

int sos_ap_test_install(uint8_t* image, uint64_t size, const SosApBuild& build, uint8_t* stubs, std::string& why) {
    const char* path = std::getenv("SOS_AP_COMMANDS");
    if (!path || !*path) return 0;
    const SosCheatBuild* cheats = sos_cheat_build(build.build);
    const int needed[] = {SOS_CHEAT_FN_IS_PLAYER, SOS_CHEAT_FN_TRY_GET_WALLET, SOS_CHEAT_FN_ITEM_BY_ID, SOS_CHEAT_FN_GET_GAME_OBJECT, SOS_CHEAT_FN_OBJECT_NAME};
    const char* reason = "the game's functions are unknown";
    if (!cheats || !sos_cheat_functions_verify(image, size, cheats, needed, std::size(needed), &reason)) {
        why = reason;
        return 0;
    }
    const int shared[] = {AP_FN_SET_FLAG, AP_FN_HAS_FLAG, AP_FN_ADD_MICRO, AP_FN_PAWN_OBJECT, AP_FN_PLAYER_FLAGS, AP_FN_OBJECT_TRANSFORM, AP_FN_POSITION, AP_FN_TRAVEL, AP_FN_FIND_ACTIVE, AP_FN_FIND_PART, AP_FN_SET_ACTIVE};
    bool good = true;
    for (const SosCheatFunction& function : build.test_functions) good = good && sos_ap_function_matches(image, size, function);
    for (const int function : shared) good = good && sos_ap_function_matches(image, size, build.functions[function]);
    if (!good) {
        why = "a game function the test commands call does not match";
        return 0;
    }
    size_t bridges = 0;
    static_assert(size_t(AP_TEST_FN_COUNT) + std::size(shared) + 8 <= kSosApTestBridges);
    const auto bridge = [&](auto& to, uint32_t function) {
        to = reinterpret_cast<std::remove_reference_t<decltype(to)>>(
            sos_ap_bridge(stubs + kSosApBridgeBytes * bridges++, image + function));
    };
    bridge(game.pawn, build.functions[AP_FN_PAWN_OBJECT].begin);
    bridge(game.travel, build.functions[AP_FN_TRAVEL].begin);
    bridge(game.remove_flag, build.test_functions[AP_TEST_FN_REMOVE_FLAG].begin);
    bridge(game.remove_micro, build.test_functions[AP_TEST_FN_REMOVE_MICRO].begin);
    bridge(game.flags_text, build.test_functions[AP_TEST_FN_FLAGS_TEXT].begin);
    bridge(game.active_scene, build.functions[AP_FN_ACTIVE_SCENE].begin);
    bridge(game.scene_name, build.functions[AP_FN_SCENE_NAME].begin);
    bridge(game.get_speed, build.test_functions[AP_TEST_FN_GET_SPEED].begin);
    bridge(game.set_speed, build.test_functions[AP_TEST_FN_SET_SPEED].begin);
    bridge(game.put, build.test_functions[AP_TEST_FN_PUT].begin);
    bridge(game.scene_count, build.test_functions[AP_TEST_FN_SCENE_COUNT].begin);
    bridge(game.scene_at, build.test_functions[AP_TEST_FN_SCENE_AT].begin);
    bridge(game.roots, build.test_functions[AP_TEST_FN_ROOTS].begin);
    bridge(game.child_count, build.test_functions[AP_TEST_FN_CHILD_COUNT].begin);
    bridge(game.child, build.test_functions[AP_TEST_FN_CHILD].begin);
    bridge(game.is_on, build.test_functions[AP_TEST_FN_IS_ON].begin);
    bridge(game.set_active, build.functions[AP_FN_SET_ACTIVE].begin);
    bridge(game.object_of, cheats->functions[SOS_CHEAT_FN_GET_GAME_OBJECT].begin);
    bridge(game.object_name, cheats->functions[SOS_CHEAT_FN_OBJECT_NAME].begin);
    bridge(game.find_part, build.functions[AP_FN_FIND_PART].begin);
    bridge(game.find_active, build.functions[AP_FN_FIND_ACTIVE].begin);
    bridge(game.set_flag, build.functions[AP_FN_SET_FLAG].begin);
    bridge(game.has_flag, build.functions[AP_FN_HAS_FLAG].begin);
    bridge(game.add_micro, build.functions[AP_FN_ADD_MICRO].begin);
    bridge(game.player_flags, build.functions[AP_FN_PLAYER_FLAGS].begin);
    bridge(game.transform, build.functions[AP_FN_OBJECT_TRANSFORM].begin);
    bridge(game.position, build.functions[AP_FN_POSITION].begin);
    bridge(game.wallet_has, build.test_functions[AP_TEST_FN_WALLET_HAS].begin);
    bridge(game.wallet_take, build.test_functions[AP_TEST_FN_WALLET_TAKE].begin);
    bridge(game.wallet, cheats->functions[SOS_CHEAT_FN_TRY_GET_WALLET].begin);
    bridge(game.item_by_id, cheats->functions[SOS_CHEAT_FN_ITEM_BY_ID].begin);
    bridge(game.is_player, cheats->functions[SOS_CHEAT_FN_IS_PLAYER].begin);
    bridge(game.string_new, uint32_t(cheats->string_new));
    g_on = true;
    std::thread(Reader, std::string(path)).detach();
    why = path;
    return 1;
}

void sos_ap_test_tick(uint64_t controller) {
    if (g_on) Tick(controller);
}
