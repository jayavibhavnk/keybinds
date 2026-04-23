import os
import re
import json
import glob

ACTION_LABELS = {
    "+forward":      "Move Forward",
    "+back":         "Move Backward",
    "+moveleft":     "Strafe Left",
    "+moveright":    "Strafe Right",
    "+jump":         "Jump",
    "+duck":         "Crouch",
    "+sprint":       "Walk (hold)",
    "+attack":       "Primary Fire",
    "+attack2":      "Secondary Fire / Scope",
    "+reload":       "Reload",
    "+use":          "Use / Plant Bomb",
    "drop":          "Drop Weapon",
    "lastinv":       "Last Weapon Used",
    "slot1":         "Primary Weapon",
    "slot2":         "Secondary Weapon",
    "slot3":         "Knife",
    "slot4":         "Grenade",
    "slot5":         "C4 / Bomb",
    "buymenu":       "Open Buy Menu",
    "+showscores":   "Show Scoreboard",
    "+voicerecord":  "Push to Talk",
    "player_ping":   "Ping / Mark",
    "+lookatweapon": "Inspect Weapon",
    "radio1":        "Radio 1",
    "radio2":        "Radio 2",
    "radio3":        "Radio 3",
    "impulse 201":   "Spray Tag",
    "+spray_menu":   "Spray Menu",
    "screenshot":    "Screenshot",
    "toggleconsole": "Toggle Console",
}

# command -> (label, bind1, bind2)
DEFAULTS = {
    "+forward":      ("Move Forward",           "W",      None),
    "+back":         ("Move Backward",          "S",      None),
    "+moveleft":     ("Strafe Left",            "A",      None),
    "+moveright":    ("Strafe Right",           "D",      None),
    "+jump":         ("Jump",                   "SPACE",  None),
    "+duck":         ("Crouch",                 "CTRL",   None),
    "+sprint":       ("Walk (hold)",            "SHIFT",  None),
    "+attack":       ("Primary Fire",           "MOUSE1", None),
    "+attack2":      ("Secondary Fire / Scope", "MOUSE2", None),
    "+reload":       ("Reload",                 "R",      None),
    "+use":          ("Use / Plant Bomb",       "E",      None),
    "drop":          ("Drop Weapon",            "G",      None),
    "lastinv":       ("Last Weapon Used",       "Q",      None),
    "slot1":         ("Primary Weapon",         "1",      None),
    "slot2":         ("Secondary Weapon",       "2",      None),
    "slot3":         ("Knife",                  "3",      None),
    "slot4":         ("Grenade",                "4",      None),
    "slot5":         ("C4 / Bomb",              "5",      None),
    "buymenu":       ("Open Buy Menu",          "B",      None),
    "+showscores":   ("Show Scoreboard",        "TAB",    None),
    "+voicerecord":  ("Push to Talk",           "K",      None),
    "player_ping":   ("Ping / Mark",            "MOUSE4", None),
    "+lookatweapon": ("Inspect Weapon",         "F",      None),
    "radio1":        ("Radio 1",                "Z",      None),
    "radio2":        ("Radio 2",                "X",      None),
    "radio3":        ("Radio 3",                "C",      None),
}

OUTPUT_FILE = "cs2_keybinds.json"


def find_steam_root():
    try:
        import winreg
        key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Valve\Steam")
        path, _ = winreg.QueryValueEx(key, "InstallPath")
        if os.path.exists(path):
            return path
    except Exception:
        pass
    for path in [
        os.path.expandvars(r"%PROGRAMFILES(X86)%\Steam"),
        os.path.expandvars(r"%PROGRAMFILES%\Steam"),
        r"C:\Program Files (x86)\Steam", r"C:\Program Files\Steam",
        r"C:\Steam", r"D:\Steam", r"E:\Steam",
    ]:
        if os.path.exists(path):
            return path
    return None


def get_username(steam_root, steam_id):
    vdf_path = os.path.join(steam_root, "userdata", steam_id, "config", "localconfig.vdf")
    if not os.path.exists(vdf_path):
        return None
    try:
        with open(vdf_path, encoding="utf-8", errors="ignore") as f:
            content = f.read()
        m = re.search(r'"PersonaName"\s+"([^"]+)"', content, re.IGNORECASE)
        return m.group(1) if m else None
    except Exception:
        return None


