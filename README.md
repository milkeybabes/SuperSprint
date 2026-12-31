# Super Sprint in Python

A playable study of Atari’s three-player arcade racer. Follow a car from the first turn of the wheel to the Winner’s Circle, then inspect the tables and routines behind each decision.

> **[Open the interactive Super Sprint atlas](https://milkeybabes.github.io/SuperSprint/)**
>
> Explore all eight circuits and 98 chapters in your browser. Start with the track map, [find the item positions](https://milkeybabes.github.io/SuperSprint/#spanners) or [see how one collision check changed a race](https://milkeybabes.github.io/SuperSprint/#outcome).

[Controls and experiments](docs/CONTROLS.md) · [MAME comparison](replay/README.md) · [Accuracy and limitations](docs/FIDELITY.md)

## Explore the items

[Chapter 30](https://milkeybabes.github.io/SuperSprint/#spanners) shows the positions of spanners, traffic cones, poppers, red bonuses, oil and water on all eight circuits. Pick a site to trace the two bytes that put it on screen. Track 5 illustrates why five stored cone positions produce only four cones.

Run **launchers/traffic_cones.bat** or use `python play.py --slot 3 --hazard-stage 12 --inspect-hazards` to practise with cones and poppers. Ordinary races use the current championship stage.

## Start with the track

[Open the track viewer](https://milkeybabes.github.io/SuperSprint/) and try the steps below. To read offline, download and extract the project, then open `docs/index.html` in your browser. The atlas works without Python, a ROM archive or a web server.

1. Select **Artwork** and point at a bend. Click to pin the position.
2. Switch to **4×4 tiles**. Each square contains sixteen 8×8 pixel characters. Sixteen squares across and twelve down make a 512×384 pixel picture.
3. Switch to **Guidance**, then **Wall shapes**. At the same position you can see where a computer car wants to go and which part of the kerb can stop it.
4. Choose **One check, two drives**. Watch what happens when Blue and Yellow get one extra collision test. **Verify the cabinet** lets you step through the recorded race a frame at a time.

## First launch

Use Python 3.10 or newer. Place your own unmodified MAME **`ssprint.zip`** in **`assets/`**. Leave it zipped. The project root also works. Open a terminal in the project folder and install the dependency once.

```sh
python -m pip install -r requirements.txt
python play.py
```

On Windows you can use **`play.bat`** after installing the dependency. The first launch checks the 27 parent banks and writes **`assets/ssprint.dat`**. When the title screen appears, you can close the game and move the ZIP back to your archive. The importer leaves the original file untouched.

**Every subsequent launch uses the DAT file.** Keep it when updating the project. Normal play, debug mode, practice, sound, replay, tests and the atlas builder all use the same data. High scores stay in `assets/scores.bin`. The included HTML atlas works even before import.

### Import from a different folder or repair a damaged file

You can import without starting the game or installing pygame. For example, on Windows run the following command with the path to your archive.

```bat
python import_data.py "D:\MAME\roms\ssprint.zip"
```

With the ZIP back in `assets/`, simply run `python import_data.py`. Supplying a ZIP explicitly with `--rom` also requests a fresh import. Omit that option afterwards. A failed import leaves the previous data and personal scores in place.

The importer reads the supported parent revision, ignores clone folders and checks each bank’s size and CRC32. It stores the bank bytes in a fixed order so the offsets used throughout the atlas still apply. It keeps only the factory score section of the optional EEPROM. A temporary file is checked before it replaces the old data. See [the importer](game/local_data.py) for the bank list and file layout.

**For GitHub, keep only `assets/README.md` in the assets folder.** The generated DAT contains original game data. The ZIP, DAT and local scores are excluded by `.gitignore` and are absent from the release package.

### Choose a display

| Windows launcher | Python command | Display |
| --- | --- | --- |
| **`play.bat`** | `python play.py` | Windowed arcade picture with the original scoreboard |
| **`play_Debug.bat`** | `python play.py --debug` | Window with the live instruments, controls and right-hand panel |

Press **F10** or **Alt+Enter** to switch between full screen and a window during play. Both shortcuts keep the layout selected at launch. The arcade picture keeps its 4:3 proportions. Black borders fill unused space on wide screens. Use `python play.py --fullscreen` to start full-screen, or `python play.py --debug --fullscreen` for full-screen diagnostics. Normal play ignores F2, F8, F12 and the diagnostic panel keys. The debug launcher retains the F12 helicopter study. Practice and instrument shortcuts open with the extended display.

### Watch the attract races

Press **5**, **6** or **7** to credit Blue, Red or Yellow. Each credited station alternates between **PRESS START** and its balance. Press **1**, **2** or **3** to start the corresponding car.

Leave the title running. The demonstration starts on Track 2, cycles through Track 8 and returns to Track 1. Track numbers on the cabinet differ from the ROM slots in the atlas.

| Track | ROM slot | What to look for |
| --- | --- | --- |
| 1 | 2 | Ordinary circuit |
| 2 | 1 | Jump |
| 3 | 4 | One sliding gate |
| 4 | 5 | One bridge crossing |
| 5 | 3 | Three sliding gates |
| 6 | 6 | Two bridge crossings with a short visible stretch between them |
| 7 | 0 | Ordinary circuit |
| 8 | 7 | One sliding gate and two bridge crossings |

Open [chapters 75 and 76 of the atlas](https://milkeybabes.github.io/SuperSprint/#idle) for frame strips from MAME. Follow Blue through all five crossings or watch the first gate on Track 5 open while its neighbours close.

A gate changes the collision map as it moves. Watch for a driver choosing the shortcut when the opening is clear. At a bridge the same bit in the road artwork hides the lower car a pixel at a time. The upper car remains visible even when both occupy the same screen coordinates. See [the playback notes](docs/FIDELITY.md) for the limits of the MAME comparison.

The only runtime dependency is pygame-ce. The game runs the translated logic in Python. MAME is optional for making comparison recordings.

Press **5** to insert a credit and **1** to start. Choose a circuit with the steering keys or **1–8**, then press **Enter**. Hold **Up** to accelerate. Lift off before a tight bend and race four laps. If you qualify, spend collected spanners on upgrades between races.

| Station | Credit | Start | Steer | Pedal |
| --- | --- | --- | --- | --- |
| Blue | 5 | 1 | ← / → | ↑ |
| Red | 6 | 2 | A / D | W |
| Yellow | 7 | 3 | J / L | I |

The first starter chooses the course. A player joining during a race takes over at the next grid. Green is always computer-controlled.

In solo play, **M** toggles mouse or trackball steering and **Shift** turns faster. **F1** toggles sound, **F5** pauses, **F11** shows sound commands in debug mode and **Esc** exits. Local scores are saved in `assets/scores.bin`.

## Check the driving sounds

The title and demonstration are intentionally silent. Insert a credit with **5** and start with **1** to test game audio. If the mixer cannot open, press **F1** to retry. Windows users can also try **launchers/play_directsound.bat** to select the DirectSound backend for one session.

Run **launchers/sound_check.bat** or `python tools/check_speakers.py` to hear the Blue and Red engines accelerate and coast, followed by a skid, wall contact, rotor and water. Each example plays from the local data. If the check is silent, check the active playback device and the volume for Python in the Windows mixer. In the game, F1 toggles sound and F11 in debug mode shows the requests.

The sound board generates 24 kHz stereo. The playback layer converts each buffer to the open device format, tries alternative rates on startup failure and restarts a stopped channel even if the mixer reports an old queued buffer.

The default desktop mix feeds each one-sided engine into the opposite speaker at 75% gain. It uses the stronger FM modulation from the engine study to make low revs audible on smaller speakers and doubles the skid signal before mixing. These are playback adjustments. The game still sends the same throttle commands and the sound driver writes the same registers. Run `python play.py --raw-audio` for the previous mix.

## Explore the program

| Command | What to try |
| --- | --- |
| `python play.py --practice` | Press G for guidance, X for collision probes or F2 to inspect the computer drivers. |
| `python play.py --players 3` | Start with all three stations active. Use `--players 2` for two. |
| `python play.py --rescue` | Compare helicopter recoveries after a crash or a missed jump. |
| `python play.py --sound-bus` | Watch the T-11 send requests to the sound board. |
| `python replay.py --compare` | Compare the supplied drive with the MAME reference. Pause with Space and step with the arrow keys. |
| `python play.py --gears` | Try an experimental two-speed gearbox. H changes gear. |

**The arcade cabinet had no high/low gearshift.** The manual and automatic modes are hypothetical experiments. There is no evidence here that Atari planned a gearbox or dropped one for cost reasons. Original handling is the default.

## Track 5 discoveries

The red signs pay the opposite amount to the number shown. See the [two recorded pickups](https://milkeybabes.github.io/SuperSprint/#bonus-road) for the scoreboard evidence. The gates keep moving after the cars stop. The [gate comparison](docs/Track5_gates.csv) lists the 150 observed picture changes and the timing differences.

## Why one collision check matters

At frame 1300 the driving interrupt moves the cars while the main program is busy redrawing the scoreboard. The usual car-to-car check is missed. Add just the Blue–Yellow check and replay the same inputs. Blue finishes the first lap 35 frames earlier, then fails to complete another lap before the recording ends. With the original timing Blue wins on frame 3040.

The cabinet and replay use the same race loop. The independent test inserts a credit, selects Track 1 and feeds calibrated steering and pedal readings into the cabinet. It opens the reference positions only after reaching the Winner’s Circle.

| Recorded solo race | Result |
| --- | --- |
| Screen samples / driving updates | 2,254 / 2,253 |
| Four cars compared on seven fields | 9,016 of 9,016 records match |
| Blue acceleration targets | 2,254 of 2,254 match |
| Display counter | 2,247 of 2,254 match |
| Final laps, Blue / Red / Yellow / Green | 4 / 3 / 3 / 3 |

The scheduler estimates workloads at screen resolution using this solo recording. Seven display readings differ. Multiplayer has functional tests but lacks equivalent recorded timing validation.

The drones in a paid race use the same checkpoint steering and projected wall checks as the demonstration. All cars retain their attempted movement for contact checks. Gate direction survives course changes and gate timers wait during a busy foreground pass. The cabinet keeps its own race clock and player pickup rules.

## Read the source

| Start here | Follow the logic |
| --- | --- |
| [Cabinet](game/play.py) | Follow `Cabinet.advance` into `_race_frame`, then inspect the [race clock](game/race_clock.py) and [scoreboard work](game/score_work.py). |
| [Computer drivers](game/driver.py) | Follow `Drone.step` through guidance, speed and movement. Compare with [player handling](game/handling.py). |
| [Collisions](game/collision.py) | Inspect wall probes and the six pairs formed by four cars. |
| [Race progression](game/championship.py) | Follow the course selection, results and shop. [Stations](game/stations.py) manages late joins and continues. |
| [Race audio](game/race_audio.py) | Trace race events to the [sound driver](game/music_driver.py) and [POKEY](game/pokey.py). |
| [Atlas generator](game/atlas.py) | See how the track tables and interactive examples are assembled into one HTML file. |

Windows shortcuts are in [launchers](launchers/). The [replay folder](replay/) contains the recording, calibrated inputs and comparison data. [Tests](tests/) and [tools](tools/) cover the individual routines and complete race.

## Verify or rebuild

Run the cabinet check, run the full suite or rebuild the atlas with the following commands. Rebuilding overwrites `docs/index.html`. It is unnecessary for reading the included document.

```sh
python tools/run_tests.py test_cabinet_drive.py
python tools/run_tests.py test_live_gates.py
python tools/run_tests.py
python tools/build_atlas.py
```

## Credits

Super Sprint is an Atari Games arcade title. This independent educational project studies its T-11 game logic and 6502 sound system. The recorded drive and comparison data were captured with [MAME](https://www.mamedev.org/). The atlas includes hardware references and explains which behaviours were inferred from measurements.

### Compare an attract race with MAME

Copy both files from [the attract logger](replay/mame/Log_attract.cmd) and [its Lua script](replay/mame/attract.lua) into the folder containing mame.exe. Run Log_attract.cmd and let the cabinet run without adding credits. Press Esc after Track 8 finishes. The logger writes SS_attract.csv in that folder. It needs no AVI or input recording. Rename an older CSV before another capture.

Open [the Track 8 comparison](https://milkeybabes.github.io/SuperSprint/#track8trace) in Chapter 76. To check a fresh log, run `python tools/check_attract.py SS_attract.csv` from the project root with the imported assets installed. This starts a separate headless cabinet, compares 56 fields per race sample and reports the first mismatch for each field. The game runs independently of the CSV. See [the test scope](docs/FIDELITY.md#attract-log-comparison).
