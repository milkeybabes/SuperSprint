# Controls and experiments

[Back to the README](../README.md) · [Technical atlas](index.html)

All commands and file paths start at the project root. The optional Windows shortcuts are in `launchers/`.

## From the grid to the Winner’s Circle

Select a track in the cabinet game. You can hold the accelerator while GET READY is on screen. The game waits 45 updates, raises the green flag and requests each occupied station’s engine. The first car to complete lap three brings out the white flag. The first four-lap finish triggers the chequered flag and the ending command once. The track stays visible for 180 counts including the winning update.

Press F11 for the sound requests. In the offline atlas choose **Start and finish a race** for chapters 86–88. Use the same flag picture to compare the three signals, then change ROM slot to see the anchor points. Practice mode retains its separate pedal start and immediate restart controls.

The native routines live in **game/race_sequence.py**, **game/podium.py**, **game/championship.py** and **game/race_audio.py**. Run `python tools/run_tests.py test_race_sequence.py` to check all eight starts, the four-lap stop and the sound command pairs.

## Read the scoreboard

Open **docs/index.html** and choose **Read the scoreboard**. Chapter 85 shows six examples from the native text writer. The large lap digits count completed laps. A zero at the start is correct. Watch the spare red and yellow stations alternate between drone scores and coin requests. During a solo race, press 6 to credit red and 2 to reserve it for the next grid.

The race display uses **game/scoreboard.py** for timing and number placement, **game/alpha_text.py** for ROM messages and **game/score_lesson.py** for the offline examples.

## Run

From the extracted SuperSprint folder, use Python 3.10 or newer.

```
python -m pip install -r requirements.txt
python play.py
```

## Two and three players

Run **launchers/two_players.bat** or **launchers/three_players.bat** to go straight to course selection. The equivalent commands are `python play.py --players 2` and `python play.py --players 3`. These shortcuts give blue the course wheel. Use the default title screen if red or yellow wants to select the course.

| Driver | Steer | Accelerator or accept | Credit | Start or continue | Add during selection |
|---|---|---|---|---|---|
| Blue | Left / Right | Up | 5 | 1 | F3 |
| Red | A / D | W | 6 | 2 | F6 |
| Yellow | J / L | I | 7 | 3 | F7 |

**Try a late join.** Start with two drivers and press 7 then 3 during a race. The yellow station shows STANDBY. Its two flag bytes both read 1. Yellow remains a computer car until the next grid. The new player then starts with a fresh score, the new course’s spanner allowance and no upgrades. A reserved player can carry the session on even if the previous players retire.

The first starter controls the course pointer. Press 1–8 to point directly at a course, then Enter to confirm. A Start press for an unoccupied seat with credit takes precedence over a course shortcut. F3, F6 and F7 combine credit and start at selection. The credit keys represent separate stations. Press the matching Start key to use a credit. Physical coin accounting and switch polling are simplified.

Each person needs to beat the best computer car to go through for free. On the continue screen use your own steering and pedal for initials, or your own credit and Start keys to keep racing. Wait for the remaining players. The shop opens in blue, red, yellow order for eligible returning players. Each driver has a separate score, wallet and three upgrades. Steer and press the indicated driver’s pedal to buy. Number keys 1–4 and Enter are shared shop shortcuts.

F11 shows the shared sound bus. M enables the trackball for blue. The other two drivers use keys. Some keyboards cannot register all simultaneous key combinations. Practice controls and the hypothetical gearbox remain solo experiments.

**Read the code.** Start with game/stations.py for admission, grid changes, continues and shop order. Follow the controller list into game/collision.py, then the shared spanner into game/track_updates.py. Open docs/index.html and choose **Join a multiplayer race** for chapters 80–84.

Run `python tools/run_tests.py test_stations.py --all` for the multiplayer transitions and 16 scripted races. The fast version omits --all. Tests keep scores in memory.

## From the title to the high scores

Leave the game running to see the Racing Team table and a live race. Each fifth visit shows Atari’s staff credits. Press **5** for a credit and **1** or **Enter** to start at any point in the loop. The attract race runs quietly. F11 shows the coin command and the music request that follows Start.

