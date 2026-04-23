"""
Steam game keybind extractor - VPK edition.
Reads action labels directly from installed game VPK archives instead of
a hardcoded table, so labels stay accurate across patches.

Supported games
  CS2    (appid 730)  game/csgo/pak01_dir.vpk  -> resource/csgo_english.txt
  Dota 2 (appid 570)  game/dota/pak01_dir.vpk  -> panorama/localization/dota_english.txt

Requires: pip install vpk
"""

import os, re, json, glob, sys

# Handle Unicode from VPK labels on Windows cp1252 terminals
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import vpk

OUTPUT_FILE = "steam_keybinds_vpk.json"
LANG = "english"   # change to e.g. "schinese" for other localisations

# ── GAME DEFINITIONS ──────────────────────────────────────────────────────────
GAMES = {
    "730": {
        "name":        "Counter-Strike 2",
        "install_dir": "Counter-Strike Global Offensive",
        "vpk_path":    "game/csgo/pak01_dir.vpk",
        "lang_file":   f"resource/csgo_{LANG}.txt",
        "label_re":    r'"(SFUI_[A-Za-z0-9_]+)"\s+"([^"]{1,120})"',
    },
    "570": {
        "name":        "Dota 2",
        "install_dir": "dota 2 beta",
        "vpk_path":    "game/dota/pak01_dir.vpk",
        "lang_file":   f"panorama/localization/dota_{LANG}.txt",
        "label_re":    r'"(DOTA_[A-Za-z0-9_]+)"\s+"([^"]{1,120})"',
    },
}

# ── CS2: console command -> SFUI label key ────────────────────────────────────
CS2_CMD_TO_SFUI = {
    "+forward":               "SFUI_Forward",
    "+back":                  "SFUI_Backward",
    "+moveleft":              "SFUI_MoveLeft",
    "+moveright":             "SFUI_MoveRight",
    "+jump":                  "SFUI_Jump",
    "+duck":                  "SFUI_Duck",
    "+sprint":                "SFUI_Walk",
    "+attack":                "SFUI_Fire",
    "+attack2":               "SFUI_AlternateFire",
    "+reload":                "SFUI_Reload_Weapon",
    "+use":                   "SFUI_Pickup_Use_Objects",
    "drop":                   "SFUI_Drop_Weapon",
    "lastinv":                "SFUI_Previous",
    "slot1":                  "SFUI_PrimaryWeapon",
    "slot2":                  "SFUI_SecondaryWeapon",
    "slot3":                  "SFUI_KnifeSlot",
    "slot4":                  "SFUI_CycleNextGrenade",
    "slot5":                  "SFUI_BombSlot",
    "buymenu":                "SFUI_Buy",
    "+showscores":            "SFUI_TitlesTXT_Menu_Scoreboard",
    "+voicerecord":           "SFUI_Voice",
    "player_ping":            "SFUI_PlayerPing",
    "+lookatweapon":          "SFUI_LookAtWeapon",
    "radio1":                 "SFUI_StandardRadio",
    "radio2":                 "SFUI_GroupRadio",
    "radio3":                 "SFUI_ReportRadio",
    "messagemode":            "SFUI_ChatMessage",
    "messagemode2":           "SFUI_TeamMessage",
    "+spray_menu":            "SFUI_SprayMenu",
    "toggleconsole":          "SFUI_ToggleConsole",
    "screenshot":             "SFUI_Screenshot",
    "callvote":               "SFUI_CallVote",
    "cl_show_team_equipment": "SFUI_ShowTeamEquipment",
    "toggleradarscale":       "SFUI_ToggleRadarScale",
}

# CS2 default bindings (key.lower() -> command.lower())
CS2_DEFAULTS = {
    "w": "+forward",      "s": "+back",          "a": "+moveleft",
    "d": "+moveright",    "space": "+jump",       "ctrl": "+duck",
    "shift": "+sprint",   "mouse1": "+attack",    "mouse2": "+attack2",
    "r": "+reload",       "e": "+use",            "g": "drop",
    "q": "lastinv",       "1": "slot1",           "2": "slot2",
    "3": "slot3",         "4": "slot4",           "5": "slot5",
    "b": "buymenu",       "tab": "+showscores",   "k": "+voicerecord",
    "mouse4": "player_ping", "f": "+lookatweapon",
    "z": "radio1",        "x": "radio2",          "c": "radio3",
}

