// Chests and other places give what a seed file says instead of their own reward. The file (SOS_AP_SEED) is made by
// randomizer/randomize.py:
//   sos-seed <tab> 2 <tab> <game version> <tab> <seed name>
//   <flag> <tab> item|flag|tool <tab> <ID> <tab> <count>   what the chest or place with this flag gives, one line for each thing
//   place <tab> <flag> <tab> <key> <tab> 1            how a place outside of chests is recognised: table:<name> or item:<name>,
//                                                     the reward it would give, then @<x>,<y> when several give the same.
//                                                     or @flag when its flag was set just before, for the same reward at
//                                                     other moments. Or flag:<flag>, a thing that is a flag and that the
//                                                     story sets there. Or set:<flag>, a flag that the story does set and
//                                                     that pays for this place at that moment. Or mark:<category>/<name>, the same
//                                                     for one of the save's small marks, such as the first dog that is petted. Or
//                                                     begin:<name>, something that a new game pays by itself, for what the skipped
//                                                     story would have given
//   lock <tab> <flag> <tab> <x>,<y>:<text> <tab> 1    the thing at this spot cannot be used without the flag; the text says why
//   stay <tab> <flag> <tab> <since>@<x>,<y>:<text> <tab> 1    no fast travel from this spot once the flag <since> is set and until
//                                                     <flag> is: the thing there is lost for good when the area loads again
//   name <tab> <flag> <tab> <card>:<name> <tab> 1     tells the player "You found: <name>" when this flag is given, and hides
//                                                     its tutorial card before that
//   keep <tab> <flag or key> <tab> - <tab> 1          a chest or place that keeps its own reward on purpose
//   start <tab> flag|tool <tab> <ID> <tab> 1          what the player always has from the beginning
//   story <tab> <flag> <tab> - <tab> 1                a new game starts with this flag, as if that part of the story were over
//   begin <tab> <area> <tab> <x>,<y> <tab> 1          and there, not in the prologue
//   tool <tab> <flag> <tab> <message>:<card>:<name> <tab> 1   a tool that is separate from its place in the story, see below
//   step <tab> <tool> <tab> <flag>:<card>:<text> <tab> <n>   the tool is progressive: when the player has it already, the next copy is
//                                                     its upgrade <n>, 1 first. The flag is the one the game has for that upgrade,
//                                                     and the card is how the names of the assets begin that its altar
//                                                     shows (one for each level the player can have), which are hidden
//
//   with <tab> <tool or upgrade> <tab> <flag> <tab> 1   a flag of the game that comes with this tool or upgrade, such as the one for
//                                                     the second attack of a subweapon. The story cannot set it before
//
//   open <tab> <flag> <tab> <solved> <tab> 1          the scene of <flag> closes the room until a puzzle is solved, which sets <solved>.
//                                                     From outside it stays shut. So <solved> is set together with <flag>, or, for a
//                                                     save where it was not, when an area loads: these puzzles are always skipped
//   chain <tab> <name>:<text> <tab> <tool or upgrade> <tab> <n>   a progressive thing made of several tools or upgrades that work on
//                                                     their own. `<flag> tool <name> 1` gives the first one, 1 first, that the
//                                                     player does not have
//
//   shop <tab> <flag> <tab> <item>:<name>|<text> <tab> 1   the slot of a shop that sells the piece of gear with this flag in the normal
//                                                     game is the place "Shop_<flag>", with the key flag:Shop_<flag>. The screen
//                                                     shows the gear that the seed sells there, or this name and text with the icon of
//                                                     the item. See ShopFront
//   price <tab> <flag> <tab> <item> <tab> <n>         what the upgrade with this flag costs
//   orbs <tab> * <tab> - <tab> <n>                    every Blood Orb is worth <n> hundredths of its value
//   limit <tab> <item> <tab> - <tab> <n>              no pedestal of the levels asks for more than <n> of this item
//   block <tab> <flag> <tab> - <tab> 1                the game never sets this flag, for things that only make up for a skipped scene. Also an
//                                                     item or a reward table that the game never hands out, when the place that
//                                                     stands for it pays in another way
//   combine <tab> <flag> <tab> <item>:<part>,<part>.. <tab> 1   when the player has been given all the parts, he gets the item, and the flag is
//                                                     set, which takes the parts away. With - for the item only the flag. A part can
//                                                     also be flag:<flag>, something that has to be done as well
//   hide <tab> <object> <tab> <flag>:<place> <tab> 1  the object of a level that looks at the flag is switched off, for people of the story
//                                                     who are left over; with a place instead of * only until that place is done.
//                                                     <flag>:<place>:<child> switches off only that part of it, such as what starts a scene
//   pretend <tab> <object> <tab> <flag> <tab> 1       the object of a level that looks at the flag always hears that it is set, for people
//                                                     who only go away when a boss is dead, and for scenes that start when only one of
//                                                     two flags is set, the one before them or their own
//   leave <tab> <object> <tab> <flag>:<place> <tab> 1 the same, but only once the place is done and the area is loaded again: somebody
//                                                     who goes home after his scene, and not in front of the player
//   pull <tab> <area> <tab> <flag>:<x0>,<y0>,<x1>,<y1>:<x>,<y> <tab> 1   until the flag is set, a player who comes into this part of the area
//                                                     is taken to <x>,<y>: a boss fight that was only made to be started from inside
//   skip <tab> * <tab> - <tab> 1                      the player can skip story scenes with the game's own button, as with its setting
//                                                     "Cinematic Skip"
//   skip <tab> <object> <tab> <x>,<y> <tab> <n>       the scene of this object there ends by itself after <n> milliseconds, and its talk never starts
//   calm ...                                         only in older seeds; read and ignored
//
// The story gives a tool by setting a flag (Get_Knife for the Xyele), and that same flag tells the levels that the scene is over.
// Here the flag only means that the scene is over: it stays the story's, and pays for its place like any other. Whether the
// player has the tool is a micro flag in the save, given by a line `<flag> tool <tool> 1`. Who asks for the flag to know whether
// the player has the tool (the moves, the code that equips it, the menus, spoken hints) does so through three methods and the lists
// of the gear menu, and gets that answer; the objects of the levels that ask whether the scene is over get the game's (research/randomizer.md).
// When no object of the levels needs the flag for that (the camera and the magnet of the bust), the flag itself is the thing:
// a `flag:` place then keeps the story from setting it.
//
// The upgrades of a progressive tool work in the same way: the game's flag only says that the upgrade was paid for at its altar, and
// a micro flag says that the player has it. In the game the flag also switches on the upgrade's effect. Here it does not: the mod
// switches on the effects of the upgrades the player has, and again whenever the game has cleared them (a load, a death).
//
// The game's own reward of a place in the seed is never given, whatever goes wrong. What was given is written into the save as
// a micro flag, so it follows the save. When an area loads, every place whose flag is set but whose things were not given is
// paid: that mends a place that could not be recognised, a missing item, or a crash in between, and nothing is given twice.
#include <algorithm>
#include <atomic>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <unordered_map>
#include <unordered_set>
#include <vector>

#include "runtime_cheats.h"  // only its types
#include "sos_ap_hooks.h"