- **python play.py --quick-start** opens course selection directly.
- **python play.py --initials-test** or **launchers/initials_test.bat** opens a 9,550-point example. Scores stay in memory for that session.
- Open **docs/index.html** and choose **Explore attract mode and initials**. Chapters 75–79 show the bare backgrounds, a qualification test and a live five-byte to four-byte conversion.
- **game/attract.py** controls the screens. **game/records.py** contains the separate T-11 and 6502 score operations. **tests/test_attract.py** checks eight demos, ties, a saved result, a timeout, a continue and a digest from 64 reference submissions.

The first game uses the supplied EEPROM or the sound ROM’s factory table. A new high score creates **assets/scores.bin** with just the 120 score bytes. Your ROM zip stays untouched. To reset, close the game and move scores.bin out of assets. A missing or unwritable save folder means scores last for the session only.

## Race the blue car

**play.bat** opens the arcade game in a window. Use `python play.py --fullscreen` to launch full-screen. **play_Debug.bat** opens the extended window with the right-hand instruments. Press **F10** or **Alt+Enter** in either mode to switch between full screen and a window. Use the debug launcher for the F11 sound panel. **launchers/sound_bus.bat** starts the same game with the audio inspector visible. **launchers/practice.bat** uses the blue car, manual spanner shop and earlier experiments.

| Screen | What to do |
|---|---|
| Title, scores or demo | Press 5 for a credit, then 1 or Enter. |
| Choose a track | Steer with Left and Right or press M for a mouse or trackball. Keys 1–8 point the wheel directly at a course. Release the pedal, then press Up, Space or Enter. |
| Race | Left and Right steer. Shift turns faster. Up accelerates, Ctrl holds a moderate pedal and Down lifts off. Race four laps against three computer cars. |
| Winner’s Circle | Watch the three counters credit place, average and fastest lap. Your car is blue. The next screen follows automatically. |
| Continue | If a rival beats you, press 5 for a local credit, then Enter. Let the timer expire to end the game. The Racing Team table follows game over. |
| Enter initials | With no spare credit, beat the lowest score and lose a race. Hold Right or Left to select a letter. Tap Up or Enter to accept. Go left from A to DEL and confirm to erase. Three letters finish the entry. |
| Spanner shop | Opens automatically when you qualify and can afford an item. Steer or press 1–4 to highlight an item, then press the pedal or Enter. Choose top speed, traction, acceleration or points. One purchase per visit. |
| Any screen | F1 toggles sound, F5 pauses, F11 shows the live command history. Minus and plus change simulation speed. Escape exits. |

**Try the shop quickly.** Pick track 7 or 8. Both start with three spanners, enough at the default price. If you lose, continue with 5 then Enter. Watch the balance fall one spanner at a time. Choose the fourth option and three spanners add 1,500 points. If a level is already five, choose another item. A timeout on a full level selects score.

Open **docs/index.html** and choose **Choose a track and spend spanners**. Chapters 69–74 include the 32-position wheel, a controllable dead heat, the tally loop and the payment sequence. All work offline.

- **game/championship.py** reads the course, timing and place tables and runs the shared championship sequence.
- **game/cabinet_art.py** decodes the menu backgrounds and builds the interactive lesson.
- **game/cabinet_view.py** renders the menu, text ROM, standings and live values.
- **tests/test_championship.py** exercises the selection latch, deadlines, ranking ties, payment, continue and successive races. Run `python tools/run_tests.py test_championship.py`.

The instructions above describe the blue seat. Course numbers 1–8 follow the cabinet. ROM slots 0–7 are file positions used by the study tools. The credit key, Enter confirmation and number keys are conveniences. The coin inputs are local simulations. The monitor colours, timing and explanatory overlays are approximations.

## Practice controls

For the earlier driving study use `python play.py --practice`. Supplying a slot or level also selects practice. Diagnostic start switches, manual gears and automatic gears open the corresponding study.