# Dota 2 fallback labels (used when VPK not installed / game not found)
DOTA2_FALLBACK = {
    "CameraUp":                  "Camera Up",
    "CameraDown":                "Camera Down",
    "CameraLeft":                "Camera Left",
    "CameraRight":               "Camera Right",
    "CameraGrip":                "Camera Pan (Hold)",
    "AbilityPrimary1":           "Ability Q",
    "AbilityPrimary2":           "Ability W",
    "AbilityPrimary3":           "Ability E",
    "AbilitySecondary1":         "Ability D (Extra)",
    "AbilitySecondary2":         "Ability F (Extra)",
    "AbilityUltimate":           "Ultimate (R)",
    "AbilityPrimary1AutoCast":   "Autocast Q",
    "AbilityPrimary2AutoCast":   "Autocast W",
    "AbilityPrimary3AutoCast":   "Autocast E",
    "AbilitySecondary1AutoCast": "Autocast D",
    "AbilitySecondary2AutoCast": "Autocast F",
    "AbilityUltimateAutoCast":   "Autocast R",
    "AbilityPrimary1QuickCast":  "Quick Cast Q",
    "AbilityPrimary2QuickCast":  "Quick Cast W",
    "AbilityPrimary3QuickCast":  "Quick Cast E",
    "AbilitySecondary2QuickCast":"Quick Cast F",
    "AbilityUltimateQuickCast":  "Quick Cast R",
    "HeroAttack":                "Attack Move",
    "HeroStop":                  "Stop",
    "HeroHold":                  "Hold Position",
    "HeroSelect":                "Select Hero",
    "SelectAll":                 "Select All Units",
    "Inventory1":                "Item Slot 1",
    "Inventory2":                "Item Slot 2",
    "Inventory3":                "Item Slot 3",
    "Inventory4":                "Item Slot 4",
    "Inventory5":                "Item Slot 5",
    "Inventory6":                "Item Slot 6",
    "InventoryTP":               "Town Portal Scroll",
    "InventoryNeutral":          "Neutral Item",
    "Inventory1QuickCast":       "Item 1 Quick Cast",
    "Inventory2QuickCast":       "Item 2 Quick Cast",
    "Inventory3QuickCast":       "Item 3 Quick Cast",
    "Inventory4QuickCast":       "Item 4 Quick Cast",
    "Inventory5QuickCast":       "Item 5 Quick Cast",
    "Inventory6QuickCast":       "Item 6 Quick Cast",
    "InventoryNeutralQuickCast": "Neutral Item Quick Cast",
    "CourierSelect":             "Select Courier",
    "CourierDeliver":            "Courier Deliver",
    "CourierBurst":              "Courier Speed Boost",
    "CourierShield":             "Courier Shield",
    "ChatTeam":                  "Team Chat",
    "ChatGlobal":                "All Chat",
    "ChatWheel":                 "Chat Wheel",
    "ChatVoiceParty":            "Voice Chat (Party)",
    "ChatVoiceTeam":             "Voice Chat (Team)",
    "ShopToggle":                "Open/Close Shop",
    "ScoreboardToggle":          "Scoreboard",
    "Console":                   "Toggle Console",
    "ActivateGlyph":             "Activate Glyph",
    "LearnAbilities":            "Level Up Abilities",
    "PurchaseQuickbuy":          "Buy Quickbuy",
}


# ── STEAM ROOT ────────────────────────────────────────────────────────────────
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
        r"D:\Steam", r"E:\Steam",
    ]:
        if os.path.exists(path):
            return path
    return None


# ── USERNAME FROM localconfig.vdf ─────────────────────────────────────────────
def get_username(steam_root, steam_id):
    vdf = os.path.join(steam_root, "userdata", steam_id, "config", "localconfig.vdf")
    if not os.path.exists(vdf):
        return None
    try:
        with open(vdf, encoding="utf-8", errors="ignore") as f:
            m = re.search(r'"PersonaName"\s+"([^"]+)"', f.read(), re.IGNORECASE)
        return m.group(1) if m else None
    except Exception:
        return None


# ── VPK LABEL LOADER ──────────────────────────────────────────────────────────
def load_vpk_labels(steam_root, appid):
    """Open the game VPK and return {label_key.lower(): human_label}."""
    info = GAMES.get(str(appid))
    if not info:
        return {}

    vpk_full = os.path.join(
        steam_root, "steamapps", "common",
        info["install_dir"], *info["vpk_path"].split("/")
    )
    if not os.path.exists(vpk_full):
        print(f"  [VPK] not found: {vpk_full}")
        print(f"  [VPK] falling back to built-in labels")
        return {}

    try:
        pak = vpk.open(vpk_full)
        raw = pak[info["lang_file"]].read()

        if raw[:3] == b'\xef\xbb\xbf':
            text = raw.decode("utf-8", errors="ignore")
        elif raw[:2] in (b'\xff\xfe', b'\xfe\xff'):
            text = raw.decode("utf-16", errors="ignore")
        else:
            text = raw.decode("utf-8", errors="ignore")

        labels = {}
        for key, val in re.findall(info["label_re"], text, re.IGNORECASE):
            labels[key.lower()] = val.strip()
        print(f"  [VPK] loaded {len(labels)} labels from {info['lang_file']}")
        return labels
    except Exception as e:
        print(f"  [VPK] load failed ({e}), falling back to built-in labels")
        return {}