namespace {

using ContainerFlag = void*(SOS_CHEAT_SYSV*)(uint64_t container, void* method);
using PlayerFlags = void*(SOS_CHEAT_SYSV*)(uint64_t player, void* method);
using SetFlag = uint8_t(SOS_CHEAT_SYSV*)(void* flags, void* id, uint64_t player, int change, void* method);

using PawnOf = void*(SOS_CHEAT_SYSV*)(uint64_t controller, const void* method);
// The position is a struct of three floats: x and y together in one register, z in the next.
using Travel = void(SOS_CHEAT_SYSV*)(uint64_t player, void* area, double xy, float z, float to_black, float from_black, uint8_t destroy, void* preset, void* method);
using HasFlag = uint8_t(SOS_CHEAT_SYSV*)(void* flags, void* id, void* method);
using HasMicroFlag = uint8_t(SOS_CHEAT_SYSV*)(void* flags, void* flag, void* category, void* method);
using AddMicroFlag = void(SOS_CHEAT_SYSV*)(void* flags, void* flag, void* category, void* method);
using GiveItem = void(SOS_CHEAT_SYSV*)(void* item, int64_t count, uint64_t player, SosNullableBool hide, const void* method);
using FindChild = void*(SOS_CHEAT_SYSV*)(void* transform, void* name, const void* method);
using FindActive = void*(SOS_CHEAT_SYSV*)(void* path, const void* method);
using SetActive = void(SOS_CHEAT_SYSV*)(void* object, uint8_t active, const void* method);
using SkipScene = void(SOS_CHEAT_SYSV*)(void* scene, const void* method);
using ActiveScene = int32_t(SOS_CHEAT_SYSV*)(const void* method);
using NameOfScene = void*(SOS_CHEAT_SYSV*)(int32_t* scene, const void* method);
using LoadFlag = void*(SOS_CHEAT_SYSV*)(void* flags, void* id, void* method);
using Loadout = void*(SOS_CHEAT_SYSV*)(void* player, const void* method);
using RefreshStats = void(SOS_CHEAT_SYSV*)(void* loadout, uint64_t player, void* flag_data, const void* method);
using Clone = void*(SOS_CHEAT_SYSV*)(void* object, const void* method);
using SetName = void(SOS_CHEAT_SYSV*)(void* object, void* name, const void* method);
using SetInt = void(SOS_CHEAT_SYSV*)(void* object, int value, const void* method);
using PutReference = void(SOS_CHEAT_SYSV*)(uint64_t gear, void* value, const void* method);
using Player1 = void*(SOS_CHEAT_SYSV*)(const void* method);
using GearDatabase = void*(SOS_CHEAT_SYSV*)(void* loadout, const void* method);
using CallOn = void(SOS_CHEAT_SYSV*)(uint64_t self, const void* method);
using GearByFlag = void*(SOS_CHEAT_SYSV*)(void* database, void* flag, const void* method);
using OnUnlock = void(SOS_CHEAT_SYSV*)(void* flag_data, uint64_t player, int change, void* method);
using HasEffect = uint8_t(SOS_CHEAT_SYSV*)(uint64_t target, uint64_t effect, void* method);
using EmitOrbs = void(SOS_CHEAT_SYSV*)(void* from, int type, float amount, const void* method);

// mod/ap_sites.py checks this field, and that orb type 0 is the red one.
constexpr size_t kRoutineContainer = 0x20;
constexpr size_t kNativeObject = 0x10;  // UnityEngine.Object: null once the object is destroyed
constexpr size_t kItemStorage = 0x48;  // ItemDefinition.itemStorageCategory: 0 inventory, 1 wallet
// EventModuleApplicationArgs, and the modules that give something. The generator checks these too.
constexpr size_t kArgsTargets = 0x10, kArgsInstigator = 0x18, kArgsSource = 0x20;
constexpr size_t kModuleThing = 0x10, kAddItemForInstigator = 0x18, kWalletForInstigator = 0x20;
constexpr size_t kArrayLength = 0x18, kArrayFirst = 0x20;
// Il2CppClass of metadata version 31: its name, its namespace, and the class it derives from.
constexpr size_t kClassName = 0x10, kClassNamespace = 0x18, kClassParent = 0x58;
// BooleanEvaluationArgs, and the two conditions that ask for a flag: the flag itself (FlagData) or its name.
constexpr size_t kAskTarget = 0x10, kAskedFlag = 0x18, kAskedNameV2 = 0x20;
constexpr size_t kToolFlag = 0x88;                        // EquipableToolAsset.UnlockFlagId, also checked
constexpr size_t kManaFlag = 0x40, kManaOwner = 0x50;     // WidgetManaBar.ManaBarEnableFlag, ownerObject
constexpr char kWeapon[] = "SubWeapon_";                  // how the flags of the four subweapons begin
constexpr int kStepAt = 1000;                             // see Named
constexpr size_t kMessageInfo = 0x10;  // EventModule_ShowGetNotification.InfoData
constexpr size_t kNativeId = 8;        // the native object's own number, never used twice in a run
// FlagData: the effect that comes with it. FlagUnlockProgressionData: its steps, each with a kind and a flag. The generator checks these.
constexpr size_t kPedestalItem = 0x28, kPedestalAmount = 0x30;
constexpr size_t kFlagEffect = 0x18, kProgressSteps = 0x18, kStepKind = 0x10, kStepFlag = 0x18, kStepCosts = 0x20;
constexpr size_t kCostSize = 0x10, kCostAmount = 8;  // UpgradeCostElement is a struct: the item, then how many
constexpr int kStepIsFree = 1, kPutBack = 2;  // FlagProgStepType.implicitlyUnlocked, FlagChangeType.fromFlagOwnerReset
// VendorMenu, VendorMenuDefinitionData, the two kinds of section, EquipmentRecipe, VendorTradeGroup_Asset, TradeGroupAsset and FlaggedEquipmentData. The
// generator checks these too, but not a List's own fields and AssetReference.m_AssetGUID, which are the first of their classes.
constexpr size_t kShopData = 0x1c0, kSections = 0x18, kSectionList = 0x60, kRecipeGear = 0x20, kTradeAsset = 0x10, kTradeRewards[] = {0x38, 0x48}, kTradeGroups = 0x40, kGroupRewards = 0x10;
constexpr size_t kRewardSize = 0x30, kRewardGear = 0x20;  // TradeReward is a struct: in an array its fields begin 0x10 earlier than in the class
constexpr size_t kTutorials = 0x58;  // GlobalSaveDataV1.disableTutorial, which means the opposite: true shows the cards
constexpr size_t kListItems = 0x10, kListSize = 0x18;
constexpr size_t kGearFlag = 0x18, kGearDescribes = 0x24, kGearInfo = 0x78, kGearName = 0x80, kGearText = 0x90, kGearTexts = 0x98, kGearFlavor = 0xb0, kGearIcon = 0xf8, kGearPicture = 0x118;
constexpr size_t kEntryMenu = 0x20, kEntryFlag = 0x40;  // VendorMenuVendorOptionRemover
constexpr size_t kItemIcon = 0x60, kGuid = 0x10;
constexpr int kKeepLoaded = 32;               // HideFlags.DontUnloadUnusedAsset
constexpr char kShopPlace[] = "Shop_", kPaidFlag[] = "FlagData_Spear", kPlainGear[] = "unlock_charm_01";  // a flag that everybody has; a charm: gear without skills and pictures of its own
constexpr int kUnlockedFlag = -0x58;          // where FlagData.OnUnlock keeps `this` in its frame, also checked
constexpr size_t kToggleFlag = 0x20;   // ToggleByUnlockCheck.flagToCheck
constexpr size_t kCountedFlags = 0x18, kCountedNumber = 0x20, kCountedHow = 0x24;  // BooleanEvaluator_FlagsCheck
constexpr size_t kSceneOfClip = 0x28, kSceneFade = 0x34, kSceneSkipped = 0x40, kSceneEnded = 0x41;  // CutsceneSkipClipBehaviour, CutsceneSkipHandler, also checked
constexpr size_t kHoldFrames = 0x18, kRingSeconds = 0x50;  // CutsceneSkipSettings, WidgetSkipCutsceneIndicator, also checked
constexpr int32_t kSkipFrames = 60;                         // the game's own numbers are 180 and 3 seconds
constexpr float kSkipSeconds = 1.0f;
constexpr uint64_t kPullLook = 100, kPullWait = 400, kPullAgain = 5000;  // ms, see PullIn
constexpr float kBlink = 0.2f;   // seconds, for the scenes that the mod ends: a short dark moment hides how Kratos jumps to his last pose
constexpr uint64_t kLongFrame = 100;  // milliseconds; the time in which the game stood still does not count for a scene
constexpr size_t kUseBy = 0x10;        // InteractArgs.interactor
constexpr uint64_t kPreventUse = 2;    // InteractPermitState.allowTargetPreventInteract
constexpr float kSameSpot = 1.0f, kNextTo = 3.0f, kStayRoom = 9.0f;
constexpr uint64_t kTellAgain = 30000;
constexpr float kFarthest = 60.0f;  // world units; a screen is about 15 wide
// EffectComponent_PreventCharacterFeatures: whether it blocks fast travel, and why. 5 to 7 are Sparta, the Foundry and the storm.
constexpr size_t kPreventTravel = 0x18, kPreventReason = 0x1c;
constexpr int kInSparta = 5, kInStorm = 7;
constexpr char kGiven[] = "sos_ap_given", kSeedOf[] = "sos_ap_seed", kOwned[] = "sos_ap_owned", kSeen[] = "SeenTutorials", kBegun[] = "begun";  // micro flag categories in the save
constexpr uint64_t kSceneGoesOn = 500, kJustNow = 3000, kWait = 10000, kAgain = 5000, kAskAgain = 200, kNewWorld = 10000;  // milliseconds
constexpr uint64_t kFirstPay = 5000, kNextPay = 1200;  // what a new game pays by itself: after the way to Sparta, and one after the other
constexpr int kMaxCount = 1000000;
constexpr char kStart[] = "start";
constexpr char kPart[] = "sos_ap_part";  // the category of the small marks for the parts of a `combine` line
constexpr int kAsLoaded = 1;         // FlagChangeType, as when a save is loaded
constexpr float kBeginFade = 0.1f;   // seconds
constexpr char kBloodOrbs[] = "loot_orb_red";

enum class Kind { kItem, kFlag, kTool };

struct Gift {
    Kind kind;
    std::string id;
    int count;
};

// Whether the player has a tool or an upgrade, as it was read from the save last.
struct Owned {
    struct {
        void* flags = nullptr;        // the save that `state` is about
        uint64_t ms = 0;              // when it was read
        int state = -1;               // 1 owned, 0 not, -1 not a save of the randomizer
    } known[2];                       // two: Deimos has flags of his own, and the game asks for both of them all the time
    int told = -2;                    // the last state in the log
};

struct Tool : Owned {
    std::string flag, message, card, name;  // the story's flag, the assets of its "you got it" messages, its tutorials (both with | between), its English name
    struct Step : Owned { std::string flag, card, text; };
    std::vector<Step> steps;                // its upgrades, in the order in which the player finds them
    struct {
        void* flags = nullptr;        // the save it belongs to
        uint64_t object = 0, type = 0, native = 0;
        uint32_t number = 0;
    } meter[2];                       // what the screen shows for this tool, and hides while the player does not have it
};

struct Vector3 {
    float x, y, z;
};

struct Place {
    std::string key;   // as in the seed file
    std::string flag;  // empty: it keeps its own reward
    bool only;         // the only place with this reward, so its position does not matter
    bool set;          // known by its flag, which the story sets right before it gives the reward
    bool passes;       // the flag of a `set:` place, which is set as usual
    float x, y;
};

struct Lock {
    std::string flag, text;
    float x, y;
    uint64_t told;                      // when the player was last told why
    struct {
        void* flags = nullptr;          // as in Tool: Kratos and Deimos
        uint64_t ms = 0;
        bool closed = false;
    } known[2];
};

struct Stay {
    std::string flag, since, text;
    float x, y;
    uint64_t told;
};

struct Skip {
    std::string object;
    float x, y;
    int after;  // milliseconds
};

using ObjectName = void*(SOS_CHEAT_SYSV*)(void* object, const void* method);
using ObjectTransform = void*(SOS_CHEAT_SYSV*)(void* game_object, const void* method);
using Position = Vector3(SOS_CHEAT_SYSV*)(void* transform, const void* method);

struct {
    const uint8_t* image;
    SosCheatRange routine, module, level_check, altar_check, can_use, use, offers[7];
    ContainerFlag container_flag;
    PlayerFlags player_flags;
    SetFlag set_flag;
    HasFlag has_flag;
    LoadFlag load_flag;
    OnUnlock on_unlock;
    Loadout loadout;
    RefreshStats refresh_stats;
    Clone clone;
    SetName set_name;
    SetInt set_hide_flags;
    PutReference put_reference;
    Player1 player1;
    Player1 global_save;  // the settings, null before they are loaded
    GearDatabase gear_database;
    GearByFlag gear_by_flag;
    CallOn entry_bought, shop_card_closed, shop_reset_list;
    HasEffect has_effect;
    GiveItem give_item;
    EmitOrbs emit_orbs;
    SetActive set_active;
    SkipScene skip_scene;
    ActiveScene active_scene;
    NameOfScene scene_name;
    FindChild find_child;
    FindChild find_part;
    SetActive enable_part;
    FindActive find_active;
    decltype(SosCheatBindings::get_game_object) game_object;
    decltype(SosCheatBindings::string_new) string_new;
    decltype(SosCheatBindings::try_get_wallet) wallet;
    decltype(SosCheatBindings::item_by_id) item_by_id;
    decltype(SosCheatBindings::wallet_add) wallet_add;
    HasMicroFlag has_micro;
    AddMicroFlag add_micro;
    std::string name;                                         // of the seed
    std::unordered_map<std::string, std::vector<Gift>> seed;  // by flag; only read once the hooks are live
    std::unordered_map<std::string, std::vector<Place>> places;  // by "table:<name>", "item:<name>" or "add:<name>"
    std::unordered_set<std::string> keep;                     // chests that keep their own reward
    std::vector<Gift> start;
    std::vector<Tool> tools;
    struct Named { std::string card, name; };
    struct With { std::string owner, flag; };
    std::vector<With> open;                                   // scenes that close a room, and the flag that opens it
    struct Chain { std::string id, text; std::vector<std::string> members; };
    std::vector<Chain> chains;                                // progressive things made of tools and upgrades
    std::vector<With> with;                                   // flags of the game that come with a tool or an upgrade
    std::unordered_map<std::string, Named> names;             // flags that are a thing: their tutorial and English name
    std::vector<Lock> locks;
    std::vector<Stay> stays;
    struct Ignore { std::string object, flag, until, needs; };
    struct Show { std::string object, flag, parent, child, until; };
    struct Altar { std::string flag; float x, y; };
    bool skips;                                               // the player can skip story scenes with the game's button
    std::vector<Skip> skip_later;                             // and these end by themselves after a while
    struct Pull { std::string area, flag; float box[4], x, y; };
    std::vector<Pull> pulls;                                  // parts of an area from where the player is taken into a boss fight
    std::vector<Altar> altars;                                // containers of the levels that have no flag of their own
    std::vector<Show> shows;                                  // what lies ready in a level, but only a skipped scene would switch on
    std::vector<std::string> begins;                          // places that a new game pays by itself, in this order
    std::unordered_map<std::string, std::string> marks;       // places that a small mark of the save pays: "<category>/<name>", place
    PawnOf pawn;
    std::vector<std::string> seen;                            // tutorial cards that a new game does not show any more
    struct Hide { std::string object, flag, until, child; };
    std::unordered_map<std::string, std::unordered_set<std::string>> pretends;  // object, flags: hears that these are set
    struct Leave { std::string object, flag, place; };
    std::vector<Leave> leaves;                                // the same, but only after a place is done and the area is loaded again
    // A slot of a shop: its place, the item whose icon it shows, its name and text, and what the mod made for the screen: the gear and its flag.
    struct Shop { std::string place, icon, name, text; uint64_t gear = 0, unpaid = 0; };
    std::unordered_map<std::string, Shop> shops;              // by the flag of the gear that the slot sells in the normal game
    struct Price { std::string item; int amount; };
    std::unordered_map<std::string, Price> prices;            // what an upgrade costs in this seed, by its flag
    std::unordered_map<std::string, int> limits;              // the most a pedestal asks for, by item
    struct Combine { std::string flag, item; std::vector<std::string> parts; };
    std::vector<Combine> combines;                            // things that several others make together
    float orbs = 1;                                           // how many times its value a Blood Orb is worth
    std::vector<Hide> hides;                                  // people of the story that a new game has no use for
    std::unordered_set<std::string> blocked;                  // flags that the game never sets
    std::vector<Ignore> ignores;                              // objects of the levels that must not hear of a flag yet
    std::vector<std::string> story;                           // what a new game starts with
    std::string begin;                                        // and in which area
    float begin_x, begin_y;
    bool giving;                                              // the flag that is being set now comes from us
    bool applying;                                            // the effect that is being switched on now comes from us
    bool quiet;                                               // no cards at all, see sos_ap_swap_quiet
    ObjectName object_name;
    Travel travel;
    ObjectTransform object_transform, component_transform;
    Position position;
    decltype(SosCheatBindings::is_player) is_player;
} g;

// The chest-opening coroutine that ran last. Only used while that same call is still on the stack below the reward.
std::atomic<uint64_t> g_routine{0};
// The module and the arguments of the EventModule_GrantReward that ran last, for the reward table it is about to use.
std::atomic<uint64_t> g_module{0}, g_args{0};

// The game thread writes all of this; only `until` is shared with the log's writer thread.
struct Recent {
    std::string flag;
    uint64_t ms = 0;
};
Recent g_recent[32];  // flags of the seed that were set lately
size_t g_recent_next = 0;
// A reward whose place is not clear yet: the flag that the game sets next to it will tell.
struct Waiting {
    std::atomic<uint64_t> until{0};  // 0: free
    char id[160] = "";
    std::vector<std::string> flags;
};
Waiting g_waiting[4];
// Which tool a FlagData object stands for, so that its name is only asked for once. The number tells a new object at an old address.
struct Asked {
    uint64_t object = 0;
    uint64_t native = 0;
    uint32_t number = 0;
    int tool = -1;
};
Asked g_asked[256];
// Which lock an object of the level has, in the same way.
Asked g_usable[256];
// Whether an `ignore` line is about this FlagData, in the same way.
Asked g_ignored[256];
// Which tool the upgrades of a FlagUnlockProgressionData belong to, in the same way.
Asked g_progress[64];
// The scene that is playing, and for how long its part that may be skipped has.
struct {
    uint64_t object = 0;
    uint32_t number = 0;
    uint64_t last = 0, played = 0, after = 0;
} g_scene;
uint64_t g_new_world = 0;                    // when a new game got its story, 0 if not in this run
uint64_t g_pay_next = 0;                     // when the next of those places of a new game is paid, 0: nothing left to do
uint64_t g_pull_looked, g_pull_since, g_pulled;  // when the player was last looked for there, came in, and was last taken away
std::vector<uint64_t> g_entries;             // the entries of the shop list on the screen; the game says when one goes
std::vector<std::string> g_marked;           // places whose mark was just set; the next frame pays them
uint64_t g_checked = 0;                      // when the save was last compared with the seed
std::unordered_set<std::string> g_reported;  // one message for each problem in a run

uint64_t Now() {
    return uint64_t(std::chrono::duration_cast<std::chrono::milliseconds>(std::chrono::steady_clock::now().time_since_epoch()).count());
}

void Report(const std::string& what, const char* text) {
    if (g_reported.insert(what + text).second) sos_ap_log_problem(text, what.c_str());
}

bool Inside(uint64_t address, const SosCheatRange& range) {
    const uint64_t at = address - reinterpret_cast<uintptr_t>(g.image);
    return at > range.begin && at < range.end;
}

// No trophies in a randomizer: the method does not run.
SOS_CHEAT_SYSV int Trophy(SosCheatContext* context, SosCheatVector*) {
    sos_ap_log_note("TROPHY_SKIPPED", "", "", int(uint32_t(context->rsi)));
    return 1;
}

SOS_CHEAT_SYSV int ChestRoutine(SosCheatContext* context, SosCheatVector*) {
    g_routine.store(context->rdi, std::memory_order_relaxed);
    return 0;
}

// Whether this is one of the names of a list with | between.
bool Among(const std::string& names, const char* one) { return ("|" + names + "|").find(std::string("|") + one + "|") != std::string::npos; }

int ToolNamed(const char* flag) {
    for (size_t i = 0; i < g.tools.size(); ++i) {
        if (g.tools[i].flag == flag) return int(i);
    }
    return -1;
}

// The number of a tool or an upgrade: a tool's place in g.tools, plus kStepAt for its first upgrade, twice that for the second.
int Named(const char* flag) {
    const int tool = ToolNamed(flag);
    for (size_t i = 0; tool < 0 && i < g.tools.size(); ++i) {
        for (size_t n = 0; n < g.tools[i].steps.size(); ++n) {
            if (g.tools[i].steps[n].flag == flag) return int(i) + kStepAt * int(n + 1);
        }
    }
    return tool;
}

// The game only shows a tool's meter when its flag is set, which is not how the player gets it here. The object was noted some
// time ago: it must still be a living object of the same class, with the same native object, before it is touched.
void ShowMeter(void* flags, const Tool& tool) {
    for (const auto& meter : tool.meter) {
        if (meter.flags != flags || !meter.object || sos_ap_read<uint64_t>(meter.object) != meter.type ||
            sos_ap_read<uint64_t>(meter.object + kNativeObject) != meter.native || sos_ap_read<uint32_t>(meter.native + kNativeId) != meter.number) continue;
        g.set_active(reinterpret_cast<void*>(uintptr_t(meter.object)), 1, nullptr);
    }
}

bool Alive(uint64_t object) { return object && sos_ap_read<uint64_t>(object + kNativeObject); }

bool HasStep(void* flags, const Tool::Step& step, void* owned) {
    void* id = g.string_new(step.flag.c_str());
    return id && owned && g.has_micro(flags, id, owned, nullptr);
}

void SetOwnFlag(void* flags, void* id, uint64_t player, const std::string& flag) {
    g.giving = true;
    g.set_flag(flags, id, player, 0, nullptr);
    g.giving = false;
    if (const auto name = g.names.find(flag); name != g.names.end()) sos_ap_log_message(("You found: " + name->second.name).c_str());
}

// The flags of the game that come with a tool or an upgrade which the player has.
void SetWith(uint64_t player, void* flags, const std::string& owner) {
    for (const auto& one : g.with) {
        void* id = one.owner == owner ? g.string_new(one.flag.c_str()) : nullptr;
        if (id && !g.has_flag(flags, id, nullptr)) SetOwnFlag(flags, id, player, one.flag);
    }
}

// Switches on the effects of the upgrades that the player has. They add up, so one that is on already is left alone. The levels of
// health, magic and spirit share one effect, which is then on once for each level. The game clears all of them together: when it is on, only
// the level that was just found (`fresh`) is missing.
void ApplySteps(uint64_t player, void* flags, const Tool::Step* fresh = nullptr) {
    for (const Tool& tool : g.tools) {
        void* owned = tool.steps.empty() ? nullptr : g.string_new(kOwned);
        std::vector<uint64_t> mine;  // effects that were off when this began
        for (const Tool::Step& step : tool.steps) {
            if (!HasStep(flags, step, owned)) break;
            SetWith(player, flags, step.flag);
            const auto data = reinterpret_cast<uintptr_t>(g.load_flag(flags, g.string_new(step.flag.c_str()), nullptr));
            if (!Alive(data)) {
                Report(step.flag, "the game does not know this upgrade");
                continue;
            }
            const uint64_t effect = sos_ap_read<uint64_t>(data + kFlagEffect);
            if (!Alive(effect)) continue;  // some have none: the moves ask for the upgrade itself
            const bool on = g.has_effect(player, effect, nullptr), ours = std::count(mine.begin(), mine.end(), effect) != 0;
            if (on && !ours && &step != fresh) continue;
            if (!on) mine.push_back(effect);
            g.applying = true;
            g.on_unlock(reinterpret_cast<void*>(data), player, kPutBack, nullptr);
            g.applying = false;
            sos_ap_log_note("UPGRADE_ON", step.flag.c_str(), "", g.has_effect(player, effect, nullptr));
        }
    }
}

void GiveStep(uint64_t player, void* flags, Tool& tool, const Tool::Step& step, void* category) {
    g.add_micro(flags, g.string_new(step.flag.c_str()), category, nullptr);
    for (Tool::Step& each : tool.steps) {
        for (auto& known : each.known) known.ms = 0;
    }
    ApplySteps(player, flags, &step);
    // The Dory and the Aspis have no effect: what they do is worked out again from their level, as when the game sets such a flag.
    void* loadout = g.loadout(reinterpret_cast<void*>(uintptr_t(player)), nullptr);
    if (void* data = loadout ? g.load_flag(flags, g.string_new(step.flag.c_str()), nullptr) : nullptr; Alive(uint64_t(data))) g.refresh_stats(loadout, player, data, nullptr);
    sos_ap_log_note("UPGRADE", tool.flag.c_str(), step.flag.c_str(), 1);
    sos_ap_log_message(("You found: " + step.text).c_str());
}

const auto* ChainNamed(const std::string& id) {
    const auto found = std::find_if(g.chains.begin(), g.chains.end(), [&](const auto& chain) { return chain.id == id; });
    return found == g.chains.end() ? nullptr : &*found;
}

void GiveTool(uint64_t player, void* flags, void* id, const std::string& flag) {
    void* category = g.string_new(kOwned);
    if (const auto* chain = ChainNamed(flag); chain && category) {
        for (const std::string& member : chain->members) {
            void* mine = g.string_new(member.c_str());
            if (!mine || g.has_micro(flags, mine, category, nullptr)) continue;
            const int named = Named(member.c_str());
            if (named < kStepAt) return GiveTool(player, flags, mine, member);
            Tool& tool = g.tools[size_t(named % kStepAt)];
            return GiveStep(player, flags, tool, tool.steps[size_t(named / kStepAt - 1)], category);
        }
        return sos_ap_log_message(("You found: " + chain->text + ", but you have all of it").c_str());
    }
    const int index = ToolNamed(flag.c_str());
    if (!category || index < 0) return;
    Tool& tool = g.tools[size_t(index)];
    if (!tool.steps.empty() && g.has_micro(flags, id, category, nullptr)) {
        for (const Tool::Step& step : tool.steps) {
            if (!HasStep(flags, step, category)) return GiveStep(player, flags, tool, step, category);
        }
        return sos_ap_log_message(("You found: " + tool.name + ", but you have all of it").c_str());
    }
    g.add_micro(flags, id, category, nullptr);
    for (auto& known : tool.known) known.ms = 0;
    ShowMeter(flags, tool);
    SetWith(player, flags, flag);
    sos_ap_log_message(("You found: " + tool.name).c_str());
    // The game shows a tutorial card when its "seen" flag is added, one after the other.
    for (size_t at = tool.card == "-" ? tool.card.size() + 1 : 0, end; at <= tool.card.size(); at = end + 1) {  // "-": it has none
        end = std::min(tool.card.find('|', at), tool.card.size());
        void *card = g.string_new(tool.card.substr(at, end - at).c_str()), *seen = g.string_new(kSeen);
        if (card && seen) g.add_micro(flags, card, seen, nullptr);
    }
}

// Gives everything or, when something is missing, nothing: null, or what is missing. Blood Orbs fly out of the chest; their
// item is still looked up first, and if the chest has no object they go straight to the wallet. `container` can also be another
// component that gives something, or 0.
void HandItem(uint64_t player, void* wallet, void* thing, int count) {
    if (sos_ap_read<int32_t>(reinterpret_cast<uintptr_t>(thing) + kItemStorage) == 0) g.give_item(thing, count, player, SosNullableBool{0, 0}, nullptr);
    else g.wallet_add(wallet, thing, count, SosNullableBool{0, 0}, nullptr);
}

// The parts of something, such as the Shattered Tablets: which of them the player was given is marked in the save, because the last one takes them all away.
// `now`: a flag that is being set at this moment.
void CombineParts(uint64_t player, void* flags, void* wallet, const std::vector<Gift>& gifts, const char* now = "") {
    void* category = g.combines.empty() ? nullptr : g.string_new(kPart);
    if (!category) return;
    for (const auto& one : g.combines) {
        bool all = true;
        for (const std::string& part : one.parts) {
            const bool deed = part.starts_with("flag:");
            void* id = g.string_new(part.c_str() + (deed ? 5 : 0));
            if (!id) return;
            if (deed) {
                all = (part.substr(5) == now || g.has_flag(flags, id, nullptr)) && all;
                continue;
            }
            if (std::any_of(gifts.begin(), gifts.end(), [&](const Gift& gift) { return gift.id == part; })) {
                g.add_micro(flags, id, category, nullptr);
            }
            all = g.has_micro(flags, id, category, nullptr) && all;
        }
        void* flag = all ? g.string_new(one.flag.c_str()) : nullptr;
        if (!flag || g.has_flag(flags, flag, nullptr)) continue;
        if (one.item == "-") {
            SetOwnFlag(flags, flag, player, one.flag);
            sos_ap_log_note("COMBINED", one.flag.c_str(), "", 1);
            continue;
        }
        void *name = g.string_new(one.item.c_str()), *item = name ? g.item_by_id(name, nullptr) : nullptr;
        if (!Alive(uint64_t(item))) {
            Report(one.item, "what the parts make together could not be given");
            continue;
        }
        SetOwnFlag(flags, flag, player, one.flag);
        HandItem(player, wallet, item, 1);
        sos_ap_log_note("COMBINED", one.flag.c_str(), one.item.c_str(), 1);
    }
}

const char* Give(uint64_t player, uint64_t container, const std::vector<Gift>& gifts) {
    void* chest = container ? g.game_object(reinterpret_cast<void*>(uintptr_t(container)), nullptr) : nullptr;
    if (chest && !sos_ap_read<uint64_t>(reinterpret_cast<uintptr_t>(chest) + kNativeObject)) chest = nullptr;
    void* object = reinterpret_cast<void*>(uintptr_t(player));
    void* flags = g.player_flags(player, nullptr);
    void* wallet = g.wallet(object, nullptr);
    if (!flags) return "no flags";
    void* things[16];
    if (gifts.size() > std::size(things)) return "too many things";
    for (size_t i = 0; i < gifts.size(); ++i) {
        const bool item = gifts[i].kind == Kind::kItem;
        if (item && !wallet) return "no wallet";
        things[i] = g.string_new(gifts[i].id.c_str());
        if (things[i] && item) {
            things[i] = g.item_by_id(things[i], nullptr);
            if (things[i] && !sos_ap_read<uint64_t>(reinterpret_cast<uintptr_t>(things[i]) + kNativeObject)) things[i] = nullptr;
        }
        if (!things[i]) return gifts[i].id.c_str();
    }
    for (size_t i = 0; i < gifts.size(); ++i) {
        if (gifts[i].kind == Kind::kFlag) SetOwnFlag(flags, things[i], player, gifts[i].id);
        else if (gifts[i].kind == Kind::kTool) GiveTool(player, flags, things[i], gifts[i].id);
        else if (chest && gifts[i].id == kBloodOrbs) g.emit_orbs(chest, 0, float(gifts[i].count), nullptr);  // OrbValue multiplies them when they arrive
        else HandItem(player, wallet, things[i], gifts[i].id == kBloodOrbs ? int(std::lround(gifts[i].count * g.orbs)) : gifts[i].count);
    }
    CombineParts(player, flags, wallet, gifts);
    return nullptr;
}

// Whether a C# object is a component of the scene, so that it has a position.
bool IsComponent(uint64_t object) {
    uint64_t type = object ? sos_ap_read<uint64_t>(object) : 0;
    for (int steps = 0; type && steps < 16; ++steps, type = sos_ap_read<uint64_t>(type + kClassParent)) {
        const auto* name = sos_ap_read<const char*>(type + kClassName);
        const auto* space = sos_ap_read<const char*>(type + kClassNamespace);
        if (name && space && !std::strcmp(name, "Component") && !std::strcmp(space, "UnityEngine")) return true;
    }
    return false;
}

bool Given(void* flags, const std::string& flag, void* category) {
    void* id = g.string_new(flag.c_str());
    return id && category && g.has_micro(flags, id, category, nullptr);
}

// Writes a reference to a C# object into another one, the way the game does it, so that its garbage collector hears of it: through a setter of the
// game that writes to a fixed distance from the object it is given.
void Put(uint64_t field, void* value) { g.put_reference(field - kGearInfo, value, nullptr); }

bool IsA(uint64_t object, const char* wanted) {
    const uint64_t type = object ? sos_ap_read<uint64_t>(object) : 0;
    const auto* name = type ? sos_ap_read<const char*>(type + kClassName) : nullptr;
    return name && !std::strcmp(name, wanted);
}

std::string NameOf(uint64_t object) {
    char name[160] = "";
    if (Alive(object)) sos_ap_copy_string(reinterpret_cast<uintptr_t>(g.object_name(reinterpret_cast<void*>(uintptr_t(object)), nullptr)), name, sizeof(name));
    return name;
}

// A copy of an asset of the game that stays loaded, with another name. Assets are told apart by their names.
uint64_t Copy(uint64_t asset, const std::string& name) {
    void *copy = Alive(asset) ? g.clone(reinterpret_cast<void*>(uintptr_t(asset)), nullptr) : nullptr, *text = g.string_new(name.c_str());
    if (!Alive(uint64_t(copy)) || !text) return 0;
    g.set_name(copy, text, nullptr);
    g.set_hide_flags(copy, kKeepLoaded, nullptr);
    return uint64_t(copy);
}

// What a slot shows: a copy of the gear that the seed sells there, or a copy of a charm with another name, text and icon. Its flag is one of ours,
// named like the place, so the game thinks that the player does not have it yet, whatever he has found elsewhere.
bool MakeGear(uint64_t player, void* flags, decltype(g.shops)::mapped_type& shop, uint64_t original) {
    void* loadout = g.loadout(reinterpret_cast<void*>(uintptr_t(player)), nullptr);
    void* database = loadout ? g.gear_database(loadout, nullptr) : nullptr;
    const auto gear_of = [&](const std::string& flag) {
        void* data = Alive(uint64_t(database)) ? g.load_flag(flags, g.string_new(flag.c_str()), nullptr) : nullptr;
        return Alive(uint64_t(data)) ? reinterpret_cast<uintptr_t>(g.gear_by_flag(database, data, nullptr)) : 0;
    };
    const std::vector<Gift>& gifts = g.seed[shop.place];
    const bool gear = gifts.size() == 1 && gifts[0].kind == Kind::kFlag && shop.name == "-";
    uint64_t base = gear_of(gear ? gifts[0].id : kPlainGear);
    if (!Alive(base)) {
        Report(shop.place, "the shop does not know what it sells here");
        base = original;
    }
    shop.unpaid = Copy(sos_ap_read<uint64_t>(original + kGearFlag), shop.place);
    shop.gear = Copy(base, gear ? NameOf(base) : "sos_ap_" + shop.place);
    if (!shop.unpaid || !shop.gear) return false;
    if (gear) return true;
    void* item = g.item_by_id(g.string_new(shop.icon.c_str()), nullptr);
    void *name = g.string_new(shop.name.c_str()), *text = g.string_new(shop.text.c_str()), *none = g.string_new("");
    if (name) Put(shop.gear + kGearName, name);
    if (text) Put(shop.gear + kGearText, text);
    // The charm's own texts by level come first in the game. The list was copied with the gear, so it is only ours: emptied.
    if (const uint64_t texts = sos_ap_read<uint64_t>(shop.gear + kGearTexts)) *reinterpret_cast<int32_t*>(uintptr_t(texts + kListSize)) = 0;
    if (none) Put(shop.gear + kGearFlavor, none);
    *reinterpret_cast<int32_t*>(uintptr_t(shop.gear + kGearDescribes)) = 0;  // one text for all levels
    if (const uint64_t icon = Alive(uint64_t(item)) ? sos_ap_read<uint64_t>(uint64_t(item) + kItemIcon) : 0; Alive(icon)) Put(shop.gear + kGearIcon, reinterpret_cast<void*>(uintptr_t(icon)));
    // The big picture of the charm, by the 32 letters of its address: none.
    const uint64_t picture = sos_ap_read<uint64_t>(shop.gear + kGearPicture), guid = picture ? sos_ap_read<uint64_t>(picture + kGuid) : 0;
    if (none && guid && sos_ap_read<int32_t>(guid + 0x10) == 32) Put(picture + kGuid, none);
    return true;
}

// Paid for: the slot is of the flag that everybody has, and the shop leaves out what the player has.
void ShopPaid(void* flags, const decltype(g.shops)::mapped_type& shop, bool paid) {
    void* flag = paid ? g.load_flag(flags, g.string_new(kPaidFlag), nullptr) : reinterpret_cast<void*>(uintptr_t(shop.unpaid));
    if (Alive(shop.gear) && Alive(uint64_t(flag)) && sos_ap_read<uint64_t>(shop.gear + kGearFlag) != uint64_t(flag)) Put(shop.gear + kGearFlag, flag);
}

void ShopSlot(uint64_t player, void* flags, uint64_t field) {
    const uint64_t gear = sos_ap_read<uint64_t>(field);
    if (!Alive(gear)) return;
    auto shop = std::find_if(g.shops.begin(), g.shops.end(), [&](const auto& one) { return one.second.gear == gear; });
    if (shop == g.shops.end()) shop = g.shops.find(NameOf(sos_ap_read<uint64_t>(gear + kGearFlag)));
    if (shop == g.shops.end()) return;
    if ((!Alive(shop->second.gear) || !Alive(shop->second.unpaid)) && !MakeGear(player, flags, shop->second, gear)) return Report(shop->second.place, "the shop cannot show what it sells here");
    ShopPaid(flags, shop->second, Given(flags, shop->second.place, g.string_new(kGiven)));
    if (gear == shop->second.gear) return;
    Put(field, reinterpret_cast<void*>(uintptr_t(shop->second.gear)));
    sos_ap_log_note("SHOP_SLOT", shop->second.place.c_str(), g.seed[shop->second.place].front().id.c_str(), g.seed[shop->second.place].front().count);
}

// VendorMenu.OnBeforeOpen(this) and VendorMenu.UpdateDisplays(this): a shop is about to be shown. Every slot that is a place of the seed gets a piece of
// gear of ours, for its name, text and icon; the price stays. Buying it sets its flag, which the `flag:` key of the place catches.
SOS_CHEAT_SYSV int ShopFront(SosCheatContext* context, SosCheatVector*) {
    const uint64_t data = g.shops.empty() || !Alive(context->rdi) ? 0 : sos_ap_read<uint64_t>(context->rdi + kShopData);
    if (!Alive(data)) return 0;
    const uint64_t player = reinterpret_cast<uintptr_t>(g.player1(nullptr)), sections = sos_ap_read<uint64_t>(data + kSections);
    void* flags = Alive(player) ? g.player_flags(player, nullptr) : nullptr;
    if (!flags || !sections) return 0;
    const auto each = [](uint64_t array, uint64_t count, size_t size, const auto& run) {
        for (uint64_t i = 0; array && i < std::min({count, sos_ap_read<uint64_t>(array + kArrayLength), uint64_t(256)}); ++i) run(array + kArrayFirst + size * i);
    };
    each(sections, 256, 8, [&](uint64_t at) {
        const uint64_t section = sos_ap_read<uint64_t>(at), list = section ? sos_ap_read<uint64_t>(section + kSectionList) : 0;
        if (IsA(section, "VendorMenuSection_CraftEquipment") && list) {
            each(sos_ap_read<uint64_t>(list + kListItems), uint64_t(sos_ap_read<int32_t>(list + kListSize)), 8, [&](uint64_t one) {
                if (const uint64_t recipe = sos_ap_read<uint64_t>(one); Alive(recipe)) ShopSlot(player, flags, recipe + kRecipeGear);
            });
        } else if (IsA(section, "VendorMenuSection_Trade")) {
            each(list, 256, 8, [&](uint64_t one) {
                const uint64_t group = sos_ap_read<uint64_t>(one), asset = IsA(group, "VendorTradeGroup_Asset") ? sos_ap_read<uint64_t>(group + kTradeAsset) : 0;
                if (!Alive(asset)) return;
                const auto rewards = [&](uint64_t array) { each(array, 256, kRewardSize, [&](uint64_t reward) { ShopSlot(player, flags, reward + kRewardGear); }); };
                for (const size_t field : kTradeRewards) rewards(sos_ap_read<uint64_t>(asset + field));
                each(sos_ap_read<uint64_t>(asset + kTradeGroups), 256, 8, [&](uint64_t several) {
                    if (const uint64_t those = sos_ap_read<uint64_t>(several)) rewards(sos_ap_read<uint64_t>(those + kGroupRewards));
                });
            });
        }
    });
    return 0;
}

// VendorMenuVendorOptionRemover.OnEnable(this) and OnDisable(this): an entry of a shop's list is there, or goes.
SOS_CHEAT_SYSV int ShopEntry(SosCheatContext* context, SosCheatVector*) {
    if (!g.shops.empty() && std::find(g_entries.begin(), g_entries.end(), context->rdi) == g_entries.end()) g_entries.push_back(context->rdi);
    return 0;
}

SOS_CHEAT_SYSV int ShopEntryGone(SosCheatContext* context, SosCheatVector*) {
    std::erase(g_entries, context->rdi);
    return 0;
}

// The game takes a bought entry off the list when it hears of its flag, but it only tells of flags that it knows, and those of our slots are not. So we
// do what it would have done. It then waits for the card about new gear to be closed; without such a card, that is now.
void TakeOffList(const decltype(g.shops)::mapped_type& shop) {
    const auto entries = g_entries;  // the call below changes the list
    for (const uint64_t entry : entries) {
        if (!Alive(entry) || !shop.unpaid || sos_ap_read<uint64_t>(entry + kEntryFlag) != shop.unpaid) continue;
        const uint64_t menu = sos_ap_read<uint64_t>(entry + kEntryMenu);
        g.entry_bought(entry, nullptr);
        if (shop.name != "-" && Alive(menu)) {
            g.shop_card_closed(menu, nullptr);
            g.shop_reset_list(menu, nullptr);  // or "up" on the next entry still leads to the one that is gone
        }
        sos_ap_log_note("SHOP_SOLD", shop.place.c_str(), "", 0);
    }
}

// Gives the things of a chest or place, once for each save. What fails is reported and tried again when the next area loads.
void Pay(uint64_t player, uint64_t container, const std::string& flag, const char* note) {
    const auto found = g.seed.find(flag);
    void* flags = found == g.seed.end() ? nullptr : g.player_flags(player, nullptr);
    if (!flags) return Report(flag, "no player to give this place's things to");
    if (Given(flags, flag, g.string_new(kGiven))) return sos_ap_log_note("GIVEN_BEFORE", flag.c_str(), "", 0);
    if (const char* failed = Give(player, container, found->second)) {
        sos_ap_log_note("SWAP_FAILED", flag.c_str(), failed, 0);
        return Report(flag + " (" + failed + ")", "this place's things could not be given");
    }
    void *id = g.string_new(flag.c_str()), *category = g.string_new(kGiven);
    if (id && category) g.add_micro(flags, id, category, nullptr);
    if (flag.starts_with(kShopPlace)) {
        if (const auto shop = g.shops.find(flag.substr(std::strlen(kShopPlace))); shop != g.shops.end()) {
            TakeOffList(shop->second);
            ShopPaid(flags, shop->second, true);
        }
    }
    for (const Gift& gift : found->second) sos_ap_log_note(note, flag.c_str(), gift.id.c_str(), gift.count);
    sos_ap_save_changed();
}

// The place whose flag was set last, just now; or null.
const Place* LastSet(const std::vector<Place>& places) {
    const uint64_t now = Now();
    for (size_t back = 1; back <= std::size(g_recent); ++back) {
        const Recent& recent = g_recent[(g_recent_next + std::size(g_recent) - back) % std::size(g_recent)];
        if (!recent.ms || now - recent.ms >= kJustNow) return nullptr;
        for (const Place& place : places) {
            if (place.flag == recent.flag) return &place;
        }
    }
    return nullptr;
}

bool SetLately(const std::string& flag, uint64_t within) {
    const uint64_t now = Now();
    for (const Recent& recent : g_recent) {
        if (recent.ms && now - recent.ms < within && recent.flag == flag) return true;
    }
    return false;
}

// The nearest place, if it is clear which one is meant: no farther than kFarthest, and the next one three times as far.
const Place* Nearest(const std::vector<Place>& places, const Vector3& at) {
    const Place* best = nullptr;
    float first = 1e9f, second = 1e9f;
    for (const Place& place : places) {
        const float far = std::hypot(place.x - at.x, place.y - at.y);
        if (far < first) {
            second = first;
            first = far;
            best = &place;
        } else {
            second = std::min(second, far);
        }
    }
    return first <= kFarthest && second > 3 * first + 0.3f ? best : nullptr;
}

// Keeps a reward whose place is not clear until the flag of one of `places` is set. The game's own reward is not given.
void Wait(const char* id, const std::vector<const Place*>& places) {
    for (Waiting& waiting : g_waiting) {
        if (waiting.until.load(std::memory_order_acquire)) continue;
        std::snprintf(waiting.id, sizeof(waiting.id), "%s", id);
        waiting.flags.clear();
        for (const Place* place : places) waiting.flags.push_back(place->flag);
        waiting.until.store(Now() + kWait, std::memory_order_release);
        sos_ap_log_note("PLACE_WAITS", id, "", int(places.size()));
        return;
    }
    Report(id, "a reward was held back: its place is not clear");
}

// Something outside of a chest is about to give `thing`, a reward table or an item. 1 when it belongs to the seed: the game's
// own reward is then not given.
int GivePlace(const char* kind, uint64_t thing, uint64_t player, uint64_t source) {
    if (g.places.empty() || !Alive(thing) || !Alive(player) || !g.is_player(reinterpret_cast<void*>(uintptr_t(player)), nullptr)) return 0;
    char id[160];
    const size_t length = std::strlen(kind);
    std::memcpy(id, kind, length);
    sos_ap_copy_string(reinterpret_cast<uintptr_t>(g.object_name(reinterpret_cast<void*>(uintptr_t(thing)), nullptr)), id + length, sizeof(id) - length);
    if ((kind[0] == 't' || kind[0] == 'a') && g.blocked.contains(id + length)) {  // "table:" and "add:"; the other kind can also take the item away
        sos_ap_log_note("BLOCKED", id + length, "", 0);
        return 1;
    }
    const auto found = g.places.find(id);
    if (found == g.places.end()) return 0;
    const std::vector<Place>& all = found->second;
    const bool scene = IsComponent(source) && Alive(source);
    const uint64_t from = scene ? source : 0;
    if (all.front().set) {
        // The orbs that come with a flag of the story. The same orbs at another moment belong to something else: the eyes share
        // theirs with the bust itself.
        const Place* last = LastSet(all);
        if (last) Pay(player, from, last->flag, "SWAPPED");
        return last != nullptr;
    }
    if (all.front().only) {
        Pay(player, from, all.front().flag, "SWAPPED");
        return 1;
    }
    Vector3 at[2] = {g.position(g.object_transform(reinterpret_cast<void*>(uintptr_t(player)), nullptr), nullptr)};
    if (scene) at[1] = g.position(g.component_transform(reinterpret_cast<void*>(uintptr_t(source)), nullptr), nullptr);
    const Place* place = scene ? Nearest(all, at[1]) : nullptr;
    if (!place) place = Nearest(all, at[0]);
    if (!place) {
        // Not clear from the position. Places that were paid before are out; a flag that was just set decides.
        void *flags = g.player_flags(player, nullptr), *category = g.string_new(kGiven);
        std::vector<const Place*> open, lately;
        bool near_any = false;
        for (int far = 0; far < 2 && open.empty() && !near_any; ++far) {
            for (const Place& one : all) {
                const bool close = std::hypot(one.x - at[0].x, one.y - at[0].y) <= kFarthest ||
                                   (scene && std::hypot(one.x - at[1].x, one.y - at[1].y) <= kFarthest);
                if (!far && !close) continue;
                near_any = true;
                if (!one.flag.empty() && flags && Given(flags, one.flag, category)) continue;
                open.push_back(&one);
                if (!one.flag.empty() && SetLately(one.flag, kJustNow)) lately.push_back(&one);
            }
        }
        if (lately.size() == 1) place = lately.front();
        else if (near_any && open.size() == 1 && std::hypot(open[0]->x - at[scene].x, open[0]->y - at[scene].y) <= kFarthest) place = open.front();
        else if (open.empty()) {
            sos_ap_log_note("GIVEN_BEFORE", id, "", 0);
            return 1;
        }
        if (!place) {
            std::erase_if(open, [](const Place* one) { return one->flag.empty(); });
            Wait(id, open);
            return 1;
        }
    }
    if (place->flag.empty()) return 0;
    Pay(player, from, place->flag, "SWAPPED");
    return 1;
}

// Whether this save's player has a tool or an upgrade: 1 or 0, or -1 when the save is not the randomizer's, so the game decides. The moves ask
// many times a second, so the save is only read again after a moment.
int Owns(void* flags, const std::string& flag, Owned& mine) {
    const uint64_t now = Now();
    auto* known = &mine.known[0];
    for (auto& one : mine.known) {
        if (one.flags == flags) {
            known = &one;
            break;
        }
        if (one.ms < known->ms) known = &one;
    }
    if (known->ms && known->flags == flags && now - known->ms < kAskAgain) return known->state;
    void *id = g.string_new(flag.c_str()), *owned = g.string_new(kOwned), *any = g.string_new("any"), *seed = g.string_new(kSeedOf);
    if (!id || !owned || !any || !seed) return -1;
    const int state = !g.has_micro(flags, any, seed, nullptr) ? -1 : g.has_micro(flags, id, owned, nullptr) ? 1 : 0;
    *known = {flags, now, state};
    if (mine.told != state && (state >= 0 || mine.told == -2)) sos_ap_log_note("TOOL", flag.c_str(), "", mine.told = state);
    return state;
}
int Owns(void* flags, Tool& tool) { return Owns(flags, tool.flag, tool); }
int Owns(void* flags, int named) {
    Tool& tool = g.tools[size_t(named % kStepAt)];
    if (named < kStepAt) return Owns(flags, tool);
    Tool::Step& step = tool.steps[size_t(named / kStepAt - 1)];
    return Owns(flags, step.flag, step);
}

// Answers a condition about a tool or an upgrade in place of the game. 0 leaves it to the game.
int Answer(SosCheatContext* context, int tool, uint64_t target) {
    void* flags = tool >= 0 && Alive(target) ? g.player_flags(target, nullptr) : nullptr;
    const int state = flags ? Owns(flags, tool) : -1;
    if (state < 0) return 0;
    context->rax = uint64_t(state);
    return 1;
}

// Whether the question comes from an object of the level, somewhere up the stack, that wants to know whether the scene is over: a
// ToggleByUnlockCheck, which shows, hides or starts something by the state of the story, or an altar of a temple, whose upgrades
// only need what is offered there and not the tool itself. For an `upgrade` also a thing that can be used: Circe's pedestal.
bool AskedByLevel(SosCheatContext* context, bool upgrade) {
    uint64_t below = sos_cheat_guest_rsp(context), frame = context->rbp, back = sos_ap_read<uint64_t>(below);
    for (int depth = 0; depth < 12; ++depth) {
        if (Inside(back, g.level_check) || Inside(back, g.altar_check) || (upgrade && (Inside(back, g.can_use) || Inside(back, g.use)))) return true;
        if ((frame & 7u) || frame <= below || frame - below > 4096) return false;
        back = sos_ap_read<uint64_t>(frame + 8);
        below = frame;
        frame = sos_ap_read<uint64_t>(frame);
    }
    return false;
}

int ToolOf(uint64_t flag) {
    if (!Alive(flag)) return -1;
    const uint64_t native = sos_ap_read<uint64_t>(flag + kNativeObject);
    const uint32_t number = sos_ap_read<uint32_t>(native + kNativeId);
    Asked& known = g_asked[(flag >> 4) % std::size(g_asked)];
    if (known.object != flag || known.native != native || known.number != number) {
        char name[160];
        sos_ap_copy_string(reinterpret_cast<uintptr_t>(g.object_name(reinterpret_cast<void*>(uintptr_t(flag)), nullptr)), name, sizeof(name));
        known = {flag, native, number, Named(name)};
    }
    return known.tool;
}

// BooleanEvaluator_HasFlagByRef.EvaluateFilter(this, args), after its check that there are arguments
SOS_CHEAT_SYSV int AskFlag(SosCheatContext* context, SosCheatVector*) {
    const int tool = g.tools.empty() ? -1 : ToolOf(sos_ap_read<uint64_t>(context->rdi + kAskedFlag));
    if (tool < 0 || AskedByLevel(context, tool >= kStepAt)) return 0;
    return Answer(context, tool, sos_ap_read<uint64_t>(context->rsi + kAskTarget));
}

// BooleanEvaluator_HasFlagTrue.EvaluateFilter(this, args), and the same for the class whose field with the name is elsewhere
int AskName(SosCheatContext* context, size_t field) {
    if (g.tools.empty() || !context->rdi || !context->rsi) return 0;
    char name[160];
    sos_ap_copy_string(sos_ap_read<uint64_t>(context->rdi + field), name, sizeof(name));
    const int tool = Named(name);
    if (tool < 0 || AskedByLevel(context, tool >= kStepAt)) return 0;
    return Answer(context, tool, sos_ap_read<uint64_t>(context->rsi + kAskTarget));
}

SOS_CHEAT_SYSV int AskFlagName(SosCheatContext* context, SosCheatVector*) { return AskName(context, kAskedFlag); }
SOS_CHEAT_SYSV int AskFlagV2(SosCheatContext* context, SosCheatVector*) { return AskName(context, kAskedNameV2); }

// The `pretend` lines of the object of the level that is looking at its flags right now: LevelToggle sets them, the question comes right after.
const std::pair<const std::string, std::unordered_set<std::string>>* g_pretending = nullptr;

// BooleanEvaluator_HasFlagTrue.HasFlagTrue(target, name), static: bust powers and subweapons, whether they can be equipped. The
// story sets the flag of a power at its altar, and the game then puts it in the player's hand if that is empty; it asks here
// right after, and takes it away again when the answer is no.
SOS_CHEAT_SYSV int HasTool(SosCheatContext* context, SosCheatVector*) {
    if (g_pretending && context->rsi && Inside(sos_ap_read<uint64_t>(sos_cheat_guest_rsp(context)), g.level_check)) {
        char asked[160];
        sos_ap_copy_string(context->rsi, asked, sizeof(asked));
        if (!g_pretending->second.contains(asked)) return 0;
        sos_ap_log_note("FLAG_PRETENDED", g_pretending->first.c_str(), asked, 1);
        context->rax = 1;
        return 1;
    }
    if (g.tools.empty() || !context->rsi || Inside(sos_ap_read<uint64_t>(sos_cheat_guest_rsp(context)), g.level_check)) return 0;
    char name[160];
    sos_ap_copy_string(context->rsi, name, sizeof(name));
    return Answer(context, Named(name), context->rdi);
}

// The altar of the bust that is being asked or used right now and is open: LockedFor sets it, the altar's own question for the bust comes right after.
int g_unlocked = -1;

// BooleanEvaluator_HasFlagByRef.HasFlagTrue(target, flag), static: how nearly every object of a level looks at its one flag. Only for an object
// with `pretend` lines, and for the altar of the Eyes, which looks at the story's flag for the bust.
SOS_CHEAT_SYSV int LevelFlag(SosCheatContext* context, SosCheatVector*) {
    if (g_unlocked >= 0 && Alive(context->rsi) && !Inside(sos_ap_read<uint64_t>(sos_cheat_guest_rsp(context)), g.level_check)) {
        char bust[160];
        sos_ap_copy_string(reinterpret_cast<uintptr_t>(g.object_name(reinterpret_cast<void*>(uintptr_t(context->rsi)), nullptr)), bust, sizeof(bust));
        if (g.locks[size_t(g_unlocked)].flag != bust) return 0;
        context->rax = 1;
        return 1;
    }
    if (!g_pretending || !Inside(sos_ap_read<uint64_t>(sos_cheat_guest_rsp(context)), g.level_check) || !Alive(context->rsi)) return 0;
    char asked[160];
    sos_ap_copy_string(reinterpret_cast<uintptr_t>(g.object_name(reinterpret_cast<void*>(uintptr_t(context->rsi)), nullptr)), asked, sizeof(asked));
    if (!g_pretending->second.contains(asked)) return 0;
    sos_ap_log_note("FLAG_PRETENDED", g_pretending->first.c_str(), asked, 1);
    context->rax = 1;
    return 1;
}

// BooleanEvaluator_FlagsCheck.EvaluateFilter(this, args): how many of these flags are set, compared with a number. Most scenes start when it
// is exactly one, the one before them, and not their own. Only for an object with `pretend` lines, which counts those flags too.
SOS_CHEAT_SYSV int CountFlags(SosCheatContext* context, SosCheatVector*) {
    if (!g_pretending || !context->rdi || !context->rsi || !Inside(sos_ap_read<uint64_t>(sos_cheat_guest_rsp(context)), g.level_check)) return 0;
    const uint64_t list = sos_ap_read<uint64_t>(context->rdi + kCountedFlags), player = sos_ap_read<uint64_t>(context->rsi + kAskTarget);
    const uint32_t length = list ? sos_ap_read<uint32_t>(list + kArrayLength) : 0;
    void* flags = length && length <= 64 && Alive(player) ? g.player_flags(player, nullptr) : nullptr;
    if (!flags) return 0;
    int set = 0;
    std::string told;
    for (uint32_t i = 0; i < length; ++i) {
        const uint64_t flag = sos_ap_read<uint64_t>(list + kArrayFirst + 8 * uint64_t(i));
        if (!Alive(flag)) continue;
        void* id = g.object_name(reinterpret_cast<void*>(uintptr_t(flag)), nullptr);
        char name[160];
        sos_ap_copy_string(reinterpret_cast<uintptr_t>(id), name, sizeof(name));
        const bool pretended = g_pretending->second.contains(name);
        if (pretended) told = name;
        set += pretended || (id && g.has_flag(flags, id, nullptr));
    }
    if (told.empty()) return 0;
    const int number = sos_ap_read<int32_t>(context->rdi + kCountedNumber);
    bool yes;
    switch (sos_ap_read<int32_t>(context->rdi + kCountedHow)) {
        case 0: yes = set == number; break;
        case 1: yes = set > number; break;
        case 2: yes = set >= number; break;
        case 3: yes = set < number; break;
        case 4: yes = set <= number; break;
        default: return 0;
    }
    sos_ap_log_note("FLAG_PRETENDED", g_pretending->first.c_str(), told.c_str(), yes);
    context->rax = yes;
    return 1;
}

// PlayerToolEquipState.SetEquippedTool(this, tool): the scene of a subweapon puts it in the player's hand without asking.
SOS_CHEAT_SYSV int Equip(SosCheatContext* context, SosCheatVector*) {
    if (g.tools.empty() || !Alive(context->rdi) || !Alive(context->rsi)) return 0;
    char name[160];
    sos_ap_copy_string(sos_ap_read<uint64_t>(context->rsi + kToolFlag), name, sizeof(name));
    const int tool = ToolNamed(name);
    const auto player = tool < 0 ? 0 : reinterpret_cast<uintptr_t>(g.game_object(reinterpret_cast<void*>(uintptr_t(context->rdi)), nullptr));
    void* flags = Alive(player) ? g.player_flags(player, nullptr) : nullptr;
    if (!flags || Owns(flags, tool) != 0) return 0;
    sos_ap_log_note("NOT_EQUIPPED", name, "", 0);
    return 1;
}

// PlayerToolEquipState.OnUnlockAdded(this, flag): a tool that was found elsewhere has no flag of its own here, but one that comes with
// it. The game takes that for the tool's, and puts it in the player's hand when that is empty.
SOS_CHEAT_SYSV int UnlockAdded(SosCheatContext* context, SosCheatVector*) {
    if (g.with.empty() || !context->rsi) return 0;
    char name[160];
    sos_ap_copy_string(context->rsi, name, sizeof(name));
    for (const auto& one : g.with) {
        if (one.flag != name || ToolNamed(one.owner.c_str()) < 0) continue;
        if (void* owner = g.string_new(one.owner.c_str())) context->rsi = reinterpret_cast<uintptr_t>(owner);
        break;
    }
    return 0;
}

// Whether the player has any subweapon, for magic: 1 or 0 as the answer, or 0 changes when the seed has none.
int AnyWeapon(SosCheatContext* context, uint64_t player) {
    if (std::none_of(g.tools.begin(), g.tools.end(), [](const Tool& tool) { return tool.flag.starts_with(kWeapon); })) return 0;
    void* flags = Alive(player) ? g.player_flags(player, nullptr) : nullptr;
    if (!flags) return 0;
    bool any = false;
    for (const char* name : {"SubWeapon_Sling", "SubWeapon_Sword", "SubWeapon_Branch", "SubWeapon_Sickle"}) {
        const int tool = ToolNamed(name);
        const int state = tool < 0 ? -1 : Owns(flags, tool);
        if (tool >= 0 && state < 0) return 0;  // not a save of the randomizer
        void* id = tool < 0 ? g.string_new(name) : nullptr;
        any |= state == 1 || (id && g.has_flag(flags, id, nullptr));
    }
    context->rax = any;
    return 1;
}
// BooleanEvaluator_HasAnySubweapons.Evaluate(args), static, and WidgetManaBar.CanEnableManaBar(this)
SOS_CHEAT_SYSV int HasWeapon(SosCheatContext* context, SosCheatVector*) {
    return context->rdi ? AnyWeapon(context, sos_ap_read<uint64_t>(context->rdi + kAskTarget)) : 0;
}
SOS_CHEAT_SYSV int ManaBar(SosCheatContext* context, SosCheatVector*) {
    return context->rdi ? AnyWeapon(context, sos_ap_read<uint64_t>(context->rdi + kManaOwner)) : 0;
}

// WidgetManaBar.CheckForManaBarFlagUnlockStateChange(this, player, flag): it waits for the flag of the Sling. Any subweapon will do.
SOS_CHEAT_SYSV int ManaFlag(SosCheatContext* context, SosCheatVector*) {
    if (g.tools.empty() || !context->rdi || !Alive(context->rdx)) return 0;
    char name[160];
    sos_ap_copy_string(reinterpret_cast<uintptr_t>(g.object_name(reinterpret_cast<void*>(uintptr_t(context->rdx)), nullptr)), name, sizeof(name));
    if (std::string_view(name).starts_with(kWeapon)) context->rdx = sos_ap_read<uint64_t>(context->rdi + kManaFlag);
    return 0;
}

// EquipableToolAssetCollection.GetFirst/GetAll..Unlocked(this, flags): the lists of the gear menu. Just before one looks for a
// tool's flag in the save, the flag it looks for is changed: into one that is set, or one that does not exist.
void MenuTool(uint64_t flags, uint64_t& asked) {
    if (g.tools.empty() || !flags || !asked) return;
    char name[160];
    sos_ap_copy_string(asked, name, sizeof(name));
    const int tool = ToolNamed(name);
    void* save = reinterpret_cast<void*>(uintptr_t(flags));
    const int state = tool < 0 ? -1 : Owns(save, g.tools[size_t(tool)]);
    if (state == 0) {
        if (void* none = g.string_new("sos_ap_none")) asked = reinterpret_cast<uintptr_t>(none);
    }
    if (state != 1 || g.has_flag(save, reinterpret_cast<void*>(uintptr_t(asked)), nullptr)) return;
    for (const Gift& gift : g.start) {  // what every player of this seed has
        void* id = gift.kind == Kind::kFlag ? g.string_new(gift.id.c_str()) : nullptr;
        if (!id || !g.has_flag(save, id, nullptr)) continue;
        asked = reinterpret_cast<uintptr_t>(id);
        return;
    }
}
SOS_CHEAT_SYSV int MenuFirst(SosCheatContext* context, SosCheatVector*) { return MenuTool(context->rbx, context->r13), 0; }
SOS_CHEAT_SYSV int MenuAll(SosCheatContext* context, SosCheatVector*) { return MenuTool(context->r14, context->r12), 0; }

// SkillTreePanel.ValidateSkillTreePanel(player) and SkillNode.HasRequirementFlagsMet(player), inside, in the same way.
SOS_CHEAT_SYSV int SkillPage(SosCheatContext* context, SosCheatVector*) { return MenuTool(context->r14, context->r15), 0; }
SOS_CHEAT_SYSV int SkillNode(SosCheatContext* context, SosCheatVector*) { return MenuTool(context->r14, context->r13), 0; }

// WidgetHealingToolMeter.UpdateHealingToolVisualDisplayState(this), inside, like the lists above. rbx is the object it shows or hides.
SOS_CHEAT_SYSV int JugMeter(SosCheatContext* context, SosCheatVector*) {
    if (g.tools.empty() || !context->r14 || !context->r15 || !Alive(context->rbx)) return 0;
    char name[160];
    sos_ap_copy_string(context->r15, name, sizeof(name));
    if (const int index = ToolNamed(name); index >= 0) {
        auto& meter = g.tools[size_t(index)].meter;
        void* flags = reinterpret_cast<void*>(uintptr_t(context->r14));
        if (meter[0].flags != flags) std::swap(meter[0], meter[1]);  // the older of the two makes room
        const uint64_t native = sos_ap_read<uint64_t>(context->rbx + kNativeObject);
        meter[0] = {flags, context->rbx, sos_ap_read<uint64_t>(context->rbx), native, sos_ap_read<uint32_t>(native + kNativeId)};
    }
    MenuTool(context->r14, context->r15);
    return 0;
}

// The player a module acts on: its first target, or the one who started it.
uint64_t PlayerOf(uint64_t args, bool instigator) {
    if (instigator) return sos_ap_read<uint64_t>(args + kArgsInstigator);
    const uint64_t targets = sos_ap_read<uint64_t>(args + kArgsTargets);
    return targets && sos_ap_read<uint64_t>(targets + kArrayLength) ? sos_ap_read<uint64_t>(targets + kArrayFirst) : 0;
}

// Which tool a flag of the game is an upgrade of, by its name; -1 for none.
int StepNamed(const char* name) {
    const int named = Named(name);
    return named < kStepAt ? -1 : named % kStepAt;
}

int StepOf(uint64_t flag) {
    if (!Alive(flag) || std::all_of(g.tools.begin(), g.tools.end(), [](const Tool& tool) { return tool.steps.empty(); })) return -1;
    char name[160];
    sos_ap_copy_string(reinterpret_cast<uintptr_t>(g.object_name(reinterpret_cast<void*>(uintptr_t(flag)), nullptr)), name, sizeof(name));
    return StepNamed(name);
}

// FlagData.OnUnlock(this, player, changeType), inside, where r15 is the effect that comes with the flag and is checked next. Without a
// native object the game takes it for "no effect".
SOS_CHEAT_SYSV int FlagEffect(SosCheatContext* context, SosCheatVector*) {
    alignas(16) static const uint64_t none[8] = {};
    if (g.applying || !context->r15 || StepOf(sos_ap_read<uint64_t>(context->rbp + int64_t(kUnlockedFlag))) < 0) return 0;
    context->r15 = reinterpret_cast<uintptr_t>(none);
    return 0;
}

// Whether the place of a tool in the story gives that tool in this seed.
bool GivesItself(const Tool& tool) {
    const auto place = g.seed.find(tool.flag);
    return place != g.seed.end() && std::any_of(place->second.begin(), place->second.end(), [&](const Gift& gift) {
        return gift.kind == Kind::kTool && gift.id == tool.flag; });
}

// CardTakeOverInfoAssetCollection.QueueAllNotificationWithInfo(this): "Healing Essence", for an upgrade that the player did not get there.
// The card that ends in 0 is the one of the tool itself.
SOS_CHEAT_SYSV int UpgradeCard(SosCheatContext* context, SosCheatVector*) {
    if (!Alive(context->rdi)) return 0;
    char name[160];
    sos_ap_copy_string(reinterpret_cast<uintptr_t>(g.object_name(reinterpret_cast<void*>(uintptr_t(context->rdi)), nullptr)), name, sizeof(name));
    for (const Tool& tool : g.tools) {
        for (const Tool::Step& step : tool.steps) {
            if (!std::string_view(name).starts_with(step.card)) continue;
            if (name == step.card + "0" && GivesItself(tool)) return 0;
            sos_ap_log_note("MESSAGE_HIDDEN", step.flag.c_str(), name, 0);
            return 1;
        }
    }
    return 0;
}

// PlayerFlagsState.ReapplyAllFlags(this, player): the game cleared the player's effects and puts them back.
SOS_CHEAT_SYSV int Reapply(SosCheatContext* context, SosCheatVector*) {
    if (context->rdi && Alive(context->rsi)) ApplySteps(context->rsi, reinterpret_cast<void*>(uintptr_t(context->rdi)));
    return 0;
}

// OrbBehaviour.ScaleOrbValue(type, value): the last thing asked about an orb before it is added. The skills and gear for more orbs come on top.
SOS_CHEAT_SYSV int OrbValue(SosCheatContext* context, SosCheatVector* vectors) {
    if (int32_t(context->rdi) == 0) vectors[0].f[0] *= g.orbs;  // red
    return 0;
}

// Writes the seed's prices into an upgrade list that the game has just loaded: what the pedestal shows, asks for and takes all come from there.
void SetPrices(uint64_t steps, uint64_t count) {
    char name[160];
    for (uint64_t i = 0; i < count && !g.prices.empty(); ++i) {
        const uint64_t step = sos_ap_read<uint64_t>(steps + kArrayFirst + 8 * i), flag = step ? sos_ap_read<uint64_t>(step + kStepFlag) : 0;
        if (!Alive(flag)) continue;
        sos_ap_copy_string(reinterpret_cast<uintptr_t>(g.object_name(reinterpret_cast<void*>(uintptr_t(flag)), nullptr)), name, sizeof(name));
        const auto price = g.prices.find(name);
        const uint64_t costs = price == g.prices.end() ? 0 : sos_ap_read<uint64_t>(step + kStepCosts);
        const uint64_t parts = costs ? std::min<uint64_t>(sos_ap_read<uint64_t>(costs + kArrayLength), 16) : 0;
        for (uint64_t k = 0; k < parts; ++k) {
            const uint64_t cost = costs + kArrayFirst + kCostSize * k, item = sos_ap_read<uint64_t>(cost);
            if (!Alive(item)) continue;
            sos_ap_copy_string(reinterpret_cast<uintptr_t>(g.object_name(reinterpret_cast<void*>(uintptr_t(item)), nullptr)), name, sizeof(name));
            if (price->second.item != name) continue;
            *reinterpret_cast<int64_t*>(uintptr_t(cost + kCostAmount)) = price->second.amount;
            sos_ap_log_note("PRICE", price->first.c_str(), name, price->second.amount);
        }
    }
}

// OrbPedestalBehavior.Interact(this, args): the question to the player, the check and the payment all read the price from the pedestal after this.
SOS_CHEAT_SYSV int Pedestal(SosCheatContext* context, SosCheatVector*) {
    const uint64_t pedestal = context->rdi, item = !g.limits.empty() && Alive(pedestal) ? sos_ap_read<uint64_t>(pedestal + kPedestalItem) : 0;
    const auto limit = item ? g.limits.find(NameOf(item)) : g.limits.end();
    if (limit == g.limits.end() || sos_ap_read<int64_t>(pedestal + kPedestalAmount) <= limit->second) return 0;
    sos_ap_log_note("PEDESTAL", limit->first.c_str(), std::to_string(sos_ap_read<int64_t>(pedestal + kPedestalAmount)).c_str(), limit->second);
    *reinterpret_cast<int64_t*>(uintptr_t(pedestal + kPedestalAmount)) = limit->second;
    return 0;
}

// FlagUnlockProgressionData.GetCurrentUpgradeStepIndex(this, player, ignoreFree): counts from 0, -1 for nothing. The menus get what the
// player has; an altar, which sells the next one and then shows what it sold, gets the game's answer: what was paid for. (With -1 right after
// a payment the game reads entry -1 of a list: a C# error that leaves the window of the offering open.)
SOS_CHEAT_SYSV int UpgradeLevel(SosCheatContext* context, SosCheatVector*) {
    const uint64_t progress = context->rdi, player = context->rsi;
    if (g.tools.empty() || !Alive(progress) || !Alive(player)) return 0;
    const uint64_t steps = sos_ap_read<uint64_t>(progress + kProgressSteps), back = sos_ap_read<uint64_t>(sos_cheat_guest_rsp(context));
    const uint64_t count = steps ? std::min<uint64_t>(sos_ap_read<uint64_t>(steps + kArrayLength), 64) : 0;
    const uint64_t native = sos_ap_read<uint64_t>(progress + kNativeObject);
    const uint32_t number = sos_ap_read<uint32_t>(native + kNativeId);
    Asked& known = g_progress[(progress >> 4) % std::size(g_progress)];
    int free = 0;
    for (uint64_t i = 0; i < count; ++i) {
        const uint64_t step = sos_ap_read<uint64_t>(steps + kArrayFirst + 8 * i);
        free += step && sos_ap_read<int32_t>(step + kStepKind) == kStepIsFree;
    }
    if (known.object != progress || known.native != native || known.number != number) {
        known = {progress, native, number, -1};
        SetPrices(steps, count);
        for (uint64_t i = 0; i < count && known.tool < 0; ++i) {
            const uint64_t step = sos_ap_read<uint64_t>(steps + kArrayFirst + 8 * i);
            if (step && sos_ap_read<int32_t>(step + kStepKind) != kStepIsFree) known.tool = StepOf(sos_ap_read<uint64_t>(step + kStepFlag));
        }
    }
    if (known.tool < 0 || std::any_of(std::begin(g.offers), std::end(g.offers), [&](const SosCheatRange& offer) { return Inside(back, offer); })) return 0;
    void* flags = g.player_flags(player, nullptr);
    Tool& tool = g.tools[size_t(known.tool)];
    if (!flags || Owns(flags, tool) < 0) return 0;
    void* owned = g.string_new(kOwned);
    int level = -1 + (uint8_t(context->rdx) ? 0 : free);
    for (const Tool::Step& step : tool.steps) level += HasStep(flags, step, owned);
    // Steps of the same list that are not ours: the Belt of Tyche itself, which comes before its slots.
    for (uint64_t i = 0; count - uint64_t(free) > tool.steps.size() && i < count; ++i) {
        const uint64_t step = sos_ap_read<uint64_t>(steps + kArrayFirst + 8 * i), flag = step ? sos_ap_read<uint64_t>(step + kStepFlag) : 0;
        if (!Alive(flag) || sos_ap_read<int32_t>(step + kStepKind) == kStepIsFree || StepOf(flag) >= 0) continue;
        void* id = g.object_name(reinterpret_cast<void*>(uintptr_t(flag)), nullptr);
        level += id && g.has_flag(flags, id, nullptr);
    }
    context->rax = uint64_t(int64_t(level));
    return 1;
}

// EventModule_GrantReward.ApplyModule(this, args)
SOS_CHEAT_SYSV int GrantModule(SosCheatContext* context, SosCheatVector*) {
    g_module.store(context->rdi, std::memory_order_relaxed);
    g_args.store(context->rsi, std::memory_order_relaxed);
    return 0;
}

// EventModule_InventoryAddItem.ApplyModule(this, args)
SOS_CHEAT_SYSV int AddItemModule(SosCheatContext* context, SosCheatVector*) {
    const uint64_t module = context->rdi, args = context->rsi;
    if (!module || !args) return 0;
    const uint64_t thing = sos_ap_read<uint64_t>(module + kModuleThing), source = sos_ap_read<uint64_t>(args + kArgsSource);
    const uint64_t player = PlayerOf(args, sos_ap_read<uint8_t>(module + kAddItemForInstigator));
    // "add:" is a place only when the item is handed out here. "item:" also means a transaction, which can take the item away: a cog put into a door.
    return GivePlace("add:", thing, player, source) || GivePlace("item:", thing, player, source);
}

// EventModule_WalletTransaction.ApplyModule(this, args)
SOS_CHEAT_SYSV int WalletModule(SosCheatContext* context, SosCheatVector*) {
    const uint64_t module = context->rdi, args = context->rsi;
    if (!module || !args) return 0;
    return GivePlace("item:", sos_ap_read<uint64_t>(module + kModuleThing),
                     PlayerOf(args, sos_ap_read<uint8_t>(module + kWalletForInstigator)), sos_ap_read<uint64_t>(args + kArgsSource));
}

// EventModule_ShowGetNotification.ApplyModule(this, args): the story's message for a tool that the player did not get there.
SOS_CHEAT_SYSV int ToolMessage(SosCheatContext* context, SosCheatVector*) {
    const uint64_t module = context->rdi, info = module && !g.tools.empty() ? sos_ap_read<uint64_t>(module + kMessageInfo) : 0;
    if (!Alive(info)) return 0;
    char name[160];
    sos_ap_copy_string(reinterpret_cast<uintptr_t>(g.object_name(reinterpret_cast<void*>(uintptr_t(info)), nullptr)), name, sizeof(name));
    for (const Tool& tool : g.tools) {
        if (!Among(tool.message, name)) continue;
        sos_ap_log_note("MESSAGE_HIDDEN", tool.flag.c_str(), name, 0);
        return 1;
    }
    return 0;
}

// WidgetMajorGetNotification and WidgetCardTakeoverNotification.OnUnlockStateChangedWithFlag(this, player, flag): the card that
// fills the screen for a power. Only shown when the place really gives that power, not when the player just has it.
int BigCard(SosCheatContext* context, const char* which) {
    if (g.quiet) return 1;
    if (StepOf(context->rdx) >= 0) {  // paid for at the altar, but what the player gets there is something else
        sos_ap_log_note("MESSAGE_HIDDEN", "upgrade", which, 0);
        return 1;
    }
    const int tool = g.tools.empty() ? -1 : ToolOf(context->rdx);
    if (tool < 0 || !Alive(context->rsi)) return 0;
    void* flags = g.player_flags(context->rsi, nullptr);
    if (!flags || Owns(flags, g.tools[size_t(tool)]) < 0) return 0;
    if (GivesItself(g.tools[size_t(tool)])) return 0;
    sos_ap_log_note("MESSAGE_HIDDEN", g.tools[size_t(tool)].flag.c_str(), which, 0);
    return 1;
}
SOS_CHEAT_SYSV int MajorCard(SosCheatContext* context, SosCheatVector*) { return BigCard(context, "big card"); }
SOS_CHEAT_SYSV int TakeoverCard(SosCheatContext* context, SosCheatVector*) { return BigCard(context, "takeover card"); }

// Whether a thing of the level is closed to the player because of a `lock` line. The game asks this in every frame.
bool Locked(uint64_t thing, uint64_t player) {
    if (g.locks.empty() || !Alive(thing) || !Alive(player)) return false;
    const uint64_t native = sos_ap_read<uint64_t>(thing + kNativeObject);
    const uint32_t number = sos_ap_read<uint32_t>(native + kNativeId);
    Asked& known = g_usable[(thing >> 4) % std::size(g_usable)];
    if (known.object != thing || known.native != native || known.number != number) {
        const Vector3 at = g.position(g.component_transform(reinterpret_cast<void*>(uintptr_t(thing)), nullptr), nullptr);
        int found = -1;
        for (size_t i = 0; i < g.locks.size(); ++i) {
            if (std::hypot(g.locks[i].x - at.x, g.locks[i].y - at.y) < kSameSpot) found = int(i);
        }
        known = {thing, native, number, found};
    }
    if (known.tool < 0) return false;
    if (!g.is_player(reinterpret_cast<void*>(uintptr_t(player)), nullptr)) return false;
    void* flags = g.player_flags(player, nullptr);
    if (!flags) return false;
    Lock& lock = g.locks[size_t(known.tool)];
    const uint64_t now = Now();
    auto* state = &lock.known[0];
    for (auto& one : lock.known) {
        if (one.flags == flags) {
            state = &one;
            break;
        }
        if (one.ms < state->ms) state = &one;
    }
    if (!state->ms || state->flags != flags || now - state->ms >= kAskAgain) {
        void *id = g.string_new(lock.flag.c_str()), *any = g.string_new("any"), *seed = g.string_new(kSeedOf);
        if (!id || !any || !seed) return false;
        // The bust can come from anywhere: then the mark that he has it counts, not the flag of the story, which means that the Sculptor's place is done.
        const int tool = ToolNamed(lock.flag.c_str());
        *state = {flags, now, tool >= 0 ? Owns(flags, tool) == 0 : g.has_micro(flags, any, seed, nullptr) && !g.has_flag(flags, id, nullptr)};
    }
    if (!state->closed) {
        g_unlocked = known.tool;
        return false;
    }
    if (!lock.told || now - lock.told > kTellAgain) {
        const Vector3 at = g.position(g.object_transform(reinterpret_cast<void*>(uintptr_t(player)), nullptr), nullptr);
        if (std::hypot(lock.x - at.x, lock.y - at.y) < kNextTo) {
            lock.told = now;
            sos_ap_log_note("LOCKED", lock.flag.c_str(), "", 0);
            sos_ap_log_message(lock.text.c_str());
        }
    }
    return true;
}

// CanBeInteractedWith(this, args) and Interact(this, args) of the kinds of thing that an altar of the bust is; the one of the Eyes is two of them at once.
bool LockedFor(const SosCheatContext* context) {
    g_unlocked = -1;
    return !g.locks.empty() && context->rsi && Locked(context->rdi, sos_ap_read<uint64_t>(context->rsi + kUseBy));
}
SOS_CHEAT_SYSV int CanUse(SosCheatContext* context, SosCheatVector*) {
    if (!LockedFor(context)) return 0;
    context->rax = kPreventUse;
    return 1;
}
SOS_CHEAT_SYSV int Use(SosCheatContext* context, SosCheatVector*) {
    if (!LockedFor(context)) return 0;
    context->rax = 0;  // not used
    return 1;
}

// EffectComponent_PreventCharacterFeatures.EnableComponent(this, args): the zones of the story that block the griffin. Fights
// and closed rooms use other reasons and keep their block.
SOS_CHEAT_SYSV int TravelBlock(SosCheatContext* context, SosCheatVector*) {
    const uint64_t effect = context->rdi;
    if (!effect || !sos_ap_read<uint8_t>(effect + kPreventTravel)) return 0;
    const int reason = sos_ap_read<int32_t>(effect + kPreventReason);
    if (reason < kInSparta || reason > kInStorm) return 0;
    *reinterpret_cast<uint8_t*>(uintptr_t(effect + kPreventTravel)) = 0;
    sos_ap_log_note("TRAVEL_FREED", "", "", reason);
    return 0;
}

// BooleanEvaluator_IsFastTravelPrevented.EvaluateFilter(this, args): the game asks before it opens fast travel. Yes, while the
// player is in a closed place whose thing would be lost by flying away (`stay` lines).
SOS_CHEAT_SYSV int TravelAsked(SosCheatContext* context, SosCheatVector*) {
    const uint64_t player = g.stays.empty() || !context->rsi ? 0 : sos_ap_read<uint64_t>(context->rsi + kAskTarget);
    if (!Alive(player) || !g.is_player(reinterpret_cast<void*>(uintptr_t(player)), nullptr)) return 0;
    void* flags = g.player_flags(player, nullptr);
    void *any = g.string_new("any"), *seed = g.string_new(kSeedOf);
    if (!flags || !any || !seed || !g.has_micro(flags, any, seed, nullptr)) return 0;
    const Vector3 at = g.position(g.object_transform(reinterpret_cast<void*>(uintptr_t(player)), nullptr), nullptr);
    for (Stay& stay : g.stays) {
        if (std::hypot(stay.x - at.x, stay.y - at.y) > kStayRoom) continue;
        void *since = g.string_new(stay.since.c_str()), *until = g.string_new(stay.flag.c_str());
        if (!since || !until || !g.has_flag(flags, since, nullptr) || g.has_flag(flags, until, nullptr)) continue;
        if (const uint64_t now = Now(); !stay.told || now - stay.told > kAgain) {
            stay.told = now;
            sos_ap_log_note("STAY", stay.flag.c_str(), "", 0);
            sos_ap_log_message(stay.text.c_str());
        }
        context->rax = 1;
        return 1;
    }
    return 0;
}

// RewardTable.EvaluateTableThenGrantReward(this, mechanism, player, ...)
SOS_CHEAT_SYSV int GrantTable(SosCheatContext* context, SosCheatVector*) {
    const uint64_t rsp = sos_cheat_guest_rsp(context), frame = context->rbp;
    if (!Inside(sos_ap_read<uint64_t>(rsp), g.module)) return 0;
    if ((frame & 7u) || frame <= rsp || frame - rsp > 4096 || !Inside(sos_ap_read<uint64_t>(frame + 8), g.routine)) {
        const uint64_t module = g_module.load(std::memory_order_relaxed), args = g_args.load(std::memory_order_relaxed);
        if (!module || !args || sos_ap_read<uint64_t>(module + kModuleThing) != context->rdi) return 0;
        return GivePlace("table:", context->rdi, context->rdx, sos_ap_read<uint64_t>(args + kArgsSource));
    }
    const uint64_t routine = g_routine.load(std::memory_order_relaxed);
    const uint64_t container = routine ? sos_ap_read<uint64_t>(routine + kRoutineContainer) : 0;
    const uint64_t player = context->rdx;
    if (!container || !player) {
        Report("chest", "a chest opened, but not in the way the randomizer knows");
        return 1;
    }
    char id[128];
    sos_ap_copy_string(reinterpret_cast<uintptr_t>(g.container_flag(container, nullptr)), id, sizeof(id));
    if (!id[0] && !g.altars.empty() && Alive(container)) {
        // An altar that only a skipped scene would use: it is the place of that scene.
        const Vector3 at = g.position(g.component_transform(reinterpret_cast<void*>(uintptr_t(container)), nullptr), nullptr);
        for (const auto& altar : g.altars) {
            if (std::hypot(altar.x - at.x, altar.y - at.y) >= kSameSpot) continue;
            void *flags = g.player_flags(player, nullptr), *flag = flags ? g.string_new(altar.flag.c_str()) : nullptr;
            if (flag) SetOwnFlag(flags, flag, player, altar.flag);
            Pay(player, container, altar.flag, "SWAPPED");
            return 1;
        }
    }
    // An olive tree: a chest without a flag, which its reward table tells.
    if (!id[0] && GivePlace("table:", context->rdi, player, container)) return 1;
    if (!g.seed.contains(id)) {
        // Its reward is nowhere in the seed, so the game's own one is not a second copy.
        sos_ap_log_note("CHEST", id, "", 0);
        if (!g.keep.contains(id)) Report(id, "this chest is not in the seed and gave its normal reward");
        return 0;
    }
    Pay(player, container, id, "SWAPPED");
    return 1;
}

// Pays every place whose flag is in the save but whose things were not given. Flags that were set a moment ago may still be
// on their way through the normal path.
void Compare(uint64_t player, void* flags) {
    void *category = g.string_new(kGiven), *seed = g.string_new(kSeedOf), *begun = g.string_new(kBegun);
    if (!category || !seed || !begun) return;
    // Whether what pays for this place has happened. The places of a new game are owed from its beginning, once they had their turn.
    const auto done = [&](const std::string& flag, void* id) {
        if (std::find(g.begins.begin(), g.begins.end(), flag) != g.begins.end()) return !g_pay_next && g.has_micro(flags, begun, seed, nullptr) != 0;
        for (const auto& [mark, place] : g.marks) {
            if (place != flag) continue;
            const size_t cut = mark.find('/');
            void *name = g.string_new(mark.c_str() + cut + 1), *kind = g.string_new(mark.substr(0, cut).c_str());
            return name && kind && g.has_micro(flags, name, kind, nullptr) && std::find(g_marked.begin(), g_marked.end(), flag) == g_marked.end();
        }
        return g.has_flag(flags, id, nullptr) != 0;
    };
    std::string first;
    int late = 0;
    for (const auto& [flag, gifts] : g.seed) {
        void* id = g.string_new(flag.c_str());
        if (!id || !done(flag, id) || g.has_micro(flags, id, category, nullptr) || SetLately(flag, kWait)) continue;
        Pay(player, 0, flag, "PAID_LATE");
        if (!g.has_micro(flags, id, category, nullptr)) continue;
        if (!late++) first = flag;
    }
    if (late) sos_ap_log_problem("missed rewards were found and given now", (std::to_string(late) + ", first: " + first).c_str());
}

// A save belongs to the first seed it is played with.
void CheckSeed(void* flags) {
    void *category = g.string_new(kSeedOf), *any = g.string_new("any"), *mine = g.string_new(g.name.c_str());
    if (!category || !any || !mine || g.has_micro(flags, mine, category, nullptr)) return;
    if (g.has_micro(flags, any, category, nullptr)) return Report(g.name, "this save was started with another seed");
    g.add_micro(flags, any, category, nullptr);
    g.add_micro(flags, mine, category, nullptr);
}

// ToggleByUnlockCheck.CheckAndRunEvents(this, player, ...): an object of the level looks at a flag to show or hide things. After the story
// some of them hide the scene of a place that is still open (`ignore`), or leave its thing switched off (`show`). Those do not hear of the flag until the place is done; and when the place needs
// something first, only once the player has it, which keeps the scene away without it. Changes show when the area is loaded again.
SOS_CHEAT_SYSV int LevelToggle(SosCheatContext* context, SosCheatVector*) {
    const uint64_t thing = context->rdi, player = context->rsi;
    g_pretending = nullptr;
    if ((g.ignores.empty() && g.shows.empty() && g.hides.empty() && g.pretends.empty() && g.leaves.empty()) || !Alive(thing) || !Alive(player)) return 0;
    const auto has = [&](const std::string& id) {
        void *flags = g.player_flags(player, nullptr), *text = flags ? g.string_new(id.c_str()) : nullptr;
        return text && g.has_flag(flags, text, nullptr);
    };
    const bool loading = !(context->rdx & 0xff);  // isFromFlagStateChange: false when the area has just been loaded
    const auto name_of = [](uint64_t object, char (&name)[160]) {
        sos_ap_copy_string(reinterpret_cast<uintptr_t>(g.object_name(reinterpret_cast<void*>(uintptr_t(object)), nullptr)), name, sizeof(name));
    };
    char name[160];
    if (!g.pretends.empty()) {  // whatever it looks at: one flag, or how many of several are set
        name_of(thing, name);
        const auto found = g.pretends.find(name);
        if (found != g.pretends.end()) g_pretending = &*found;
    }
    if (!g.leaves.empty() && loading) {
        static std::pair<const std::string, std::unordered_set<std::string>>* gone = nullptr;  // only the game thread comes here
        name_of(thing, name);
        bool any = false;
        for (const auto& one : g.leaves) {
            if (one.object != name || !has(one.place)) continue;
            if (!any) {
                delete gone;
                gone = new std::pair<const std::string, std::unordered_set<std::string>>(name, g_pretending ? g_pretending->second : std::unordered_set<std::string>{});
            }
            any = gone->second.insert(one.flag).second || any;
        }
        if (any) g_pretending = gone;
    }
    const uint64_t flag = sos_ap_read<uint64_t>(thing + kToggleFlag);
    if (!Alive(flag)) return 0;
    const uint64_t native = sos_ap_read<uint64_t>(flag + kNativeObject);
    const uint32_t number = sos_ap_read<uint32_t>(native + kNativeId);
    Asked& known = g_ignored[(flag >> 4) % std::size(g_ignored)];
    if (known.object != flag || known.native != native || known.number != number) {
        name_of(flag, name);
        const auto about = [&](const auto& one) { return one.flag == name; };
        const bool any = std::any_of(g.ignores.begin(), g.ignores.end(), about) || std::any_of(g.shows.begin(), g.shows.end(), about) || std::any_of(g.hides.begin(), g.hides.end(), about);
        known = {flag, native, number, any ? 0 : -1};
    }
    if (known.tool < 0) return 0;
    char object[160];
    name_of(flag, name);
    name_of(thing, object);
    for (const auto& one : g.hides) {
        if (one.flag != name || one.object != object || (one.until != "*" && has(one.until))) continue;
        void* at = reinterpret_cast<void*>(uintptr_t(thing));
        if (!one.child.empty()) {
            void *top = g.component_transform(at, nullptr), *text = g.string_new(one.child.c_str());
            at = Alive(uint64_t(top)) && text ? g.find_child(top, text, nullptr) : nullptr;
        }
        void* off = Alive(uint64_t(at)) ? g.game_object(at, nullptr) : nullptr;
        if (!Alive(uint64_t(off))) {
            Report(object, "a leftover of the story could not be switched off");
            return 0;
        }
        g.set_active(off, 0, nullptr);
        sos_ap_log_note("HIDDEN", object, one.child.empty() ? name : one.child.c_str(), 1);
        if (one.child.empty()) return 1;  // with only a part of it gone, the object goes on
    }
    for (const auto& one : g.shows) {
        if (one.flag != name || one.object != object || has(one.until)) continue;
        void *path = g.string_new(one.parent.c_str()), *parent = path ? g.find_active(path, nullptr) : nullptr;
        void *text = g.string_new(one.child.c_str()), *at = Alive(uint64_t(parent)) ? g.object_transform(parent, nullptr) : nullptr;
        void* child = at && text ? g.find_child(at, text, nullptr) : nullptr;
        void* found = Alive(uint64_t(child)) ? g.game_object(child, nullptr) : nullptr;
        if (found) g.set_active(found, 1, nullptr);
        else Report(one.child, "a thing of the level could not be switched on");
        for (const char* part : {"BoxCollider2D", "HasInteractIndicator"}) {  // the prompt's own parts, off where only a scene uses it
            void *kind = found ? g.string_new(part) : nullptr, *prompt = kind ? g.find_part(found, kind, nullptr) : nullptr;
            if (Alive(uint64_t(prompt))) g.enable_part(prompt, 1, nullptr);
        }
        sos_ap_log_note("SWITCHED_ON", object, one.child.c_str(), found != nullptr);
    }
    for (const auto& one : g.ignores) {
        if (one.flag != name || one.object != object || (one.needs != "*" && !has(one.needs))) continue;
        const auto stays = [&](const auto& other) { return other.object == object && other.flag == name && other.place == one.until; };
        if (has(one.until) && (loading || std::none_of(g.leaves.begin(), g.leaves.end(), stays))) continue;
        sos_ap_log_note("FLAG_IGNORED", object, name, 1);
        return 1;
    }
    return 0;
}

// GeneralSettingsUtils.GetBoolSetting(setting), static: "Cinematic Skip" is always on, for the scenes and for the "Hold ... to Skip" on the
// screen. The player's own setting stays as it is.
SOS_CHEAT_SYSV int Setting(SosCheatContext* context, SosCheatVector*) {
    if (!g.skips || int32_t(uint32_t(context->rdi)) != AP_SETTING_CINEMATIC_SKIP) return 0;
    context->rax = 1;
    return 1;
}

// CutsceneSkipClipBehaviour.InitializeCutsceneProcessorBehaviour(this, pc, handler, settings), when a scene is made, and
// WidgetSkipCutsceneIndicator.OnEnable(this), when "Hold ... to Skip" appears: one second is enough. Both read their number after this.
SOS_CHEAT_SYSV int SkipClip(SosCheatContext* context, SosCheatVector*) {
    if (g.skips && Alive(context->rcx)) std::memcpy(reinterpret_cast<void*>(uintptr_t(context->rcx + kHoldFrames)), &kSkipFrames, sizeof(kSkipFrames));
    return 0;
}

SOS_CHEAT_SYSV int SkipRing(SosCheatContext* context, SosCheatVector*) {
    if (g.skips && Alive(context->rdi)) std::memcpy(reinterpret_cast<void*>(uintptr_t(context->rdi + kRingSeconds)), &kSkipSeconds, sizeof(kSkipSeconds));
    return 0;
}

// CutsceneSkipClipBehaviour.CheckInput(this, playable), every frame of the part of a scene that the player may skip. Scenes with a `skip` line
// of their own are skipped by the mod, in the game's own way. That also does what the rest of the scene would have done, such as giving its
// thing and the controls back. One of them has nobody to talk to in the randomizer and waited for him forever.
SOS_CHEAT_SYSV int SceneFrame(SosCheatContext* context, SosCheatVector*) {
    if (g.skip_later.empty()) return 0;
    const uint64_t scene = sos_ap_read<uint64_t>(context->rdi + kSceneOfClip);
    if (!Alive(scene) || sos_ap_read<uint8_t>(scene + kSceneSkipped) || sos_ap_read<uint8_t>(scene + kSceneEnded)) return 0;
    const uint32_t number = sos_ap_read<uint32_t>(sos_ap_read<uint64_t>(scene + kNativeObject) + kNativeId);
    const uint64_t now = Now();
    if (g_scene.object != scene || g_scene.number != number || now - g_scene.last > kWait) {
        g_scene = {scene, number, now, 0, 0};
        char name[160];
        sos_ap_copy_string(reinterpret_cast<uintptr_t>(g.object_name(reinterpret_cast<void*>(uintptr_t(scene)), nullptr)), name, sizeof(name));
        void* at = g.component_transform(reinterpret_cast<void*>(uintptr_t(scene)), nullptr);
        const Vector3 here = Alive(uint64_t(at)) ? g.position(at, nullptr) : Vector3{};
        for (const Skip& one : g.skip_later) {
            if (one.object == name && std::hypot(here.x - one.x, here.y - one.y) < kSameSpot) g_scene.after = uint64_t(one.after);
        }
    }
    g_scene.played += std::min(now - g_scene.last, kLongFrame);
    g_scene.last = now;
    if (!g_scene.after || g_scene.played < g_scene.after) return 0;
    std::memcpy(reinterpret_cast<void*>(uintptr_t(scene + kSceneFade)), &kBlink, sizeof(kBlink));
    g.skip_scene(reinterpret_cast<void*>(uintptr_t(scene)), nullptr);
    char name[160];
    sos_ap_copy_string(reinterpret_cast<uintptr_t>(g.object_name(reinterpret_cast<void*>(uintptr_t(scene)), nullptr)), name, sizeof(name));
    if (sos_ap_read<uint8_t>(scene + kSceneSkipped)) sos_ap_log_note("SCENE_SKIPPED", name, "", int(g_scene.played));
    else Report(name, "a scene could not be skipped");
    return 0;
}

// DialogueSystemController.StartConversation(this, title, ...). A scene that waits for Kratos' hands before it is skipped would already talk
// by then, so its talk never starts.
SOS_CHEAT_SYSV int SceneTalk(SosCheatContext* context, SosCheatVector*) {
    if (!g_scene.after || !g_scene.object || Now() - g_scene.last > kSceneGoesOn) return 0;
    char title[96];
    sos_ap_copy_string(context->rsi, title, sizeof(title));
    sos_ap_log_note("TALK_SKIPPED", title, "", int(g_scene.played));
    return 1;
}

// PlayerHUDMenu.QueueQuestStartNotification, QueueQuestCompletedNotification, WidgetObjectiveStatusNotification.OnObjectiveStatusInfoQueued, and TutorialHUDMenu.OnMicroFlagGained: no banners for the tasks that the skipped story starts, a few seconds each.
// The same for the tutorial cards that a new game marks as seen. What it pays by itself shows its card.
SOS_CHEAT_SYSV int TutorialCard(SosCheatContext*, SosCheatVector*) { return g_new_world && Now() - g_new_world < kFirstPay; }

SOS_CHEAT_SYSV int QuestBanner(SosCheatContext*, SosCheatVector*) { return g_new_world && Now() - g_new_world < kNewWorld; }

// What every player of this seed has from the start.
void GiveStart(uint64_t player, void* flags) {
    for (const Gift& gift : g.start) {
        void* id = g.string_new(gift.id.c_str());
        if (!id) continue;
        if (gift.kind == Kind::kTool) {
            void* owned = g.string_new(kOwned);
            if (!owned || g.has_micro(flags, id, owned, nullptr)) continue;
            GiveTool(player, flags, id, gift.id);
        } else {
            if (g.has_flag(flags, id, nullptr)) continue;
            SetOwnFlag(flags, id, player, gift.id);
        }
        sos_ap_log_note("START", gift.id.c_str(), "", 1);
        sos_ap_save_changed();
    }
}

// MainMenuUtils.RunNewGameDataSetup(player): a new save has just been filled. The story's flags are set as when a save is loaded, so
// nothing of it is rewarded or shown, and the player is taken to where the seed starts.
SOS_CHEAT_SYSV int NewGame(SosCheatContext* context, SosCheatVector*) {
    const uint64_t player = context->rdi;
    void* flags = g.story.empty() || !Alive(player) ? nullptr : g.player_flags(player, nullptr);
    if (!flags) return 0;
    CheckSeed(flags);
    int missing = 0;
    g.quiet = true;
    g_new_world = Now();
    for (const std::string& flag : g.story) {
        void* id = g.string_new(flag.c_str());
        if (id && !g.has_flag(flags, id, nullptr)) g.set_flag(flags, id, player, kAsLoaded, nullptr);
        missing += !id || !g.has_flag(flags, id, nullptr);
    }
    for (const std::string& card : g.seen) {
        void *id = g.string_new(card.c_str()), *seen = g.string_new(kSeen);
        if (id && seen) g.add_micro(flags, id, seen, nullptr);
    }
    g.quiet = false;
    // Tutorial Mode starts at Off in a new run. The player can still switch it on in the settings.
    if (void* settings = g.global_save(nullptr)) *(static_cast<uint8_t*>(settings) + kTutorials) = 0;
    else Report("new game", "Tutorial Mode could not be switched off");
    GiveStart(player, flags);
    if (void *begun = g.string_new(kBegun), *seed = g.string_new(kSeedOf); begun && seed && !g.begins.empty()) {
        g.add_micro(flags, begun, seed, nullptr);
        g_pay_next = Now() + kFirstPay;
    }
    sos_ap_log_note("NEW_WORLD", g.begin.c_str(), "", int(g.story.size()));
    if (missing) Report("new game", "a part of the story could not be skipped");
    if (void* area = g.begin.empty() ? nullptr : g.string_new(g.begin.c_str())) {
        const float at[2] = {g.begin_x, g.begin_y};
        double xy;
        std::memcpy(&xy, at, sizeof(xy));
        g.travel(player, area, xy, 0, kBeginFade, kBeginFade, 1, nullptr, nullptr);
    }
    return 0;
}

// ContainerBehaviour.TryInitAsAlreadyOpened(this, player). Checked every time, so it also mends an older save.
SOS_CHEAT_SYSV int ChestReady(SosCheatContext* context, SosCheatVector*) {
    const uint64_t player = context->rsi;
    if (!player || !sos_ap_read<uint64_t>(player + kNativeObject)) return 0;
    void* flags = g.player_flags(player, nullptr);
    if (!flags) return 0;
    GiveStart(player, flags);
    if (const uint64_t now = Now(); !g_checked || now - g_checked > kAgain) {  // an area has many chests
        g_checked = now;
        CheckSeed(flags);
        Compare(player, flags);
        ApplySteps(player, flags);  // normally on already
        for (const auto& room : g.open) {  // a save from before the puzzles were skipped: the door would stay shut for good
            void *since = g.string_new(room.owner.c_str()), *solved = g.string_new(room.flag.c_str());
            if (!since || !solved || !g.has_flag(flags, since, nullptr) || g.has_flag(flags, solved, nullptr)) continue;
            SetOwnFlag(flags, solved, player, room.flag);
            sos_ap_log_note("ROOM_OPENED", room.flag.c_str(), "on loading", 1);
        }
    }
    return 0;
}

bool Number(const std::string& text, int& value) {
    if (text.empty() || text.size() > 7 || text.find_first_not_of("0123456789") != std::string::npos) return false;
    value = std::atoi(text.c_str());
    return value > 0 && value <= kMaxCount;
}

std::vector<std::string> Split(const std::string& line) {
    std::vector<std::string> parts;
    size_t from = 0;
    for (size_t tab; (tab = line.find('\t', from)) != std::string::npos; from = tab + 1) parts.push_back(line.substr(from, tab - from));
    parts.push_back(line.substr(from));
    return parts;
}

// "table:name@12.5,-3" -> its name and position. False when it is not written like that.
bool ReadPlace(const std::string& key, std::string& name, Place& place) {
    const size_t at = key.rfind('@');
    place.key = key;
    place.set = at != std::string::npos && key.substr(at) == "@flag";
    place.only = at == std::string::npos;
    place.x = place.y = 0;
    name = key.substr(0, at);
    place.passes = name.starts_with("set:");
    const bool flag = name.starts_with("flag:") || place.passes;
    if (!(name.starts_with("table:") || name.starts_with("item:") || name.starts_with("add:") || flag) || (flag && !place.only) || name.size() <= name.find(':') + 1) return false;
    if (place.only || place.set) return true;
    const std::string numbers = key.substr(at + 1);
    int used = 0;
    return numbers.find_first_not_of("0123456789.,-") == std::string::npos &&
           std::sscanf(numbers.c_str(), "%f,%f%n", &place.x, &place.y, &used) == 2 && size_t(used) == numbers.size();
}

bool AddPlace(const std::string& key, const std::string& flag) {
    if (key.starts_with("begin:")) {
        if (key.size() == 6 || flag.empty() || std::find(g.begins.begin(), g.begins.end(), flag) != g.begins.end()) return false;
        g.begins.push_back(flag);
        return true;
    }
    if (key.starts_with("mark:")) {
        const size_t cut = key.find('/');
        return cut != std::string::npos && cut > 5 && cut + 1 < key.size() && !flag.empty() && g.marks.emplace(key.substr(5), flag).second;
    }
    Place place;
    std::string name;
    if (!ReadPlace(key, name, place) || (place.set && flag.empty())) return false;
    place.flag = flag;
    auto& places = g.places[name];
    for (const Place& known : places) {
        if (place.set && known.set && known.flag != flag) continue;
        if (known.key == key || known.only || place.only || known.set || place.set) return false;
    }
    places.push_back(std::move(place));
    return true;
}

bool AddTool(const std::string& flag, const std::string& text) {
    const size_t colon = text.find(':'), second = colon == std::string::npos ? colon : text.find(':', colon + 1);
    if (second == std::string::npos || colon == 0 || second == colon + 1 || second + 1 == text.size() || ToolNamed(flag.c_str()) >= 0) return false;
    Tool tool;
    tool.flag = flag;
    tool.message = text.substr(0, colon);
    tool.card = text.substr(colon + 1, second - colon - 1);
    tool.name = text.substr(second + 1);
    g.tools.push_back(std::move(tool));
    return true;
}

bool AddStep(const std::string& flag, const std::string& text, int number) {
    const int index = ToolNamed(flag.c_str());
    const size_t colon = text.find(':'), second = colon == std::string::npos ? colon : text.find(':', colon + 1);
    if (index < 0 || second == std::string::npos || colon == 0 || second == colon + 1 || second + 1 == text.size()) return false;
    auto& steps = g.tools[size_t(index)].steps;
    const std::string mine = text.substr(0, colon);
    if (size_t(number) != steps.size() + 1 || StepNamed(mine.c_str()) >= 0 || ToolNamed(mine.c_str()) >= 0) return false;
    Tool::Step step;
    step.flag = mine;
    step.card = text.substr(colon + 1, second - colon - 1);
    step.text = text.substr(second + 1);
    steps.push_back(std::move(step));
    return true;
}

bool AddWith(const std::string& owner, const std::string& flag) {
    if (Named(owner.c_str()) < 0 || Named(flag.c_str()) >= 0) return false;
    if (std::any_of(g.with.begin(), g.with.end(), [&](const auto& one) { return one.flag == flag; })) return false;
    g.with.push_back({owner, flag});
    return true;
}

bool AddChain(const std::string& name, const std::string& member, int number) {
    const size_t colon = name.find(':');
    if (colon == std::string::npos || colon == 0 || colon + 1 == name.size() || Named(member.c_str()) < 0) return false;
    const std::string id = name.substr(0, colon);
    if (Named(id.c_str()) >= 0) return false;
    for (const auto& chain : g.chains) {
        if (std::count(chain.members.begin(), chain.members.end(), member)) return false;
    }
    if (number == 1 && !ChainNamed(id)) g.chains.push_back({id, name.substr(colon + 1), {}});
    if (g.chains.empty() || g.chains.back().id != id || size_t(number) != g.chains.back().members.size() + 1) return false;
    g.chains.back().members.push_back(member);
    return true;
}

bool AddName(const std::string& flag, const std::string& text) {
    const size_t colon = text.find(':');
    return colon != std::string::npos && colon != 0 && colon + 1 < text.size() &&
           g.names.try_emplace(flag, text.substr(0, colon), text.substr(colon + 1)).second;
}

// `combine <flag> <item>:<part>,<part>..`
bool AddCombine(const std::string& flag, const std::string& text) {
    const size_t colon = text.find(':');
    if (flag.empty() || !colon || colon == std::string::npos) return false;
    decltype(g.combines)::value_type one{flag, text.substr(0, colon), {}};
    for (size_t at = colon + 1, end; at <= text.size(); at = end + 1) {
        end = std::min(text.find(',', at), text.size());
        if (end == at) return false;
        one.parts.push_back(text.substr(at, end - at));
        if (one.parts.back() == "flag:") return false;
    }
    if (one.parts.size() < 2) return false;
    g.combines.push_back(std::move(one));
    return true;
}

bool AddLock(const std::string& flag, const std::string& text) {
    Lock lock{flag, "", 0, 0, 0, {}};
    int used = 0;
    if (std::sscanf(text.c_str(), "%f,%f:%n", &lock.x, &lock.y, &used) != 2 || !used || size_t(used) >= text.size()) return false;
    lock.text = text.substr(size_t(used));
    g.locks.push_back(std::move(lock));
    return true;
}

// Three texts with : between them
bool Three(const std::string& text, std::string (&out)[3]) {
    const size_t one = text.find(':'), two = one == std::string::npos ? one : text.find(':', one + 1);
    if (two == std::string::npos || !one || two == one + 1 || two + 1 == text.size() || text.find(':', two + 1) != std::string::npos) return false;
    out[0] = text.substr(0, one);
    out[1] = text.substr(one + 1, two - one - 1);
    out[2] = text.substr(two + 1);
    return true;
}

// `ignore <object> <flag>:<place>:<needed flag, or *>`
bool AddIgnore(const std::string& object, const std::string& text) {
    std::string part[3];
    if (!Three(text, part)) return false;
    g.ignores.push_back({object, part[0], part[1], part[2]});
    return true;
}

// `leave <object> <flag>:<place>`
bool AddLeave(const std::string& object, const std::string& text) {
    const size_t mid = text.find(':');
    if (object.empty() || !mid || mid == std::string::npos || mid + 1 == text.size() || text.find(':', mid + 1) != std::string::npos) return false;
    g.leaves.push_back({object, text.substr(0, mid), text.substr(mid + 1)});
    return true;
}

// `show <object> <flag>:<parent>/<child>:<place>`: when the object looks at the flag, the child of another object is switched on
bool AddShow(const std::string& object, const std::string& text) {
    std::string part[3];
    if (!Three(text, part)) return false;
    const size_t cut = part[1].rfind('/');
    if (cut == std::string::npos || !cut || cut + 1 == part[1].size()) return false;
    g.shows.push_back({object, part[0], part[1].substr(0, cut), part[1].substr(cut + 1), part[2]});
    return true;
}

bool AddAltar(const std::string& flag, const std::string& text) {
    float x = 0, y = 0;
    int used = 0;
    if (std::sscanf(text.c_str(), "%f,%f%n", &x, &y, &used) != 2 || size_t(used) != text.size()) return false;
    g.altars.push_back({flag, x, y});
    return true;
}

// `hide <object> <flag>:<place, or *>`, and `:<child>` after it for only a part
bool AddHide(const std::string& object, const std::string& text) {
    std::string part[3];
    if (!Three(text, part)) {
        const size_t colon = text.find(':');
        if (colon == std::string::npos || !colon || colon + 1 == text.size() || text.find(':', colon + 1) != std::string::npos) return false;
        part[0] = text.substr(0, colon), part[1] = text.substr(colon + 1), part[2].clear();
    }
    g.hides.push_back({object, part[0], part[1], part[2]});
    return true;
}

// `skip * -` or `skip <object> <x>,<y>`
bool AddSkip(const std::string& object, const std::string& text, int after) {
    if (object == "*") return !g.skips && text == "-" && (g.skips = true);
    Skip skip{object, 0, 0, after};
    int used = 0;
    if (std::sscanf(text.c_str(), "%f,%f%n", &skip.x, &skip.y, &used) != 2 || size_t(used) != text.size()) return false;
    g.skip_later.push_back(std::move(skip));
    return true;
}

// Every tenth of a second: is the player where the camera or a wall of a boss fight leaves him stuck? He is there for a moment first, so that
// the change of area that brought him is over. Then the game's own change of area, black in between, puts him where the fight begins.
void PullIn(uint64_t controller) {
    const uint64_t now = Now();
    if (g.pulls.empty() || now - g_pull_looked < kPullLook || (g_pulled && now - g_pulled < kPullAgain)) return;
    g_pull_looked = now;
    if (!Alive(controller) || sos_ap_read<int32_t>(controller + kSosApPlayerIndex) != 0) return;
    void* pawn = g.pawn(controller, nullptr);
    void* flags = Alive(uint64_t(pawn)) && g.is_player(pawn, nullptr) ? g.player_flags(uint64_t(pawn), nullptr) : nullptr;
    void* body = flags ? g.object_transform(pawn, nullptr) : nullptr;
    if (!Alive(uint64_t(body))) return;
    const Vector3 at = g.position(body, nullptr);
    for (const auto& one : g.pulls) {
        if (at.x < one.box[0] || at.y < one.box[1] || at.x > one.box[2] || at.y > one.box[3]) continue;
        int32_t scene = g.active_scene(nullptr);
        char area[96];
        sos_ap_copy_string(reinterpret_cast<uintptr_t>(g.scene_name(&scene, nullptr)), area, sizeof(area));
        void* until = one.area == area ? g.string_new(one.flag.c_str()) : nullptr;
        if (!until || g.has_flag(flags, until, nullptr)) continue;
        if (!g_pull_since) g_pull_since = now;
        if (now - g_pull_since < kPullWait) return;
        void* name = g.string_new(one.area.c_str());
        if (!name) return;
        const float to[2] = {one.x, one.y};
        double xy;
        std::memcpy(&xy, to, sizeof(xy));
        g_pull_since = 0;
        g_pulled = now;
        sos_ap_log_note("PULLED_IN", one.area.c_str(), one.flag.c_str(), 1);
        g.travel(uint64_t(pawn), name, xy, 0, kBeginFade, kBeginFade, 1, nullptr, nullptr);
        return;
    }
    g_pull_since = 0;
}

bool AddPull(const std::string& area, const std::string& text) {
    const size_t colon = text.find(':');
    if (area.empty() || !colon || colon == std::string::npos) return false;
    decltype(g.pulls)::value_type one{area, text.substr(0, colon), {}, 0, 0};
    int used = 0;
    const char* rest = text.c_str() + colon + 1;
    if (std::sscanf(rest, "%f,%f,%f,%f:%f,%f%n", &one.box[0], &one.box[1], &one.box[2], &one.box[3], &one.x, &one.y, &used) != 6 || rest[used]) return false;
    // The spot itself must be outside, or he would be taken there again and again.
    if (one.box[0] >= one.box[2] || one.box[1] >= one.box[3] || (one.x >= one.box[0] && one.x <= one.box[2] && one.y >= one.box[1] && one.y <= one.box[3])) return false;
    g.pulls.push_back(one);
    return true;
}

bool AddStay(const std::string& flag, const std::string& text) {
    const size_t at = text.find('@');
    if (at == std::string::npos || at == 0) return false;
    Stay stay{flag, text.substr(0, at), "", 0, 0, 0};
    int used = 0;
    if (std::sscanf(text.c_str() + at + 1, "%f,%f:%n", &stay.x, &stay.y, &used) != 2 || !used || at + 1 + size_t(used) >= text.size()) return false;
    stay.text = text.substr(at + 1 + size_t(used));
    g.stays.push_back(std::move(stay));
    return true;
}

bool AddShop(const std::string& flag, const std::string& text) {
    const size_t colon = text.find(':'), bar = text.rfind('|');
    if (colon == std::string::npos || !colon || bar == std::string::npos || bar < colon + 2 || bar + 1 == text.size()) return false;
    return g.shops.try_emplace(flag, decltype(g.shops)::mapped_type{kShopPlace + flag, text.substr(0, colon), text.substr(colon + 1, bar - colon - 1), text.substr(bar + 1)}).second;
}

bool AddBegin(const std::string& area, const std::string& text) {
    int used = 0;
    if (!g.begin.empty() || std::sscanf(text.c_str(), "%f,%f%n", &g.begin_x, &g.begin_y, &used) != 2 || size_t(used) != text.size()) return false;
    g.begin = area;
    return true;
}

void Clear() {
    g.name.clear();
    g.seed.clear();
    g.places.clear();
    g.keep.clear();
    g.start.clear();
    g.tools.clear();
    g.names.clear();
    g.with.clear();
    g.chains.clear();
    g.open.clear();
    g.locks.clear();
    g.stays.clear();
    g.ignores.clear();
    g.shows.clear();
    g.altars.clear();
    g.hides.clear();
    g.shops.clear();
    g.prices.clear();
    g.limits.clear();
    g.combines.clear();
    g.orbs = 1;
    g_entries.clear();
    g.pretends.clear();
    g.leaves.clear();
    g.pulls.clear();
    g_pull_looked = g_pull_since = g_pulled = 0;
    g_pretending = nullptr;
    g_unlocked = -1;
    g.blocked.clear();
    g.skips = false;
    g.skip_later.clear();
    g_scene = {};
    g.seen.clear();
    g.begins.clear();
    g.marks.clear();
    g_marked.clear();
    g_pay_next = 0;
    for (Asked& one : g_ignored) one = {};
    g.story.clear();
    g.begin.clear();
    for (Asked& one : g_usable) one = {};
    for (Asked& one : g_asked) one = {};
    for (Asked& one : g_progress) one = {};
}

// Fills g. Returns the seed's name, or an empty text and the reason: a file with one bad line is not used at all.
std::string ReadSeed(const char* path, const std::string& version, std::string& why) {
    std::ifstream file(path);
    std::string line, name;
    Clear();
    if (!std::getline(file, line)) {
        why = std::string("the seed file cannot be read: ") + path;
        return "";
    }
    const auto fail = [&](const std::string& reason) {
        Clear();
        why = reason;
        return std::string();
    };
    for (int number = 1;; ++number) {
        if (!line.empty() && line.back() == '\r') line.pop_back();
        const auto parts = Split(line);
        int count = 0;
        bool good = parts.size() == 4 && !parts[0].empty() && !parts[1].empty() && !parts[2].empty();
        if (good && number == 1) {
            good = parts[0] == "sos-seed" && !parts[3].empty();
            if (good && parts[1] != "2") return fail("the seed file is in another format; make a new one");
            if (good && parts[2] != version) return fail("the seed is for game version " + parts[2]);
            name = parts[3];
        } else if (good) {
            good = Number(parts[3], count);
            const Gift gift{parts[1] == "flag" ? Kind::kFlag : parts[1] == "tool" ? Kind::kTool : Kind::kItem, parts[2], count};
            if (parts[0] == "place") good = good && AddPlace(parts[2], parts[1]);
            else if (parts[0] == "keep") good = good && (parts[1].find(':') == std::string::npos ? g.keep.insert(parts[1]).second : AddPlace(parts[1], ""));
            else if (parts[0] == "name") good = good && AddName(parts[1], parts[2]);
            else if (parts[0] == "lock") good = good && AddLock(parts[1], parts[2]);
            else if (parts[0] == "stay") good = good && AddStay(parts[1], parts[2]);
            else if (parts[0] == "show") good = good && AddShow(parts[1], parts[2]);
            else if (parts[0] == "altar") good = good && AddAltar(parts[1], parts[2]);
            else if (parts[0] == "hide") good = good && AddHide(parts[1], parts[2]);
            else if (parts[0] == "shop") good = good && AddShop(parts[1], parts[2]);
            else if (parts[0] == "price") good = good && g.prices.try_emplace(parts[1], decltype(g.prices)::mapped_type{parts[2], count}).second;
            else if (parts[0] == "limit") good = good && parts[2] == "-" && count > 0 && g.limits.try_emplace(parts[1], count).second;
            else if (parts[0] == "combine") good = good && AddCombine(parts[1], parts[2]);
            else if (parts[0] == "orbs") good = good && count >= 10 && count <= 10000, g.orbs = float(count) / 100;  // in hundredths
            else if (parts[0] == "block") good = good && parts[2] == "-" && g.blocked.insert(parts[1]).second;
            else if (parts[0] == "skip") good = good && AddSkip(parts[1], parts[2], count);
            else if (parts[0] == "calm") {}  // an old seed
            else if (parts[0] == "seen") g.seen.push_back(parts[1]);
            else if (parts[0] == "pretend") g.pretends[parts[1]].insert(parts[2]);
            else if (parts[0] == "pull") good = good && AddPull(parts[1], parts[2]);
            else if (parts[0] == "leave") good = good && AddLeave(parts[1], parts[2]);
            else if (parts[0] == "ignore") good = good && AddIgnore(parts[1], parts[2]);
            else if (parts[0] == "tool") good = good && AddTool(parts[1], parts[2]);
            else if (parts[0] == "story") g.story.push_back(parts[1]);
            else if (parts[0] == "begin") good = good && AddBegin(parts[1], parts[2]);
            else if (parts[0] == "open") good = good && !parts[1].empty() && !parts[2].empty() && parts[1] != parts[2], g.open.push_back({parts[1], parts[2]});
            else if (parts[0] == "with") good = good && AddWith(parts[1], parts[2]);
            else if (parts[0] == "chain") good = good && AddChain(parts[1], parts[2], count);
            else if (parts[0] == "step") good = good && AddStep(parts[1], parts[2], count);
            else if (parts[1] != "item" && parts[1] != "flag" && parts[1] != "tool") good = false;
            else if (parts[0] == kStart) good = good && gift.kind != Kind::kItem, g.start.push_back(gift);
            else g.seed[parts[0]].push_back(gift);
        }
        if (!good) return fail("line " + std::to_string(number) + " of the seed file is wrong");
        if (!std::getline(file, line)) break;
    }
    if (g.seed.empty()) return fail("the seed file has no places");
    for (const auto& altar : g.altars) {
        if (!g.seed.contains(altar.flag)) return fail("the seed file has nothing for " + altar.flag);
    }
    for (const auto& [thing, all] : g.places) {
        for (const Place& place : all) {
            if (!place.flag.empty() && !g.seed.contains(place.flag)) return fail("the seed file has nothing for " + place.flag);
        }
    }
    for (const auto& [flag, shop] : g.shops) {
        if (!g.places.contains("flag:" + shop.place)) return fail("the seed file has no place for " + shop.place);
    }
    for (const std::string& flag : g.begins) {
        if (!g.seed.contains(flag)) return fail("the seed file has nothing for " + flag);
        if (g.story.empty()) return fail("the seed file pays for a story that is not over");
    }
    for (const auto& [mark, flag] : g.marks) {
        if (!g.seed.contains(flag)) return fail("the seed file has nothing for " + flag);
    }
    const auto unknown = [](const Gift& gift) { return gift.kind == Kind::kTool && ToolNamed(gift.id.c_str()) < 0; };
    bool strange = std::any_of(g.start.begin(), g.start.end(), unknown);
    for (const auto& [flag, gifts] : g.seed) strange |= std::any_of(gifts.begin(), gifts.end(), [&](const Gift& gift) { return unknown(gift) && !ChainNamed(gift.id); });
    if (strange) return fail("the seed file gives a tool that it does not describe");
    if (std::any_of(g.story.begin(), g.story.end(), [](const std::string& flag) { return g.seed.contains(flag); })) return fail("the seed file starts with a place that is done");
    g.name = name;
    return name;
}

} // namespace