For a trackball and an explicit fresh import from another folder try `python play.py --rom "D:/roms/ssprint.zip" --slot 2 --level 3 --mouse --sensitivity 6 --cost 3`. Slots run from 0 to 7. The race setting runs from 0 to 15 and affects rivals. A smaller sensitivity number gives more counts per inch.

Start with Ctrl to hold a moderate pedal setting. On slot 0 drive right along the bottom straight and turn left towards the top of the screen before you reach the bend. The gold arrow shows the nose. The longer aqua arrow shows the travel angle that is trying to catch it. Release the steering key to hold the heading. Try minus to slow the simulation while you learn.

| Driving key | Effect |
|---|---|
| Left and Right or A and D | Rotate the wheel one count per tick. Hold Shift for two. |
| M | Toggle horizontal relative mouse or trackball steering. F5 releases the pointer while paused. |
| Up, W, Space or left mouse button | Full pedal. Release to return to the wheel setting, initially zero. |
| Mouse wheel | Adjust the resting pedal by 3 out of 63 per notch. |
| Ctrl / Down or S | Hold pedal 23 / clear the pedal and lift off. |
| [ and ] / R | Previous and next circuit / restart. |
| F5 / full stop | Pause or resume / advance one tick with the held controls. |
| Minus and plus | Change simulation rate between ¼× and 4×. |
| Tab / G / C / T | Toggle vectors, guidance, next checkpoint and trails. |
| P / X | Show eight potential spanner sites / wall probes. |
| 1, 2, 3 / 0 | Cycle top speed, traction and acceleration levels for free / reset all three. |
| E | Open the shop. Pick 1–3 to buy a level or 4 to exchange for bonus points. E or Escape returns. |
| B | Compare the stock and tuned cars. B or Escape returns. |
| F1 | Mute or restore music and effects. Start with `--mute` to leave audio off. |
| F10 | Toggle full screen while keeping the current layout. |
| F12 | Suspend practice for five helicopter examples. Press F12 or Escape in the replay to resume practice. |
| F9 | Show the moving gate artwork, current terrain words and latest junction decision for each car. |
| F2 | Switch to the independent computer driver study below and back. |
| Escape | Quit from either main view. |

## Follow the sound while driving

Run `python play.py --sound-bus --practice` to follow the slot 0 example. With a working stereo device you should hear the selection cue on the grid. Press Up to start. The cue fades as the engine takes over. Hold straight on slot 0 for a helicopter rescue. When the car comes down, listen for its motor and the rotor playing together.

- **F11** swaps the instruments for the live requests, newest first. Commands and effect IDs are hexadecimal. The channel list runs from lower to higher priority. Identical consecutive grip or throttle values are condensed for display.
- **F1** mutes both music and effects while the driver continues. **F5** pauses playback with the simulation. The sound clock runs at normal pitch during slow motion.
- **E** suspends the race for the practice shop. Listen for the countdown and for the purchase and deduction sounds when you can afford an upgrade. E resumes the suspended race.
- The first car to complete four laps freezes the field. Listen for a finish cue even if a rival wins. **R** races again and **[ ]** change circuits. Each completed race advances the tune once, even if you skip the end of the results. Restarting mid-race keeps the current index.

In **docs/index.html**, choose **Follow the race audio**. Chapters 65–68 trace a drive, explain the two command paths and let you change the race setting and music index independently. The interactive trace is silent. Only the local application plays music from your supplied sound ROMs.

The practice grid and shop stand in for cabinet menus. The results interval counts the waits found in the program. The default game adds the menu and scoring sequence described above. See **docs/FIDELITY.md** for test boundaries.

Run `python tools/run_tests.py test_race_audio.py` to check a complete drive and the mixed sound driver. The test uses dummy audio and video devices. The new driver comparison covers 44,549 ordered writes and 1,672 voice snapshots from a fixed command schedule.

## Explore the sound driver

The sound board now runs entirely in Python. Its only external package is pygame-ce. Complete the one-time import first. Double-click **launchers/music.bat** on Windows or run the commands below.