# ── CS2 LABEL LOOKUP ──────────────────────────────────────────────────────────
def cs2_label(command, vpk_labels):
    cmd = command.lower()
    sfui_key = CS2_CMD_TO_SFUI.get(cmd, "").lower()
    if sfui_key and sfui_key in vpk_labels:
        return vpk_labels[sfui_key]
    return cmd.lstrip("+").replace("_", " ").title()


# ── CS2 VCFG PARSER ───────────────────────────────────────────────────────────
def parse_cs2_vcfg(path):
    binds = {}
    try:
        with open(path, encoding="utf-8", errors="ignore") as f:
            content = f.read()
        for key, cmd in re.findall(r'"([^"]+)"\s+"([^"]+)"', content):
            if "<unbound>" in (key.lower(), cmd.lower()):
                continue
            binds[key.lower()] = cmd.lower()
    except Exception as e:
        print(f"  Warning: could not parse {path}: {e}")
    return binds


# ── CS2 EXTRACTOR ─────────────────────────────────────────────────────────────
def extract_cs2(steam_root, vpk_labels):
    userdata  = os.path.join(steam_root, "userdata")
    steam_ids = [
        d for d in os.listdir(userdata)
        if os.path.isdir(os.path.join(userdata, d))
        and os.path.exists(os.path.join(userdata, d, "730"))
    ]
    if not steam_ids:
        print("  No CS2 userdata found.")
        return {}

    all_users = {}
    for sid in steam_ids:
        username  = get_username(steam_root, sid) or "Unknown"
        cfg_dir   = os.path.join(userdata, sid, "730", "local", "cfg")
        slot_files = sorted(glob.glob(os.path.join(cfg_dir, "cs2_user_keys_0_slot*.vcfg")))
        if not slot_files:
            continue

        user_slots = {}
        for slot_path in slot_files:
            m = re.search(r"slot(\d+)", os.path.basename(slot_path))
            slot_num = int(m.group(1)) if m else 0

            custom = parse_cs2_vcfg(slot_path)
            merged = {**CS2_DEFAULTS, **custom}

            keybinds = [
                {
                    "key":     key.upper(),
                    "command": cmd,
                    "label":   cs2_label(cmd, vpk_labels),
                    "custom":  key in custom,
                }
                for key, cmd in sorted(merged.items())
            ]
            user_slots[f"slot{slot_num}"] = {
                "source_file":       slot_path,
                "custom_bind_count": len(custom),
                "keybinds":          keybinds,
            }
            print(f"    slot{slot_num}: {len(custom)} custom, {len(keybinds)} total")

        all_users[sid] = {
            "steam_id": sid,
            "username": username,
            "slots":    user_slots,
        }
    return all_users


# ── DOTA 2 PARSER ─────────────────────────────────────────────────────────────
def parse_dota2_keys(path):
    """
    dotakeys_personal.lst: depth-aware block walker.
    Container blocks (with nested {}) are stepped into; leaf action blocks parsed.
    """
    binds = {}
    try:
        with open(path, encoding="utf-8", errors="ignore") as f:
            lines = f.readlines()
        i = 0
        while i < len(lines):
            name_m = re.match(r'\s*"([^"]+)"\s*$', lines[i].rstrip())
            if name_m and i + 1 < len(lines) and lines[i + 1].strip() == '{':
                action = name_m.group(1)
                j, depth, has_nested, block_lines = i + 2, 1, False, []
                while j < len(lines) and depth > 0:
                    s = lines[j].strip()
                    if s == '{':
                        depth += 1
                        has_nested = True
                    elif s == '}':
                        depth -= 1
                    if depth > 0:
                        block_lines.append(lines[j])
                    j += 1
                if not has_nested:
                    block = ''.join(block_lines)
                    key_m = re.search(r'"Key"\s+"([^"]+)"', block)
                    if key_m:
                        key = key_m.group(1)
                        if key.lower() not in ("", "none", "notbound"):
                            mod_m = re.search(r'"Modifier"\s+"([^"]+)"', block)
                            if mod_m and mod_m.group(1).upper() not in ("NONE", ""):
                                key = f"{mod_m.group(1).upper()}+{key}"
                            binds[action] = key
                    i = j
                else:
                    i += 2
            else:
                i += 1
    except Exception as e:
        print(f"  Warning: could not parse {path}: {e}")
    return binds