bool sos_ap_swap_flag_set(uint64_t flag, uint64_t player, int change) {
    if (g.seed.empty() || change != 0) return false;
    char key[165] = "flag:";
    char* id = key + 5;
    sos_ap_copy_string(flag, id, sizeof(key) - 5);
    // What comes with a tool or an upgrade waits until the player has that: its scene or its altar would give it for nothing.
    for (const auto& one : g.with) {
        if (one.flag != id || g.giving || !Alive(player)) continue;
        void* flags = g.player_flags(player, nullptr);
        if (!flags || Owns(flags, Named(one.owner.c_str())) != 0) break;
        sos_ap_log_note("HELD_BACK", id, one.owner.c_str(), 0);
        return true;
    }
    if (!g.giving && g.blocked.contains(id)) {
        sos_ap_log_note("BLOCKED", id, "", 0);
        return true;
    }
    // The puzzle that closes the room after this scene is skipped.
    for (const auto& room : g.open) {
        if (room.owner != id || g.giving || !Alive(player)) continue;
        void* flags = g.player_flags(player, nullptr);
        void *solved = g.string_new(room.flag.c_str()), *any = g.string_new("any"), *seed = g.string_new(kSeedOf);
        if (!flags || !solved || !any || !seed || !g.has_micro(flags, any, seed, nullptr) || g.has_flag(flags, solved, nullptr)) continue;
        SetOwnFlag(flags, solved, player, room.flag);
        sos_ap_log_note("ROOM_OPENED", room.flag.c_str(), id, 1);
    }
    if (const auto place = g.places.find(key); place != g.places.end() && !g.giving) {
        Pay(player, 0, place->second.front().flag, "SWAPPED");
        return true;
    }
    if (std::string passes = std::string("set:") + id; g.places.contains(passes) && !g.giving && Alive(player)) {
        Pay(player, 0, g.places[passes].front().flag, "SWAPPED");
        return false;
    }
    // The last thing that something made of parts was waiting for.
    if (const std::string deed = std::string("flag:") + id; !g.giving && Alive(player) && std::any_of(g.combines.begin(), g.combines.end(), [&](const auto& one) { return std::count(one.parts.begin(), one.parts.end(), deed); })) {
        void *flags = g.player_flags(player, nullptr), *wallet = g.wallet(reinterpret_cast<void*>(uintptr_t(player)), nullptr);
        if (flags && wallet) CombineParts(player, flags, wallet, {}, id);
    }
    if (!g.seed.contains(id)) return false;
    g_recent[g_recent_next++ % std::size(g_recent)] = {id, Now()};
    if (!Alive(player)) return false;
    for (Waiting& waiting : g_waiting) {
        uint64_t until = waiting.until.load(std::memory_order_acquire);
        if (!until || std::find(waiting.flags.begin(), waiting.flags.end(), id) == waiting.flags.end()) continue;
        // The writer thread may have given up on it just now; the save still tells later, but this is sooner.
        waiting.until.compare_exchange_strong(until, 0, std::memory_order_acq_rel);
        Pay(player, 0, id, "SWAPPED");
        return false;
    }
    return false;
}