```
python -m pip install -r requirements.txt
python play.py --music
```

Use `python play.py --music 2A --rom "D:/roms/ssprint.zip"` to start a particular hexadecimal command from another folder. This explicitly reimports the parent set. The player uses banks 419 and 420 from the local data. It leaves the archive unchanged and writes no music files. The same native driver runs in the practice viewer.

| Control | Action |
|---|---|
| Click a command or press Left / Right | Select one of 13 programme requests. Each starts with a fresh sound board. |
| Space / R | Pause or resume / restart |
| E / C | Toggle the engine / trigger a crash |
| Mute / Solo / Hear all | Listen to individual channels or the whole mix |
| Esc | Close |

Try $28, solo channel 5 and press E twice, a few seconds apart. The rightmost effect in each list has the highest priority. The level history is measured before mute. **docs/index.html**, chapters 57–64, explains the handover, modulation and trial results. The atlas contains diagrams and new listening exercises. Run the local player to hear your ROMs.

- **game/music_driver.py** reads the sound tables directly. The track dispatcher, phrase calls, repeat counters, script variables, timing, instrument uploads, priority lists, modulation and Yamaha register output are native Python.
- **game/music_opm.py** models the eight FM algorithms, key control, operator envelopes, LFO and stereo output in Python. It is an approximation.
- **game/music_view.py** displays live meters, effect priorities, pitch fractions and modulation settings.
- **tools/check_music_driver.py** compares ordered writes and channel ownership with saved 6502 reference checksums. Run `python tools/check_music_driver.py` for both scenarios. The reference file contains checksums and counts only.

Open **Inside the native driver** in the atlas for a six-step demonstration of the shared memory pool. Compare Before with End. The free count returns to 190 even though the first link changes.

## YM2151 sequencer

Open **docs/index.html** and select **Step through the sequencer**. Chapters 53–56 trace the two timers, inspect the channel lists for 13 sound commands and show how the sound processor calls a phrase twice. Select **Detached**, then **First release**. Compare the update number with **Regular** at the same speed.

- **game/sequencer.py** implements the exercised 6502 timing, control flow, patch upload and key writes in native Python. The new exercise plays a single repeated chord. It leaves the game's score and practice soundtrack alone.
- **game/sequence_lab.py** builds the listening examples and per-update displays. Run `python tools/render_sound.py` to export the four slower examples in Super_Sprint_Sequencer.wav.
- **tools/check_sequencer.py** checks the new chord exercise against the reference and the full native driver using a private copy of the data.
- **tests/test_sequencer.py** covers the timing and channel lists without an emulator.

## POKEY listening guide

Open **docs/index.html** and choose **Hear the POKEYs**. Chapters 49–52 compare the skid with its filter disabled, two bursts of noise, the landing and a countdown pip. Try the step buttons at 12 ms. Each card shows a timer, volume and control byte for the first chip. The ceiling of the waveform plot is scaled independently for each clip.

In practice, steer hard above speed index 15, drive through water or land a jump with two spark slots available. F1 controls both sound systems. The water contact now uses Yamaha 5E. Noise 46 remains an isolated POKEY example. Run `python tools/render_sound.py` for a WAV sampler in the same order as the buttons.

- **game/pokey.py** reads linked tracks, accumulates pitch and volume, writes the two register banks and generates the audio.
- **game/pokey_lab.py** renders the same effects for the technical guide.
- **tools/check_pokey_rom.py** checks 1,714 POKEY snapshots using saved reference checksums.

## Sound board

Open **docs/index.html** locally in your browser. Select **Listen to the sound board** and press Play. Chapters 45–48 show how the engine, crash and helicopter reach the YM2151. Select **Engine** and compare both pitch drops with the road speed. **Recovery** plays the first helicopter example at normal speed.

Try `python play.py --slot 0 --no-hazards`. Hold Up without steering, then lift off at the wall. Listen for the engine to restart before the helicopter finishes leaving. F12 opens the recovery examples. Press R to replay from the approach. F1 toggles sound. F2 and F8 are silent studies. The sound effects need the 419 and 420 sound ROMs inside your original ZIP and a working audio output. Practice remains available without sound.

