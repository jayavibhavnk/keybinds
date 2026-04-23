# Game Keybind Extractor

Reads keybind configurations directly from local game files and outputs them as structured JSON.
No screen capture, no OCR — purely file-based extraction.

---

## Games

| Game | Status |
|------|--------|
| Counter-Strike 2 | Working |
| VALORANT | Working |
| Dota 2 | Working |
| Roblox | Not successful (see below) |

---

## Approach

### Steam Games (CS2, Dota 2)

Having set up custom keybinds in Dota 2 and CS2 before, I had a rough idea of where Steam stores per-user config files. Started by manually inspecting the Steam `userdata/` folder and its subfolders, opening files to understand the format.

Figured out that Steam stores configs under `userdata/<steam_id>/<appid>/` and that keybind files use Valve's KeyValues (VDF/vcfg) format. Checked whether the files store only custom keybinds or the full set — turns out CS2 and Dota 2 handle this differently, so the scripts merge custom overrides on top of a defaults table where needed.

### VALORANT

Searched online for where Valorant stores its config files locally. While inspecting the folders I also found that crosshair configs are stored as local JSON files — didn't expect that. The keybind file (`BackupKeybinds.json`) only stores custom bindings, so the script merges those against a full defaults table to produce the complete picture.

### Roblox

Installed Roblox for the first time and played a couple of games just to test. Couldn't find any local files related to the specific games I played.

- **Attempt 1** — tried the Asset Delivery API; found it only works properly if you own or can edit the game's backend
- **Attempt 2** — tried older open/unlocked games that don't need extra permissions
- **Attempt 3** — looked for client-side bind definition files (LLM-suggested approach)

Tried several more variations along similar lines but couldn't get a reliable extraction working. Roblox keybinds appear to be fully runtime/game-defined with no consistent local config file.

---

## Multiple Accounts

All scripts are written to handle multiple accounts on the same device — they iterate over every account found in the relevant config directories and include all of them in the JSON output.

---

## VPK Experiment

Also explored using the [`vpk`](https://pypi.org/project/vpk/) Python library to read action labels directly out of the game's installed VPK archives instead of a hardcoded table. For CS2 this loads 5000+ labels straight from the game files, so label names stay accurate across patches. Code for this lives in `v2/vpk_experimental/`.

---

## JSON Outputs

Extracted keybind JSONs for all working games are included in the repo under `v2/`.

---

## Tools Used

**Internet** — used to find config file paths for Valorant, and to research Roblox extraction approaches.

**AI** — used to brainstorm extraction techniques for Roblox, and to help write code (especially regex patterns and structuring the JSON output consistently across games). 

Also, enhanced the readme at the end! 