bool sos_ap_swap_hides_card(uint64_t flags, uint64_t flag, uint64_t category) {
    if ((g.tools.empty() && g.names.empty()) || !flags) return false;
    char text[160];
    sos_ap_copy_string(category, text, sizeof(text));
    if (std::strcmp(text, kSeen)) return false;
    sos_ap_copy_string(flag, text, sizeof(text));
    for (Tool& tool : g.tools) {
        if (!Among(tool.card, text) || Owns(reinterpret_cast<void*>(uintptr_t(flags)), tool) != 0) continue;
        sos_ap_log_note("MESSAGE_HIDDEN", tool.flag.c_str(), text, 0);
        return true;
    }
    for (const auto& [id, named] : g.names) {
        if (named.card != text || g.giving) continue;
        void *mine = reinterpret_cast<void*>(uintptr_t(flags)), *name = g.string_new(id.c_str()), *any = g.string_new("any"), *seed = g.string_new(kSeedOf);
        if (!name || !any || !seed || !g.has_micro(mine, any, seed, nullptr) || g.has_flag(mine, name, nullptr)) continue;
        sos_ap_log_note("MESSAGE_HIDDEN", id.c_str(), text, 0);
        return true;
    }
    return false;
}

void sos_ap_swap_marked(uint64_t flag, uint64_t category) {
    if (g.marks.empty() || g.giving) return;
    char text[160];
    sos_ap_copy_string(category, text, sizeof(text));
    const std::string kind = text;
    sos_ap_copy_string(flag, text, sizeof(text));
    const auto found = g.marks.find(kind + "/" + text);
    // The game sets such a mark each time; only the first one is news.
    if (found != g.marks.end() && std::find(g_marked.begin(), g_marked.end(), found->second) == g_marked.end()) g_marked.push_back(found->second);
}