- **game/sound.py** is the isolated effects study. It extracts the effect scripts and four-operator patches, advances the pitch tables and synthesises 24 kHz mono PCM in Python.
- **game/race_audio.py** translates events to command bytes and combines music, engine, impacts and recovery on the same Yamaha driver. Both POKEYs feed the stereo output.
- **game/sound_view.py** queues short buffers through pygame. Its audio clock runs in real time. Slowing a replay spaces out commands without changing the oscillator pitch.
- **game/listening.py** generates the graphs and listening clips. Run `python tools/render_sound.py` to export all four WAVs into effects/ using the imported data.
- **tests/test_sound.py** checks the isolated renderer. Run `python tools/check_sound_rom.py` for the 125 engine changes and key controls.

The audio covers the player-one engine and shared crash and helicopter effects. The extra high/low gearshift remains hypothetical. The three pitch ranges in the original audio program are independent of the gearbox experiment.

## Helicopter recovery

Double-click **launchers/helicopter.bat** or run `python play.py --rescue`. You can also press **F12** during practice. The example starts paused with the helicopter in view. Press **R** to see the whole run. **Space** plays or pauses, **comma** and **full stop** step one tick, **Home** goes to impact and **End** goes to release. Minus and plus change playback speed. Red marks the impact and aqua marks the intended return point. Both markers are shown in advance for reference.

| Key | Example |
|---|---|
| 1 | Slot 0, straight into the wall from the grid. |
| 2 | Slot 1, car 4 misses the jump with a speed cap of 8. |
| 3 | Slot 2, full pedal from the grid brings the helicopter in from the opposite side. |
| 4 | Upper wall test from a prepared starting position and speed. |
| 5 | Slot 7 test beginning in the bridge fall state. |

For a live test, try `python play.py --slot 0 --no-hazards`. Hold Up without steering until impact, then lift off. Your car comes back pointing along the road. You can drive before the helicopter finishes leaving. The race keeps running while a car is carried. F2 retains the immediate return for earlier comparisons.

Open **docs/index.html** and choose **Replay a helicopter rescue**. Chapters 41–44 explain how the return position is saved, why the helicopter travels in a straight line and how three different counters affect what you see. The logic is in game/recovery.py, the five repeatable runs are in game/rescue_trace.py and the display is in game/rescue_view.py. Run `python tools/run_tests.py test_recovery.py` with your ROM in assets/.

## Moving gates and shortcuts

Try `python play.py --slot 3 --hazard-stage 7 --inspect-gates` or double-click **launchers/moving_gates.bat**. Accelerate to start the clock. Press **F9** to toggle the inspector, **F5** to pause and **.** to step. **X** shows the wall shapes. **C** highlights the next checkpoint. A checkpoint is an invisible part of the lap, while a moving gate can physically block a car.

Slot 3 has three sliding gates. Slots 4 and 7 have one each. The two rows of numbers show twelve terrain cells. Each covers 8 × 8 pixels. Aqua 00 is clear and each amber value describes a wall shape. The timer must pass the number on the right. Another moving gate can delay the change. “Check” identifies the checkpoint where the route can diverge. The bottom readings show the next number before and after the decision. For example, 3 > 6 allows the driver to bypass checkpoints 3, 4 and 5.

Open **docs/index.html** offline and select **Watch the moving gates**. Chapters 37–40 compare both paths, show the collision map changing and explain the rising posts. Choose **First clear road** on slot 3, then step from 153 to 176. The gate is clear before the computer accepts it. Use the object menu to study individual gates and posts.

The main map covers 512 × 384 pixels. In **4×4 tiles**, white selects one 8 × 8 pixel character. Gold picks out its 32 × 32 pixel meta block. Column 61, row 3 lies in block X 15, Y 0. The position tells you where a block sits on the screen. The block number tells you which reusable picture was placed there.