def parse_vcfg(path):
    """CS2 vcfg format: "KEY"  "command"  (tab-separated, inside a bindings block).
    Returns {key: command}, both lowercased.
    """
    binds = {}
    try:
        with open(path, encoding="utf-8") as f:
            content = f.read()
        for key, command in re.findall(r'"([^"]+)"\s+"([^"]+)"', content, re.IGNORECASE):
            if "<unbound>" in (key.lower(), command.lower()):
                continue
            binds[key.lower()] = command.lower()
    except Exception as e:
        print(f"  Warning: could not parse {path}: {e}")
    return binds


def merge_with_defaults(key_to_cmd):
    """Inverts {key: cmd} to {cmd: [keys]}, merges with DEFAULTS.
    Returns {cmd: {label, bind1, bind2, custom}} — same shape as Valorant keybinds.
    """
    result = {}
    for cmd, (label, b1, b2) in DEFAULTS.items():
        result[cmd] = {"label": label, "bind1": b1, "bind2": b2, "custom": False}

    cmd_to_keys = {}
    for key, cmd in key_to_cmd.items():
        cmd_to_keys.setdefault(cmd, []).append(key.upper())

    for cmd, keys in cmd_to_keys.items():
        b1 = keys[0] if len(keys) > 0 else None
        b2 = keys[1] if len(keys) > 1 else None
        label = ACTION_LABELS.get(cmd, cmd)

        default = DEFAULTS.get(cmd)
        if default:
            db1 = (default[1] or "").upper()
            db2 = (default[2] or "").upper() if default[2] else None
            is_custom = (b1 != db1) or (b2 != db2)
        else:
            is_custom = True

        if cmd in result:
            result[cmd].update({"bind1": b1, "bind2": b2, "custom": is_custom})
        else:
            result[cmd] = {"label": label, "bind1": b1, "bind2": b2, "custom": is_custom}

    return result


print("=" * 60)
print("  CS2 Keybinds - All Accounts")
print("=" * 60)

steam_root = find_steam_root()
if not steam_root:
    raise SystemExit("ERROR: Steam not found.")
print(f"Steam: {steam_root}\n")

userdata_root = os.path.join(steam_root, "userdata")
all_steam_ids = [
    d for d in os.listdir(userdata_root)
    if os.path.isdir(os.path.join(userdata_root, d))
    and os.path.exists(os.path.join(userdata_root, d, "730"))
]

if not all_steam_ids:
    raise SystemExit("ERROR: No Steam accounts with CS2 data found.")

all_accounts = {}

for steam_id in sorted(all_steam_ids):
    username = get_username(steam_root, steam_id) or "Unknown"
    cfg_dir  = os.path.join(userdata_root, steam_id, "730", "local", "cfg")
    slot_files = sorted(glob.glob(os.path.join(cfg_dir, "cs2_user_keys_0_slot*.vcfg")))

    if not slot_files:
        print(f"  {username} ({steam_id}): no slot files found (launch CS2 first)")
        continue

    slots = {}
    for slot_path in slot_files:
        m = re.search(r'slot(\d+)', os.path.basename(slot_path))
        slot_num = int(m.group(1)) if m else 0
        key_to_cmd = parse_vcfg(slot_path)
        keybinds   = merge_with_defaults(key_to_cmd)
        slots[f"slot{slot_num}"] = {"keybinds": keybinds}

    custom_count = sum(
        1 for b in slots.get("slot0", {}).get("keybinds", {}).values() if b["custom"]
    )
    print(f"  {username} ({steam_id}): {len(slots)} slot(s), {custom_count} custom bind(s) in slot0")

    print(f"  {'Action':<30} {'Bind 1':<15} Bind 2")
    print(f"  {'-'*30} {'-'*15} {'-'*15}")
    for cmd, info in sorted(slots.get("slot0", {}).get("keybinds", {}).items(),
                            key=lambda x: x[1]["label"]):
        note = "<- custom" if info["custom"] else ""
        b2   = info["bind2"] or "-"
        print(f"  {info['label']:<30} {info['bind1'] or '-':<15} {b2:<15} {note}")
    print()

    all_accounts[steam_id] = {
        "account_id": steam_id,
        "username":   username,
        "slots":      slots,
    }

with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
    json.dump(all_accounts, f, indent=2)

print(f"Saved -> {OUTPUT_FILE}  ({len(all_accounts)} accounts)")