void sos_ap_swap_tick(uint64_t controller) {
    PullIn(controller);
    if (g.seed.empty() || (g_marked.empty() && !(g_pay_next && Now() >= g_pay_next))) return;
    if (!Alive(controller) || sos_ap_read<int32_t>(controller + kSosApPlayerIndex) != 0) return;
    void* pawn = g.pawn(controller, nullptr);
    const uint64_t player = reinterpret_cast<uintptr_t>(pawn);
    void* flags = Alive(player) && g.is_player(pawn, nullptr) ? g.player_flags(player, nullptr) : nullptr;
    if (!flags) return;
    void* category = g.string_new(kGiven);
    for (const std::string& place : g_marked) {
        if (!Given(flags, place, category)) Pay(player, 0, place, "SWAPPED");
    }
    g_marked.clear();
    if (!g_pay_next || Now() < g_pay_next) return;
    // One after the other, so that each one is seen. Another save than the new game's may have been loaded in the meantime.
    void *begun = g.string_new(kBegun), *seed = g.string_new(kSeedOf);
    g_pay_next = 0;
    if (!begun || !seed || !g.has_micro(flags, begun, seed, nullptr)) return;
    for (const std::string& place : g.begins) {
        if (Given(flags, place, category)) continue;
        Pay(player, 0, place, "SWAPPED");
        if (Given(flags, place, category)) g_pay_next = Now() + kNextPay;  // if not, it is tried again when an area loads
        return;
    }
}