See game/gates.py for the ROM tables, working terrain, timers and checkpoint branches, game/gate_view.py for F9 and game/gate_replay.py for the offline recordings. The F2 study keeps its original fixed terrain. Run `python tools/run_tests.py test_gates.py` with the ROM in assets/ to repeat the checks.

## Oil, water and tornadoes

Press **F8** to suspend driving and open the independent slot 1 replay. It starts at water contact. Use **1** for water, **2** for oil and **3** for the tornado. Space resumes at quarter speed until the next marked contact. Comma and full stop step back and forward. R starts the approach again. F8 returns to the race. A test controller feeds steering and pedal values to the same car routines used in practice.

In live driving, **F4** shows contact boxes, the tornado trail, the selected car, water flags and recent events. The orange oil box is offset from the object origin. The blue box shows the puddle. A mint box follows the tornado. The clock selects one car each tick. The dot shows which one. F6 cycles the eight oil sites when enabled. F7 cycles four water sites when eligible, including a location override if the clock skipped water. These keys are for experiments and are disabled in the replay. P switches to spanner inspection.

Try `python play.py --slot 1 --inspect-hazards`. The viewer starts at hazard progress 5, threshold column 1 and clock 0 to expose all three hazards. These practice defaults are independent of the rival speed setting. Use `--hazard-stage 0` through `15`, `--column 0` through `3` and `--clock 0` through `255`. An odd initial clock skips the water. Use `--no-hazards` to remove oil, water, tornadoes and rising posts. Sliding gates remain part of the circuit. The F2 computer study keeps its original controlled conditions.

Open **docs/index.html** in docs/ and select **Replay three hazards**. Chapters 32–36 explain the recorded contacts, spinning, speed changes, movement and the object thresholds. See docs/FIDELITY.md for outstanding work. The runtime lives in game/, and tools/run_tests.py runs the regression scripts from tests/. Use `python tools/run_tests.py` for the standard suite.

## Optional experiment · What if Super Sprint had two gears?

Did Atari ever consider a gear lever? We have found no evidence that it did. Fitting a lever for each of the three drivers could have added cost and taken up space on the control panel. Those are possible design trade-offs. We have no evidence that either influenced Atari’s decision about the controls.

With no arguments the game uses the original Atari tables. The same car, course and upgrades are used in each mode.

| Start command | Driving controls |
|---|---|
| `python play.py` | Original Atari handling |
| `python play.py --gears` | Manual, starts in low. Press H to toggle high and low. |
| `python play.py --gears auto` | Automatic upshift at index 16, downshift below 12 |

Windows users can double-click **launchers/manual_gears.bat** or **launchers/automatic_gears.bat**. The original play.bat starts in Atari mode. Press **J** while driving to cycle Atari → Manual → Auto. The mode stays selected across restarts. In the separate F2 study J still runs the jump demonstration.

Low pulls strongly out of slow turns and caps the target at 20. Shift to high around index 16 for the straights. Hold low too long and the car stops gaining speed. Changing down at speed increases engine braking over successive updates. The gear lever never instantly cuts your speed to 20.

### Compare three drivers

Press **Y**. The practice race waits while all three cars run on open ground with the same tuning, wheel and pedal. The standard manual driver shifts on steps 61, 111 and 261. Auto reads its own speed. The upper chart shows the actual speed histories with rings at shifts. The lower chart compares available thrust in Atari, low and high at the Atari car's current speed index. Both experimental cars share these two ratios.

- **F5** pauses. Use comma and full stop to step backward and forward. Home and End jump to the limits.
- **V** uses up to 360 recent driving samples. Drive in Manual first to record your lever changes. An Atari-only recording keeps Manual in low. An Auto recording copies Auto's recorded lever positions into Manual. All replays start from rest with the current tuning and omit track contacts.
- **R** restores the standard test. **Y** or Escape returns to driving. **B** still compares upgrades using original Atari handling.

Open docs/index.html and choose **Try the hypothetical gearbox** for chapters 27–29. Try different shift times and compare steps 54 and 111. The worked examples use stock upgrades.

