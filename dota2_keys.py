import os
import re
import json

STEAM       = r"C:\Program Files (x86)\Steam"
USERDATA    = os.path.join(STEAM, "userdata")
OUTPUT_FILE = "dota2_keybinds.json"

# ── Dota 2 default keybinds ──────────────────────────
DEFAULTS = {
    # Camera
    "camera_up":            ("Camera Up",           "UPARROW"),
    "camera_down":          ("Camera Down",         "DOWNARROW"),
    "camera_left":          ("Camera Left",         "LEFTARROW"),
    "camera_right":         ("Camera Right",        "RIGHTARROW"),
    "+dota_camera_follow":  ("Follow Hero",         "SPACE"),

    # Abilities
    "dota_ability_execute 0": ("Ability Q",         "q"),
    "dota_ability_execute 1": ("Ability W",         "w"),
    "dota_ability_execute 2": ("Ability E",         "e"),
    "dota_ability_execute 3": ("Ability R",         "r"),
    "dota_ability_execute 4": ("Ability D",         "d"),
    "dota_ability_execute 5": ("Ability F",         "f"),

    # Items
    "dota_item_execute 0":  ("Item Slot 1",         "z"),
    "dota_item_execute 1":  ("Item Slot 2",         "x"),
    "dota_item_execute 2":  ("Item Slot 3",         "c"),
    "dota_item_execute 3":  ("Item Slot 4",         "BUTTON_5"),
    "dota_item_execute 4":  ("Item Slot 5",         "BUTTON_6"),
    "dota_item_execute 5":  ("Item Slot 6",         "v"),

    # Movement / Actions
    "+attack":              ("Attack",              "MOUSE1"),
    "+attack2":             ("Attack Move",         "MOUSE2"),
    "dota_pause":           ("Pause",               "F9"),
    "dota_shop_toggle":     ("Shop",                "b"),
    "+showscores":          ("Scoreboard",          "TAB"),
    "say_team":             ("Team Chat",           "ENTER"),
    "toggleconsole":        ("Console",             "\\"),
    "dota_select_all":      ("Select All Units",    "F1"),
    "dota_player_courier_burst": ("Courier Burst",  "F"),
    "+voicerecord":         ("Voice Chat",          "v"),
    "dota_glyph":           ("Glyph",               "F4"),
    "dota_scan":            ("Scan",                "F5"),
}

def parse_vcfg_binds(text):
    """
    .vcfg / user_keys format:
        "SPACE"    "+dota_camera_follow"
    Lines are tab-indented, so ^\s* is needed before the quote.
    Returns dict of {command: key}
    """
    binds = {}
    for m in re.finditer(r'^\s*"([^"]+)"\s+"([^"]+)"', text, re.MULTILINE):
        key, command = m.group(1).strip(), m.group(2).strip()
        binds[command] = key
    return binds

def parse_dotakeys_lst(text):
    """
    dotakeys_personal.lst nested KeyValues — stored as additional settings.
    Returns flat dict of all inline key-value pairs.
    """
    binds = {}
    for m in re.finditer(r'"([^"]+)"\s+"([^"]+)"', text):
        binds[m.group(1)] = m.group(2)
    return binds

def merge_with_defaults(overrides):
    result = {}
    for cmd, (label, default_key) in DEFAULTS.items():
        result[cmd] = {
            "label":  label,
            "key":    default_key,
            "custom": False,
        }
    for cmd, key in overrides.items():
        if cmd in result:
            result[cmd]["key"]    = key
            result[cmd]["custom"] = True
        else:
            result[cmd] = {
                "label":  cmd,
                "key":    key,
                "custom": True,
            }
    return result

def read_file(path):
    if not os.path.exists(path):
        return None
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        return f.read()

all_accounts = {}

for account in sorted(os.listdir(USERDATA)):
    base = os.path.join(USERDATA, account, "570")
    if not os.path.exists(base):
        continue

    print(f"\n{'='*58}")
    print(f"  Steam Account: {account}")
    print(f"{'='*58}")

    account_data = {
        "steam_id": account,
        "keybinds": {},
        "settings": {},
        "slots":    {}
    }

    # 1. remote/user_keys.vcfg (main custom binds)
    text = read_file(os.path.join(base, "remote", "user_keys.vcfg"))
    overrides = parse_vcfg_binds(text) if text else {}
    merged = merge_with_defaults(overrides)
    account_data["keybinds"] = merged

    print(f"\n  Keybinds (defaults + {len(overrides)} custom overrides):")
    print(f"  {'Action':<30} {'Key':<20} Note")
    print(f"  {'-'*30} {'-'*20} {'-'*8}")
    for cmd, info in sorted(merged.items(), key=lambda x: x[1]["label"]):
        note = "<- custom" if info["custom"] else ""
        print(f"  {info['label']:<30} {info['key']:<20} {note}")

    # 2. dotakeys_personal.lst (layout/algorithm settings)
    lst_text = read_file(os.path.join(base, "remote", "cfg", "dotakeys_personal.lst"))
    if lst_text:
        settings = parse_dotakeys_lst(lst_text)
        account_data["settings"] = settings
        print(f"\n  Keybind Layout Settings (dotakeys_personal.lst):")
        for k, v in sorted(settings.items()):
            print(f"    {k:<35} = {v}")

    # 3. local slots 0-3
    for slot in range(4):
        slot_text = read_file(
            os.path.join(base, "local", "cfg", f"user_keys_0_slot{slot}.vcfg")
        )
        if slot_text:
            slot_binds = parse_vcfg_binds(slot_text)
            if slot_binds:
                account_data["slots"][f"slot{slot}"] = slot_binds
                print(f"\n  Slot {slot} overrides:")
                for cmd, key in sorted(slot_binds.items()):
                    print(f"    {key:<15} -> {cmd}")

    all_accounts[account] = account_data

with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
    json.dump(all_accounts, f, indent=2)

print(f"\n\nSaved -> {OUTPUT_FILE}  ({len(all_accounts)} accounts)")
