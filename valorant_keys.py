import os
import json

CONFIG_BASE = os.path.join(os.environ["LOCALAPPDATA"], "VALORANT", "Saved", "Config")
OUTPUT_FILE = "valorant_keybinds.json"

DEFAULTS = {
    "MoveForward":              ("Move Forward",        "W",               ""),
    "MoveBackward":             ("Move Backward",       "S",               ""),
    "MoveLeft":                 ("Strafe Left",         "A",               ""),
    "MoveRight":                ("Strafe Right",        "D",               ""),
    "Jump":                     ("Jump",                "SpaceBar",        ""),
    "Crouch":                   ("Crouch",              "LeftControl",     ""),
    "Walk":                     ("Walk",                "LeftShift",       ""),
    "PrimaryFire":              ("Shoot",               "LeftMouseButton", ""),
    "AltFire":                  ("ADS",                 "RightMouseButton",""),
    "Reload":                   ("Reload",              "R",               ""),
    "Interact":                 ("Interact / Plant",    "F",               ""),
    "DropEquipment":            ("Drop Weapon",         "G",               ""),
    "EquipPrimaryWeapon":       ("Equip Primary",       "1",               ""),
    "EquipSecondaryWeapon":     ("Equip Secondary",     "2",               ""),
    "EquipMelee":               ("Equip Knife",         "3",               ""),
    "EquipSpike":               ("Equip Spike",         "4",               ""),
    "QuickEquipBestGun":        ("Quick Equip Best",    "Z",               ""),
    "Activate_Ability1":        ("Ability 1",           "C",               ""),
    "Activate_Ability2":        ("Ability 2",           "Q",               ""),
    "Activate_Ability3":        ("Ability 3",           "E",               ""),
    "Activate_GrenadeAbility":  ("Grenade Ability",     "C",               ""),
    "Activate_UltimateAbility": ("Ultimate",            "X",               ""),
    "Activate_Ultimate":        ("Ultimate (alt)",      "X",               ""),
    "OpenBuyMenu":              ("Buy Menu",            "B",               ""),
    "ShowScoreboard":           ("Scoreboard",          "Tab",             ""),
    "ShowMap":                  ("Map",                 "M",               ""),
    "Ping":                     ("Ping",                "Z",               ""),
    "PingMenu":                 ("Ping Wheel",          "V",               ""),
    "PushToTalk":               ("Push-to-Talk",        "V",               ""),
    "VOICE_TeamPTTAction":      ("Team Voice PTT",      "B",               ""),
    "Spray":                    ("Spray",               "T",               ""),
    "Inspect":                  ("Inspect Weapon",      "Y",               ""),
    "ToggleZoomLevel":          ("Toggle Zoom",         "V",               ""),
    "Ghost":                    ("Ghost (spectate)",    "F1",              ""),
    "CommWheelIndex":           ("Comm Wheel",          "F2",              ""),
    "VOICE_PartyPTTAction":     ("Party Voice PTT",     "Slash",           ""),
    "VOICE_PartyClutchMuteAction": ("Party Clutch Mute","None",            ""),
}

def parse_keybinds(fpath):
    with open(fpath, "r", encoding="utf-8", errors="ignore") as f:
        data = json.load(f)
    overrides = {}
    for m in data.get("actionMappings", []):
        name = m.get("name", "")
        key  = m.get("key", "")
        idx  = m.get("bindIndex", 1)
        mods = "+".join(filter(None, [
            "Shift" if m.get("shift") else "",
            "Ctrl"  if m.get("ctrl")  else "",
            "Alt"   if m.get("alt")   else "",
        ]))
        full_key = f"{mods}+{key}" if mods else key
        if name not in overrides:
            overrides[name] = {}
        overrides[name][f"bind{idx}"] = full_key
    return overrides

def merge_binds(overrides):
    result = {}
    for name, (label, b1, b2) in DEFAULTS.items():
        result[name] = {
            "label":    label,
            "bind1":    b1,
            "bind2":    b2 if b2 else None,
            "custom":   False,
        }
    for name, slots in overrides.items():
        if name not in result:
            result[name] = {"label": name, "bind1": None, "bind2": None, "custom": True}
        for slot, key in slots.items():
            result[name][slot] = key if key and key != "None" else None
        result[name]["custom"] = True
    return result

SKIP = {"CrashReportClient", "Windows", "WindowsClient"}

all_accounts = {}

for folder in sorted(os.listdir(CONFIG_BASE)):
    full_path = os.path.join(CONFIG_BASE, folder)
    if not os.path.isdir(full_path) or folder in SKIP:
        continue

    keybind_file = os.path.join(full_path, "WindowsClient", "BackupKeybinds.json")
    if not os.path.exists(keybind_file):
        continue

    overrides = parse_keybinds(keybind_file)
    binds     = merge_binds(overrides)

    all_accounts[folder] = {
        "account_id": folder,
        "keybinds":   binds,
    }

    # Print summary
    custom_count = sum(1 for b in binds.values() if b["custom"])
    print(f"  {folder}  ->  {len(binds)} binds ({custom_count} custom)")

# ── Save JSON ────────────────────────────────────────
with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
    json.dump(all_accounts, f, indent=2)

print(f"\n  Saved -> {OUTPUT_FILE}  ({len(all_accounts)} accounts)")