The added files are gearbox.py for the experimental curves, gears_view.py for the display and test_gearbox.py for tests. The shared replay lives in bench.py. Run `python tools/run_tests.py test_gearbox.py` with your ROM archive in assets/.

## Try a comparison

Press 1 once, then B. Both cars start from rest on clear ground with identical steering and pedal samples. The first top speed upgrade changes the distance travelled even while the speed readings agree. With all levels zero the second car defaults to 5/5/5. Pause with F5 and step with comma and full stop. R replays the standard test. V uses up to 360 of your most recent input samples if available. It starts from rest without collisions, slopes or opponents, so the resulting path can differ from the path on the circuit.

Open docs/index.html and choose **Take the wheel** for chapters 23–26, a scrubber and a table explorer. The guide is included and generated by atlas.py.

## Spanners in practice

Press P to replace the thrust graph with live map addresses. N previews the next site. Press I to queue a test pickup at the selected location, then accelerate or advance one tick with full stop. Press X for the probes. The test replaces the normal lap-two event for this run. Restart with R for a fresh opportunity. The test can award a spanner.

The viewer draws the ROM spanner in diagnostic colours and highlights the winning car. track_updates.py maintains two working words for the pickup. The first probe clears both markers, then the winner receives credit on its scheduled turn. The local selector uses the ROM sequence and a tick counter. It does not reproduce the entire cabinet random-call history. Open the guide at **Explore items** to try the selector and step through placement and contact. Run `python tools/run_tests.py test_track.py` for all eight sites per circuit.


The first car to complete two laps triggers one spanner per practice run. The numbered P rectangles show possible locations. Only the spanner symbol is live. Any car can reach it first. Carry up to seven. The default cost is three, configurable with --cost 2, 3, 4 or 5. The internal bonus is 50 units or 500 displayed points per spent spanner. Earned purchases and free edits use the same levels. Restarting or changing circuits keeps the levels, balance and bonus until the program closes.

The practice session starts on pedal input. It uses the ROM site table with a local counter, immediate purchases, helicopter recovery and simplified wall reactions. There is no coin sequence or championship. Input devices supply calibrated counts. Timing and handling have yet to be compared frame by frame against the cabinet.

- **handling.py** contains Human.steer, accelerate, follow, collect and purchase, plus the ROM table reader.
- **play.py** maps the controls, draws the live instruments and runs the shop.
- **bench.py** runs the same handling code on open ground for the viewer and the offline guide.
- **test_handling.py** checks steering, throttle, grip, purchases, 216 combinations and a recorded lap on slot 2. Run `python tools/run_tests.py test_handling.py`. A test controller generates the wheel samples for the lap. The replay uses only those samples to steer.

## Computer driver study

Press F2 or run `python game/drive.py` directly. These keys apply only in the computer study.

| Key | Action |
|---|---|
| J | Watch a normal jump at quarter speed and pause at touchdown |
| K | Limit speed over the gap and pause at count 31 |
| H | Toggle jump magnifier and counters |
| X | Toggle the enlarged probe view and solid quarters |
| W | Replay the slot 7 wall contact and pause |
| P | Replay the slot 0 car bump and pause |
| Left / Right | Change circuit and restart |
| Up / Down | Change race setting and restart |
| 1–4 or click a car or its row | Select a driver for the panel |
| Space / period | Pause or resume / advance one tick and pause |
| Minus / plus | Change playback speed from ¼× to 4× |
| G / C | Show fine guidance / highlight the next checkpoint |
| T / S | Toggle trails / show only the selected driver |
| R / Esc | Restart / quit |

## Compare two jumps

Press **J** for car 4 on slot 1 at setting 3. The viewer advances to the ramp, follows the jump and pauses when the two landing effects appear. Press period to step through their animation. The artwork row compares sets 2, 0 and 5 with a common heading. The gold border marks what is drawn. Set / drawn compares the requested artwork with the last scheduled drawing update.

