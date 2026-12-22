# THRESHOLD

A *Limbo*-inspired monochrome side-scrolling escape-room anthology built in **Python + Pygame**, featuring procedural **NumPy** audio and four interconnected puzzle chambers.

![THRESHOLD Title Screen](docs/screenshots/title.png)

## Screenshots

| Forgotten Foundry | Midnight Study | Flooded Bunker |
| :---: | :---: | :---: |
| ![Forgotten Foundry](docs/screenshots/ch2.png) | ![Midnight Study](docs/screenshots/ch3.png) | ![Flooded Bunker](docs/screenshots/ch4.png) |

## Quick Start

```bash
git clone https://github.com/aryansingh3172-ctrl/THRESHOLD.git
cd THRESHOLD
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
pyinstaller --onefile --windowed --name THRESHOLD main.py
```

The bundled app will be created at `dist/THRESHOLD.exe`.

## License

Released under the [MIT License](LICENSE).
