// What makes this a mod of the port: the function its mod loader calls (docs/MODS.md in the port), and the few things the rest
// of the mod asks of the port. Everything else is in the other files, which know nothing about the loader.
#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <memory>
#include <string>
#include <utility>

#ifndef NOMINMAX
#define NOMINMAX
#endif
#define WIN32_LEAN_AND_MEAN
#include <windows.h>

#include "sos_ap_hooks.h"
#include "sos_ap_log.h"
#include "sos_mod_api.h"
#include "sos_reveal_full_map.h"
#include "sos_reveal_map_points.h"

namespace fs = std::filesystem;

static const SosModHost* g_host;

static fs::path PathOf(const char* utf8) { return fs::path(reinterpret_cast<const char8_t*>(utf8)); }

void sos_ap_host_log(const char* line) { if (g_host) g_host->log(g_host, line); }
void sos_ap_host_notice(const char* text) { if (g_host) g_host->notice(g_host, text); }
void sos_ap_save_changed() { if (g_host) g_host->mark_modified(g_host); }

// The line of the log that says how it went: the last one, or the one that starts with READY.
static std::string Answer(const fs::path& log, bool& ready) {
    std::ifstream in(log);
    std::string last;
    for (std::string line; std::getline(in, line);) {
        const bool whole = !in.eof();
        while (!line.empty() && line.back() == '\r') line.pop_back();
        if (whole && line.starts_with("READY ")) { ready = true; return line.substr(6); }
        if (!line.empty()) last = line;
    }
    return last;
}

// Runs a program in a window of its own, which the player sees and can close, and waits until it says READY or ends. It may stay
// open after that: the tracker does. Its output goes to `log`. False with a reason when it ended without READY.
static bool RunInWindow(std::wstring command, const fs::path& log, std::string& why) {
    SECURITY_ATTRIBUTES inherited{sizeof(inherited), nullptr, TRUE};
    // Shared for writing: a tracker that is still open from the last time has it too.
    HANDLE out = CreateFileW(log.c_str(), GENERIC_WRITE, FILE_SHARE_READ | FILE_SHARE_WRITE, &inherited, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, nullptr);
    if (out == INVALID_HANDLE_VALUE) { why = "its save folder cannot be written"; return false; }
    // It gets this one handle and none of the game's: it can outlive the game.
    SIZE_T room = 0;
    InitializeProcThreadAttributeList(nullptr, 1, 0, &room);
    const auto memory = std::make_unique<char[]>(room);
    const auto list = reinterpret_cast<LPPROC_THREAD_ATTRIBUTE_LIST>(memory.get());
    wchar_t title[] = L"Sons of Sparta Randomizer";
    STARTUPINFOEXW start{};
    start.StartupInfo.cb = sizeof(start);
    start.StartupInfo.lpTitle = title;
    start.StartupInfo.dwFlags = STARTF_USESTDHANDLES | STARTF_USESHOWWINDOW;
    start.StartupInfo.wShowWindow = SW_SHOWNOACTIVATE;
    start.StartupInfo.hStdOutput = start.StartupInfo.hStdError = out;
    start.lpAttributeList = list;
    PROCESS_INFORMATION process{};
    BOOL started = FALSE;
    if (InitializeProcThreadAttributeList(list, 1, 0, &room)) {
        started = UpdateProcThreadAttribute(list, 0, PROC_THREAD_ATTRIBUTE_HANDLE_LIST, &out, sizeof(out), nullptr, nullptr) &&
                  CreateProcessW(nullptr, command.data(), nullptr, nullptr, TRUE, CREATE_NEW_CONSOLE | EXTENDED_STARTUPINFO_PRESENT, nullptr, nullptr,
                                 &start.StartupInfo, &process);
        if (!started) why = "Python could not be started, Windows error " + std::to_string(GetLastError());
        DeleteProcThreadAttributeList(list);
    } else {
        why = "Python could not be started";
    }
    CloseHandle(out);
    if (!started) return false;
    bool ready = false, ended = false;
    for (int turn = 0; turn < 1200 && !ready && !ended; ++turn) {
        ended = WaitForSingleObject(process.hProcess, 100) == WAIT_OBJECT_0;
        why = Answer(log, ready);
    }
    if (!ready && !ended) { TerminateProcess(process.hProcess, 1); why = "it took longer than two minutes"; }
    if (!ready && why.empty()) why = "its window was closed";
    CloseHandle(process.hThread);
    CloseHandle(process.hProcess);
    return ready;
}