void sos_ap_swap_quiet(bool quiet) { g.quiet = quiet; }

const char* sos_ap_swap_give(uint64_t player, const char* kind, const char* id, int count) {
    if (g.seed.empty()) return "no seed is loaded";
    if (!Alive(player) || count < 1) return "nobody to give it to, or nothing";
    const std::string what = kind;
    if (what != "item" && what != "flag" && what != "tool") return "item, flag or tool";
    if (what == "tool" && ToolNamed(id) < 0 && !ChainNamed(id)) return "the seed does not describe this tool";
    static std::string failed;
    const char* missing = Give(player, 0, {{what == "item" ? Kind::kItem : what == "flag" ? Kind::kFlag : Kind::kTool, id, count}});
    return missing ? (failed = missing).c_str() : nullptr;
}

void sos_ap_swap_watch() {
    for (Waiting& waiting : g_waiting) {
        uint64_t until = waiting.until.load(std::memory_order_acquire);
        if (!until || Now() < until) continue;
        const std::string id = waiting.id;
        if (waiting.until.compare_exchange_strong(until, 0, std::memory_order_acq_rel)) {
            sos_ap_log_problem("a reward was held back: its place is not clear", id.c_str());
        }
    }
}

int sos_ap_swap_install(uint8_t* image, uint64_t size, const SosApBuild& build, uint8_t* stubs, std::string& why) {
    const char* path = std::getenv("SOS_AP_SEED");
    if (!path || !*path) return 0;
    const std::string key = build.build, name = ReadSeed(path, key.substr(key.find('-') + 1), why);
    if (name.empty()) return 0;
    const SosCheatBuild* cheats = sos_cheat_build(build.build);
    const int needed[] = {-1, SOS_CHEAT_FN_TRY_GET_WALLET, SOS_CHEAT_FN_ITEM_BY_ID, SOS_CHEAT_FN_WALLET_ADD,
                          SOS_CHEAT_FN_GET_GAME_OBJECT, SOS_CHEAT_FN_IS_PLAYER, SOS_CHEAT_FN_TRANSFORM_OF, SOS_CHEAT_FN_OBJECT_NAME};
    const char* reason = "the item functions are unknown";
    if (!cheats || !sos_cheat_functions_verify(image, size, cheats, needed, std::size(needed), &reason)) {
        why = reason;
        return 0;
    }
    for (const SosCheatFunction& function : build.functions) {
        if (!sos_ap_function_matches(image, size, function)) {
            why = "a game function the swap calls does not match";
            return 0;
        }
    }
    size_t bridges = 0;
    static_assert(size_t(AP_FN_COUNT) + size_t(SOS_CHEAT_FN_COUNT) < kSosApBridges);
    const auto bridge = [&](uint32_t function) {
        return sos_ap_bridge(stubs + AP_SWAP_COUNT * SOS_CHEAT_STUB_SIZE + kSosApBridgeBytes * bridges++, image + function);
    };
    const auto at = [&](int function) { return bridge(build.functions[function].begin); };
    g.image = image;
    g.routine = build.swap[AP_SWAP_CHEST_ROUTINE].method;
    g.module = {build.functions[AP_FN_GRANT_MODULE].begin, build.functions[AP_FN_GRANT_MODULE].end};
    g.level_check = {build.functions[AP_FN_LEVEL_CHECK].begin, build.functions[AP_FN_LEVEL_CHECK].end};
    g.can_use = build.swap[AP_SWAP_CAN_USE].method;
    g.use = build.swap[AP_SWAP_USE].method;
    g.altar_check = {build.functions[AP_FN_ALTAR_CHECK].begin, build.functions[AP_FN_ALTAR_CHECK].end};
    for (size_t i = 0; i < std::size(g.offers); ++i) {
        const SosCheatFunction& offer = build.functions[size_t(AP_FN_OFFER_PAY) + i];
        g.offers[i] = {offer.begin, offer.end};
    }
    static_assert(AP_FN_OFFER_EVENTS == AP_FN_OFFER_PAY + 6);
    g.load_flag = reinterpret_cast<LoadFlag>(at(AP_FN_LOAD_FLAG));
    g.on_unlock = reinterpret_cast<OnUnlock>(at(AP_FN_ON_UNLOCK));
    g.loadout = reinterpret_cast<Loadout>(at(AP_FN_LOADOUT));
    g.refresh_stats = reinterpret_cast<RefreshStats>(at(AP_FN_REFRESH_STATS));
    g.clone = reinterpret_cast<Clone>(at(AP_FN_CLONE));
    g.set_name = reinterpret_cast<SetName>(at(AP_FN_SET_NAME));
    g.set_hide_flags = reinterpret_cast<SetInt>(at(AP_FN_SET_HIDE_FLAGS));
    g.put_reference = reinterpret_cast<PutReference>(at(AP_FN_PUT_REFERENCE));
    g.player1 = reinterpret_cast<Player1>(at(AP_FN_PLAYER1));
    g.global_save = reinterpret_cast<Player1>(at(AP_FN_GLOBAL_SAVE));
    g.gear_database = reinterpret_cast<GearDatabase>(at(AP_FN_GEAR_DATABASE));
    g.gear_by_flag = reinterpret_cast<GearByFlag>(at(AP_FN_GEAR_BY_FLAG));
    g.entry_bought = reinterpret_cast<CallOn>(at(AP_FN_ENTRY_BOUGHT));
    g.shop_card_closed = reinterpret_cast<CallOn>(at(AP_FN_SHOP_CARD_CLOSED));
    g.shop_reset_list = reinterpret_cast<CallOn>(at(AP_FN_SHOP_RESET_LIST));
    g.has_effect = reinterpret_cast<HasEffect>(at(AP_FN_HAS_EFFECT));
    g.container_flag = reinterpret_cast<ContainerFlag>(at(AP_FN_CONTAINER_FLAG));
    g.player_flags = reinterpret_cast<PlayerFlags>(at(AP_FN_PLAYER_FLAGS));
    g.set_flag = reinterpret_cast<SetFlag>(at(AP_FN_SET_FLAG));
    g.has_flag = reinterpret_cast<HasFlag>(at(AP_FN_HAS_FLAG));
    g.has_micro = reinterpret_cast<HasMicroFlag>(at(AP_FN_HAS_MICRO));
    g.add_micro = reinterpret_cast<AddMicroFlag>(at(AP_FN_ADD_MICRO));
    g.give_item = reinterpret_cast<GiveItem>(at(AP_FN_GIVE_ITEM));
    g.emit_orbs = reinterpret_cast<EmitOrbs>(at(AP_FN_EMIT_ORBS));
    g.set_active = reinterpret_cast<SetActive>(at(AP_FN_SET_ACTIVE));
    g.skip_scene = reinterpret_cast<SkipScene>(at(AP_FN_SKIP_SCENE));
    g.active_scene = reinterpret_cast<ActiveScene>(at(AP_FN_ACTIVE_SCENE));
    g.scene_name = reinterpret_cast<NameOfScene>(at(AP_FN_SCENE_NAME));
    g.find_child = reinterpret_cast<FindChild>(at(AP_FN_FIND_CHILD));
    g.find_active = reinterpret_cast<FindActive>(at(AP_FN_FIND_ACTIVE));
    g.find_part = reinterpret_cast<FindChild>(at(AP_FN_FIND_PART));
    g.enable_part = reinterpret_cast<SetActive>(at(AP_FN_ENABLE_PART));
    g.position = reinterpret_cast<Position>(at(AP_FN_POSITION));
    g.object_transform = reinterpret_cast<ObjectTransform>(at(AP_FN_OBJECT_TRANSFORM));
    g.travel = reinterpret_cast<Travel>(at(AP_FN_TRAVEL));
    g.pawn = reinterpret_cast<PawnOf>(at(AP_FN_PAWN_OBJECT));
    const auto cheat = [&](int function) { return bridge(cheats->functions[function].begin); };
    g.string_new = reinterpret_cast<decltype(g.string_new)>(bridge(cheats->string_new));
    g.game_object = reinterpret_cast<decltype(g.game_object)>(cheat(SOS_CHEAT_FN_GET_GAME_OBJECT));
    g.wallet = reinterpret_cast<decltype(g.wallet)>(cheat(SOS_CHEAT_FN_TRY_GET_WALLET));
    g.item_by_id = reinterpret_cast<decltype(g.item_by_id)>(cheat(SOS_CHEAT_FN_ITEM_BY_ID));
    g.wallet_add = reinterpret_cast<decltype(g.wallet_add)>(cheat(SOS_CHEAT_FN_WALLET_ADD));
    g.is_player = reinterpret_cast<decltype(g.is_player)>(cheat(SOS_CHEAT_FN_IS_PLAYER));
    g.component_transform = reinterpret_cast<ObjectTransform>(cheat(SOS_CHEAT_FN_TRANSFORM_OF));
    g.object_name = reinterpret_cast<ObjectName>(cheat(SOS_CHEAT_FN_OBJECT_NAME));
    const SosApHook hooks[AP_SWAP_COUNT] = {{"CHEST_ROUTINE", ChestRoutine, false}, {"GRANT_TABLE", GrantTable, true},
                                            {"CHEST_READY", ChestReady, false},     {"GRANT_MODULE", GrantModule, false},
                                            {"ADD_ITEM_MODULE", AddItemModule, true}, {"WALLET_MODULE", WalletModule, true},
                                            {"TRAVEL_BLOCK", TravelBlock, false},
                                            {"TRAVEL_ASKED", TravelAsked, true},     {"ASK_FLAG", AskFlag, true},
                                            {"ASK_FLAG_NAME", AskFlagName, true},    {"HAS_TOOL", HasTool, true},
                                            {"LEVEL_FLAG", LevelFlag, true},         {"COUNT_FLAGS", CountFlags, true},
                                            {"MENU_FIRST_BUST", MenuFirst, false},   {"MENU_FIRST_WEAPON", MenuFirst, false},
                                            {"MENU_BUSTS", MenuAll, false},          {"MENU_WEAPONS", MenuAll, false},
                                            {"ASK_FLAG_V2", AskFlagV2, true},        {"JUG_METER", JugMeter, false},
                                            {"UNLOCK_ADDED", UnlockAdded, false},    {"EQUIP", Equip, true},
                                            {"MANA_BAR", ManaBar, true},             {"MANA_FLAG", ManaFlag, false},
                                            {"ANY_WEAPON", HasWeapon, true},
                                            {"SKILL_PAGE", SkillPage, false},        {"SKILL_NODE", SkillNode, false},
                                            {"FLAG_EFFECT", FlagEffect, false},      {"REAPPLY", Reapply, false},
                                            {"UPGRADE_LEVEL", UpgradeLevel, true},   {"UPGRADE_CARD", UpgradeCard, true},
                                            {"GET_MESSAGE", ToolMessage, true},
                                            {"BIG_CARD", MajorCard, true},           {"TAKEOVER_CARD", TakeoverCard, true},
                                            {"ORB_VALUE", OrbValue, false},          {"TROPHY", Trophy, true},
                                            {"CAN_USE", CanUse, true},               {"USE", Use, true},
                                            {"CAN_USE_FLAGGED", CanUse, true},       {"USE_FLAGGED", Use, true},
                                            {"CAN_OPEN", CanUse, true},              {"OPEN", Use, true},
                                            {"NEW_GAME", NewGame, false},            {"LEVEL_TOGGLE", LevelToggle, true},
                                            {"SCENE_FRAME", SceneFrame, false},      {"SCENE_TALK", SceneTalk, true},
                                            {"SETTING", Setting, true},              {"SKIP_CLIP", SkipClip, false},
                                            {"SKIP_RING", SkipRing, false},          {"TUTORIAL_CARD", TutorialCard, true},
                                            {"QUEST_BANNER", QuestBanner, true},
                                            {"QUEST_END_BANNER", QuestBanner, true},
                                            {"OBJECTIVE_BANNER", QuestBanner, true},
                                            {"SHOP_OPEN", ShopFront, false},         {"SHOP_DRAW", ShopFront, false},
                                            {"SHOP_ENTRY", ShopEntry, false},        {"SHOP_ENTRY_GONE", ShopEntryGone, false},
                                            {"PEDESTAL", Pedestal, false}};
    const int installed = sos_ap_install_hooks(image, size, build.swap, kSosApSwapNames, hooks, AP_SWAP_COUNT, stubs, why);
    size_t places = 0;
    for (const auto& [thing, all] : g.places) {
        for (const Place& place : all) places += !place.flag.empty();
    }
    places += g.begins.size() + g.marks.size();
    if (installed > 0) why = "seed " + name + ", " + std::to_string(g.seed.size()) + " places, " + std::to_string(places) + " outside of chests";
    else Clear();
    return installed;
}