# ── DOTA 2 LABEL LOOKUP ───────────────────────────────────────────────────────
def dota2_label(action, vpk_labels):
    for prefix in ("dota_hotkey_", "dota_"):
        hit = vpk_labels.get(f"{prefix}{action.lower()}")
        if hit:
            return hit
    return DOTA2_FALLBACK.get(action, action)


# ── DOTA 2 EXTRACTOR ──────────────────────────────────────────────────────────
def extract_dota2(steam_root, vpk_labels):
    userdata  = os.path.join(steam_root, "userdata")
    steam_ids = [
        d for d in os.listdir(userdata)
        if os.path.isdir(os.path.join(userdata, d))
        and os.path.exists(os.path.join(userdata, d, "570"))
    ]
    if not steam_ids:
        print("  No Dota 2 userdata found.")
        return {}

    all_users = {}
    for sid in steam_ids:
        username  = get_username(steam_root, sid) or "Unknown"
        keys_path = os.path.join(
            userdata, sid, "570", "remote", "cfg", "dotakeys_personal.lst"
        )
        if not os.path.exists(keys_path):
            print(f"  {username}: no dotakeys_personal.lst (launch Dota 2 once)")
            continue

        raw_binds = parse_dota2_keys(keys_path)
        print(f"    {len(raw_binds)} actions bound")

        keybinds = {
            action: {
                "key":   key,
                "label": dota2_label(action, vpk_labels),
            }
            for action, key in sorted(raw_binds.items())
        }

        all_users[sid] = {
            "steam_id":     sid,
            "username":     username,
            "keybind_file": keys_path,
            "keybinds":     keybinds,
        }
    return all_users


# ── MAIN ──────────────────────────────────────────────────────────────────────
def main():
    print("=" * 60)
    print("  Steam Keybind Extractor (VPK edition)")
    print("=" * 60)

    steam_root = find_steam_root()
    if not steam_root:
        print("ERROR: Steam installation not found.")
        return
    print(f"Steam: {steam_root}\n")

    output = {}

    print("-- Counter-Strike 2 --")
    cs2_labels = load_vpk_labels(steam_root, "730")
    label_src  = "VPK" if cs2_labels else "built-in fallback"
    cs2_users  = extract_cs2(steam_root, cs2_labels)
    if cs2_users:
        output["cs2"] = {
            "game":          "Counter-Strike 2",
            "labels_source": label_src,
            "users":         cs2_users,
        }
        print(f"  CS2: {len(cs2_users)} account(s) found\n")

    print("-- Dota 2 --")
    dota_labels = load_vpk_labels(steam_root, "570")
    label_src   = "VPK" if dota_labels else "built-in fallback"
    dota_users  = extract_dota2(steam_root, dota_labels)
    if dota_users:
        output["dota2"] = {
            "game":          "Dota 2",
            "labels_source": label_src,
            "users":         dota_users,
        }
        print(f"  Dota 2: {len(dota_users)} account(s) found\n")

    out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), OUTPUT_FILE)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)
    print(f"Saved -> {out_path}")

    # Preview
    for game_key, game_data in output.items():
        print(f"\n{'='*60}")
        print(f"  {game_data['game']}  (labels: {game_data['labels_source']})")
        print(f"{'='*60}")
        for uid, user in game_data["users"].items():
            print(f"\n  {user['username']} ({uid})")
            if "slots" in user:
                for slot_key, slot in user["slots"].items():
                    custom = slot["custom_bind_count"]
                    total  = len(slot["keybinds"])
                    print(f"  [{slot_key}]  {custom} custom / {total} total")
                    print(f"  {'KEY':<16} {'LABEL':<30} COMMAND")
                    print(f"  {'-'*16} {'-'*30} {'-'*20}")
                    for b in sorted(slot["keybinds"], key=lambda x: x["label"]):
                        flag = " *" if b.get("custom") else ""
                        print(f"  {b['key']:<16} {b['label']:<30} {b['command']}{flag}")
                    break  # only preview slot0
            else:
                print(f"  {'KEY':<16} LABEL")
                print(f"  {'-'*16} {'-'*30}")
                for action, info in list(user["keybinds"].items())[:30]:
                    print(f"  {info['key']:<16} {info['label']}")


if __name__ == "__main__":
    main()