// Turned on in the launcher: randomizer/start.py gets the seed and its saves ready, from the options of the Mods page. This is
// before the game's own code runs, so waiting here stops nothing, and the saves are not open yet. generator.txt, written by
// build.ps1, names Python and the script. Options go through the environment: what the player typed never becomes a command.
static void MakeRun(const SosModHost& host, const fs::path& folder) {
    const fs::path mod = PathOf(host.mod_dir);
    std::ifstream file(mod / "generator.txt");
    std::string python, script, why;
    if (!std::getline(file, python) || !std::getline(file, script)) {
        why = "generator.txt is missing in the mod's folder";
    } else {
        for (std::string* line : {&python, &script}) while (!line->empty() && line->back() == '\r') line->pop_back();
        for (const auto& [name, key] : {std::pair{"SOS_AP_NAME", "seed"}, {"SOS_AP_ORBS", "orbs"}, {"SOS_AP_TRACKER", "tracker"}}) {
            const char* value = host.option(&host, key);
            SetEnvironmentVariableW(PathOf(name).c_str(), PathOf(value ? value : "").c_str());
        }
        const auto quoted = [](const fs::path& path) { return L"\"" + path.wstring() + L"\""; };
        // Full paths, none of which ends in a backslash: that would swallow the closing quote.
        const std::wstring command = quoted(mod / PathOf(python.c_str())) + L" -E " + quoted(mod / PathOf(script.c_str())) +
                                     L" --folder " + quoted(fs::absolute(folder)) + L" --game " + quoted(fs::absolute(mod).parent_path().parent_path());
        if (RunInWindow(command, folder / "start_log.txt", why)) {
            sos_ap_host_log(("AP run: " + why).c_str());
            return;
        }
    }
    sos_ap_host_log(("AP run: failed: " + why).c_str());
    std::error_code error;
    const bool old = fs::exists(folder / "seed.txt", error);
    sos_ap_host_notice(((old ? "Randomizer: going on with the seed you had\n" : "Randomizer: no seed could be made\n") + why).c_str());
}

// Our own scripts name the seed file with SOS_AP_SEED, or say "-" for a run without a seed.
static void ChooseSeed(const SosModHost& host) {
    const char* named = std::getenv("SOS_AP_SEED");
    if (named && *named) {
        if (std::string(named) == "-") _putenv_s("SOS_AP_SEED", "");
        return;
    }
    const fs::path folder = PathOf(host.save_dir);
    MakeRun(host, folder);
    _putenv_s("SOS_AP_SEED", reinterpret_cast<const char*>((folder / "seed.txt").u8string().c_str()));
}

// The game's own map is always fully revealed: the port's "Reveal Full Map", built into the mod. With the setting on as well, the
// port finds its work done and leaves it.
static void RevealMap(const SosModHost& host) {
    static_assert(SOS_AP_LOG_STUB_BYTES + SOS_REVEAL_MAP_POINT_STUB_BYTES <= 53248, "stub_bytes of mod.json");
    std::string text = sos_reveal_full_map_apply(host.image, host.image_size, host.build_key, 1);
    if (text == "enabled") {
        text += ", points ";
        text += host.stubs_size < SOS_AP_LOG_STUB_BYTES + SOS_REVEAL_MAP_POINT_STUB_BYTES ? "without room" :
            sos_reveal_map_points_install(host.image, host.image_size, host.build_key, host.stubs + SOS_AP_LOG_STUB_BYTES, SOS_REVEAL_MAP_POINT_STUB_BYTES);
    }
    sos_ap_host_log(("AP map: revealed: " + text).c_str());
}

extern "C" SOS_MOD_EXPORT int sos_mod_start(const SosModHost* host, char* message, size_t message_size) try {
    if (!host || host->api_version != SOS_MOD_API_VERSION || host->struct_size < sizeof(SosModHost)) return 0;
    g_host = host;
    ChooseSeed(*host);
    const int hooks = sos_ap_log_install(host->image, host->image_size, host->build_key, host->stubs, size_t(host->stubs_size), message, message_size);
    if (hooks > 0) RevealMap(*host);
    return hooks;
} catch (const std::exception& error) {
    // Only reached before the first hook is in, or after they all are: installing them makes no exception.
    std::snprintf(message, message_size, "stopped by an error: %s", error.what());
    return -1;
}
