![Four Locked Silences Cover](docs/cover.jpg)

# FOUR LOCKED SILENCES

A monochrome atmospheric side-scrolling escape-room anthology built in **Python + Pygame** (and ported to **HTML5 + Web Audio**), featuring four interconnected puzzle chambers.

> **Play Online (Desktop & Mobile):** https://four-locked-silences.pages.dev

## Screenshots

| Misty Ruins | Forgotten Foundry |
| :---: | :---: |
| ![Misty Ruins](docs/screenshots/title.png) | ![Forgotten Foundry](docs/screenshots/ch2.png) |
| **Midnight Study** | **Flooded Bunker** |
| ![Midnight Study](docs/screenshots/ch3.png) | ![Flooded Bunker](docs/screenshots/ch4.png) |

## Quick Start

```bash
git clone https://github.com/aryansingh3172-ctrl/four-locked-silences.git
cd four-locked-silences
pip install -r requirements.txt
python main.py
```

Requires **Python 3.9+**.

## Controls

| Action | Keys |
| --- | --- |
| Move | `A` / `D` or `Left` / `Right` |
| Jump / Climb | `Space`, `W`, or `Up` |
| Climb Down / Crouch | `S` or `Down` |
| Pull Heavy Crate | Hold `Shift` + move away |
| Interact / Inspect / Enter Door | `E` or `Enter` |
| Inside Puzzle Overlays | Mouse click (or Arrow keys / `Enter` / `1-4`) |
| Pause & Chapter Select | `Esc` |
| Reset Current Chapter | `R` |
| Mute / Unmute Audio | `M` |
| Toggle Fullscreen | `F11` |

## The Four Chapters

1. **I · Misty Ruins** — Layered fog, snare traps, pushable stone counterweight, hanging rope, epitaph rune clue, and a 3-ring monolith dial.
2. **II · Forgotten Foundry** — Interlocking gears, flickering oil lanterns, steam vents you can plug with crates, overhead crane cog, and boiler pressure valves.
3. **III · Midnight Study** — Rain-streaked arched windows, lightning flashes, tracking portrait eyes, grandfather clock chime puzzle, hidden hearth key, mezzanine tome, and brass safe.
4. **IV · Flooded Bunker** — Flickering fluorescents, reflective electrified water basin, junction breaker power-budget puzzle, sump pump draining, override keycard, and the final daylight airlock.

## Build a Standalone Windows Executable (Optional)

```bash
pip install pyinstaller
pyinstaller --onefile --windowed --name FourLockedSilences main.py
```

The bundled app will be created at `dist/FourLockedSilences.exe`.

## Third-Party Notices

All in-game artwork, geometry, and sound effects in this project are generated procedurally by the source code in this repository, with zero external proprietary media or bundled font files (system fonts are loaded dynamically from the player's OS).

When running from source or bundling with PyInstaller, the following open-source libraries are used:

- **Pygame** (`pygame`) — LGPL-2.1 license. Source is available via [pygame.org](https://www.pygame.org/); this repository is open source so users can run or relink with their own version of Pygame.
- **NumPy** (`numpy`) — BSD-3-Clause (and permissive sub-component licenses: 0BSD, MIT, Zlib, CC0-1.0).
- **Python** — PSF License.

## License

Released under the [MIT License](LICENSE).