Press **K** to repeat the approach. The experiment limits the speed index to 8 only in active zones 2–6. At count 31, press period once. The T-11 timeout branch now sends the car to the recovery point. Press Space and watch it return to the ramp without the speed limit. Both examples hide the other cars and keep them running. S reveals the field. H closes the detail panel. Two taps of plus restore normal playback speed.

Open docs/index.html in a browser and choose Compare two jumps to scrub the same runs side by side. Limits 9 and 10 give a useful comparison. The measurements apply to this particular approach.

## Inspect a collision

Press W. The simulation runs from the grid to the first wall contact for car 3 in this example. The red dot is the rear probe. Cyan points are clear and a gold point indicates a contact suppressed by a route or ramp rule. The translucent red overlay shows the unfiltered wall quarters. Read the mask right to left, with probe 1 on the right. A response of zero can mean that a light scrape already cleared. The label above the magnifier retains the last event.

Press P to pause on a car-to-car bump. The two boxes show the 7 and 12 pixel thresholds centred on the selected car. Look at car 3, then press period to watch the next tick. W and P reset the slot and setting to reproduce these examples. They use the same simulation as normal driving. X switches back to the steering panel. Solo view only hides the other cars on screen.

## Try the crossing

Start on slot 5 at setting 3. Select car 1, press G and C, then slow down. Around tick 305, compare Road heading 0 with Car heading 24. The first car drives south across eastbound guidance. Pause to see its sampled cell. The counter shows completed ticks, so 305 corresponds to tick 304 in the zero-based atlas replay. Car 1 is T-11 car index 0.

## Follow the code

- **jump.py** reads the ramp, pose, displacement and landing effect tables. Flight.update follows $DA98 and $DA3A. return_to_track uses the recovery coordinates selected by $B2EC.
- **test_jump.py** checks slope direction, the distance threshold, time over the gap, artwork scheduling, sparks, recovery and a complete retry. Run `python tools/run_tests.py test_jump.py`.
- **collision.py** translates the wall tests, banked responses and six ordered pairs. Start with advance, probe_wall, classify and pair.
- **test_contacts.py** checks all 1,088 shape and pixel combinations, route filters, thresholds, special responses and eight four-car races. Run `python tools/run_tests.py test_contacts.py --all` to exercise all 128 circuit and setting combinations.
- **driver.py** reads grid starts and probe pairs, converts speed to integer motion and implements the closed-route steering decisions. Start with Drone.step.
- **atlas.py** decodes the map, cars, bridge state, speed and checkpoint tables. Run `python tools/build_atlas.py` to build the offline technical guide. Pass assets/ssprint.dat followed by main_code.asm for an optional fixed-ROM comparison. Keep all the Python modules together. No pygame dependency for this command.
- **drive.py** draws the diagnostic display and runs the tick clock.
- **test_drive.py** isolates guidance with contacts disabled and checks four laps from every starting position on all eight circuits. Run `python tools/run_tests.py test_drive.py --all` for all 16 settings. The tests require the ROM archive and no external packages. Run with normal Python assertions enabled.

The independent four-computer study uses a rounded one-step projection, nominal 60 Hz, normal pace, the first velocity table and closed shortcut paths. It models guidance, speed, checkpoint order and route state. Cars can overlap and remain visible under bridges. Wall contacts use static terrain. Pairs use already integrated positions and the start delay is counted in simulation ticks. Retrieval returns the car immediately. Moving obstacles, shortcut changes, player-specific reactions, wall sparks, landing audio, helicopter animation and race-end logic are outside this study. The palette is diagnostic. Passing the lap tests does not establish frame accuracy against the original machine.

## Inspect traffic cones

Open **launchers/traffic_cones.bat** to start on Track 5 at hazard stage 12. F4 toggles the contact outlines and the remaining cone count. Hit a cone and watch your speed drop to a quarter. On the next pass the same cone is gone. A fresh grid restores it.

In the [Items explorer](index.html#spanners), select Traffic cones. Choose any numbered position on the map or use the site buttons. The picture slider steps through MAME tiles 76B–771. Select Spanner and choose **Follow clock** to return to automatic selection.
