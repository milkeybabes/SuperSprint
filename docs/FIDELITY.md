# Accuracy and limitations

[Back to the README](../README.md) · [Recorded race](../replay/README.md)

## Remaining checks

- The shared cabinet uses per-seat credit and Start keys, keyboard event order and a single optional mouse for blue. The original reads credit bytes and polls admission on its interrupt schedule. The local interface handles credit and Start immediately during play. It accepts reservations during racing, decisions and purchases. A credit entered during the results tally can be used afterwards. The F3, F6 and F7 selection shortcuts and --players bypass physical coin handling.
- The late-join and race decisions follow C9D2, C9F8, 886C, 9F44, 6296 and 6750. The side panel, car badges and parallel continue interface are diagnostic overlays. Multiplayer moves on when all decisions are resolved. The original interstitial animation timing, individual sound mix and simultaneous physical cabinet input have not been compared frame by frame.
- The multiplayer pickup selector uses the running allowance and collection counts at 01A0 and the FB56 checkpoint list. The native simulation checks once per tick. Original object dispatch timing, same-tick pickup races and a second spawn coinciding with collection can differ. The course grid and simulation controls are shared, with independent steering, progress and upgrades. All 16 scripted runs finished. The driving scripts are test inputs, not recordings of human play.

- The attract loop folds setup phases into page changes. The four drivers now sample the buffered guidance cells and share moving gate terrain. The cars are held while the flag and text clocks run at the finish. The 14,923-frame MAME recording covers complete demos on Tracks 2–8 and 263 frames of Track 1. Chapter 76 gives the measured windows and cropped frames. Blue passes beneath five decks. The seven complete AVI windows each include six extra background frames compared with the logged race phase. The attract loop retains gate direction between courses and advances the doors through the finish hold. A fresh paid race still creates its own gate state. The ordinary Track 6 demo has two crossings. Enabling a ramp handler alone does not demonstrate a jump.

For each sliding gate, we compared every captured frame with the 14 possible door pictures over the decoded background, using the union of the door pixels. A pose matched exactly on 1,288 of 1,288 frames on Track 3, 1,080, 1,080 and 1,065 of 1,128 on Track 5, and 2,037 of 2,058 on Track 8. Other objects can overlap the mask. This tests art, placement and palette independently of which pose the simulation chooses on that tick. The track inspector keeps its diagnostic colours. Rising posts remain unverified.

The credit test compares both 512 × 384 title images and the top 32 and bottom 8 rows of the Track 6 demo with the supplied MAME screenshots. The car positions are outside this comparison. Prompt changes use a local 128-update half cycle. The page clock restarts on each new page and on an accepted coin.

Dynamic hazards, coin polling, blanking and interrupt timing in the demo are unverified. The demonstration uses saved station scores and one coin per credit. The local keys update station status immediately. Physical switch timing and the exact phase of each credit transition remain unverified.
- Initials use the wheel and pedal latch or an Enter pulse. Unfilled letters become spaces at timeout. A credit during entry switches the interface to continue. Persistence models the score region only. The 6502 comparison covers 64 accepted insertions and complete readbacks, excluding bus delays and EEPROM write timing.

- The default single-player sequence uses the original menu directories, characters and palette tables. The selector uses the ROM wheel, coloured pointer and RGBI tables. The race uses the original alpha characters on the track. Diagnostic controls and telemetry remain outside the playfield. Ground cars use playfield pen bit 3 for foreground masking. Bridge, jump and rescue priorities still need independent checks. Physical cabinet switches remain outside scope. A local credit key and Enter stand in for cabinet input. The continue prompt uses a simplified 60-tick return transition.
- The championship counts one elapsed-time unit per six driving ticks. The original clock at AC52 depends on motion calls. Recovery and interrupt scheduling can shift it. The score uses the translated progress and bonus paths. Other cabinet awards, score overflow behaviour and timing against hardware remain unverified. The zero-inclusive counter at 653C is retained. The Winner’s Circle prints the ROM characters for each counter separately from the credited total.
- The cabinet sound schedule matched 67,010 FM writes and 2,832 ownership snapshots from the supplied 6502, including continue, purchase and the next engine start. Menu and race share one driver. The test uses fixed status inputs and command times. The integrated drive checks game transitions separately.

- The local player is native Python. Its 13 selectable requests and two interaction schedules matched the saved 6502 fingerprints for 448,165 ordered Yamaha writes and 21,125 ownership snapshots. Each scenario uses fixed status inputs. The checks cover the player, not every board command, self-test, coin service or arbitrary sound script. The timed verification intervals are 10 seconds and 3 seconds per request. Longer runs are smoke tests only.
- The stereo model groups writes in 8 ms intervals with a nominal 250 Hz interrupt clock. Audio queueing can put the display ahead of the sound. Feedback, noise, modulation, envelopes, detuning, stereo balance and analogue filtering remain approximate.
- The chord study independently checks 29,012 ordered writes. The HTML contains only newly authored audio exercises and effects. Local playback still needs the two original sound ROMs.

- The sound test compares 125 changes of engine range and pitch against a separate 6502 trace. It checks order, not exact IRQ or sample timing. The earlier isolated renderer uses a nominal 250 Hz control clock, a simplified latch and 24 kHz mono Python FM. The four-operator patches are read from the sound ROMs. Envelope shape, detune, modulation, feedback, mix levels and fade times are approximations.
- Race playback combines all Yamaha effects and music on one eight-channel driver. In practice mode only, the local grid substitutes for the selection screen. The first pedal input triggers 29 and 42. The 04F4 count, 6502 reset command 05, rotating finish cue and FC00 delay come from the program. The results timing assumes one tick per BB1E wait, ignores drawing time and holds the cars still. Skipping results manually advances the index. The shop pauses the race with an independent driver and approximates purchase pacing. It omits the continue screen.
- Each human has separate engine and tyre command IDs. Wall requests follow the existing contact counter. The spanner request follows the simulated credit. Rescue sounds follow each car’s phase transitions. F2 and F8 remain silent. F12 reconstructs the current phase when seeking. Neither CPU latch contention nor exact interrupt phases are reproduced. Very long manual pauses with hundreds of single steps can discard old pending events.
- POKEYs supply skids, landing sparks and the shop pip. First-player water is Yamaha 5E via FBA6 and F580. The isolated tests match 1,714 nine-byte register snapshots. Concurrent POKEY priority, repeated commands, exact noise phase, counter pairing and sample timing are approximate.
- test_race_audio.py compares an uninterrupted 20-command FM schedule against the original 6502 with fixed status inputs. All 44,549 writes and 1,672 voice lists agreed. The schedule exercises the selection fade over the engine, crash and rotor, then reset, finish, fade and purchase. It checks the response to supplied commands. A separate drive tests when the simulation sends them. Hardware timing and loudspeaker output have not been compared.

- Live practice runs $B1CA, $B574 and $B62A as native state updates. The F2 baseline retains the immediate return. Rotor updates use parity and explosion updates use a four-way selector. Simulation ticks approximate the cabinet scheduler. The first frame, actual input sampling after release and projected position versus visible car position need comparison with MAME. The viewer retains the crossed position at handoff.
- Recovery uses diagnostic colours and direct sprite drawing. It does not emulate allocation, sprite priorities, shared temporary-object limits or the complete sound-command queue. The two grid examples, speed cap, upper-wall setup and injected fall are repeatable tests of this implementation. They are not arcade recordings.

- Live sliding gates and rising posts use translated placement, timing, artwork and map writes. Logic and animation run before car probes on the local tick. The viewer starts with the decoded terrain and initial pose. First-frame phase, exact hardware timing, priority and overlap with other map writes need cabinet comparison. The post inhibit byte $0EC4 is assumed clear. The F2 fixed-map tests are separate from the three new live traces.
- Shortcut decisions use the bank $0C checkpoint branches and existing steering model. A progress adjustment records eligibility. It does not prove that a car went through the opening. The four-lap trigger is active in the driving view. The championship ranks all four cars by the resulting progress words.

- The three moving-object tests, placement tables, spin flags, water latch, tornado steering and artwork records are translated from the supplied T-11 listing and ROM set. Timing uses one object pass per simulation tick, a local random cursor and a local starting clock. The original scheduler runs distinct passes. Exact site sequences, velocity changes, overlap ordering, animation phase and frame parity still need comparison.
- $E6D4 has mutually exclusive unsigned X bounds in this listing. Keep the literal branch until checked against hardware state. Offscreen tornado motion can occur. No extra confinement was added.
- The hazard overlay uses diagnostic palettes, simplified layering and a flash ring. Verify colours, priorities, wall interruptions during spins and car interactions. The spanner now uses the original motion-object tile.
- The optional two-speed transmission is a hypothetical experiment. Hazard progression is selectable. The separate disappearing quarter-speed obstacles, full cabinet service logic and input calibration remain outside this build.
- Tests establish local reproducibility. The existing fixed-program comparison has one discrepancy at $FC8A. The supplied listing does not contain a complete byte-for-byte reference for every bank.

## Colour checks against MAME

Run `python tools/run_tests.py test_palette.py` from the project folder. The test renders RGB frames in memory. The expected digests come from two 512 × 384 captures.

* The whole blue selection screen matches at heading 11 during the red highlight.
* Track 1 matches across the full width from row 40 through 359 inclusive with all four cars set to the captured poses. This checks the grandstand shadow as well as the cars. A second comparison covers the full 512 × 384 image, with green at 40 points, the score timer at 192 and red and yellow advertising INSERT COIN. Both match. The test sets those conditions directly and does not measure the timing of an actual cabinet.
* The test also loads all eight tracks and draws all 32 wheel positions for each of three seats. Those additional renders check coverage. They have no corresponding reference captures.


## Race sequence checks

The cabinet uses the AVI rate of 60.096 updates per second. The GET READY hold is 45 vertical blanks. The course artwork is decoded before that hold. The cabinet uses the measured setup delays of 51 and 49 updates before the 45-count hold. The wipe pattern and interrupt phase remain approximate. The first local flag starts with the divider at zero. The engine and ending commands are tested at the game boundary. They pass through the existing audio buffers, so the audible edge can lag the picture.

The flag and scoreboard keep updating while the cars stop. Incidental hazards and rescues are held with the race in this implementation. The podium spectator delays use the BE12 table with the local finish clock in place of the original interrupt counter and cursor. The timing tests use synthetic lap transitions and real ROM data. Chapter 89 compares a solo MAME 0.289 recording against the game. See MAME_frames.csv and tests/test_capture.py. The measured delays for one winning route are used on other routes too. The test injects lap four and checks the command schedule. It does not replay the input file or compare the output mixes sample by sample. The earlier full-screen reference test represents a race after the green flag has retired.

## Chapter 90 · Historical INP-only replay

The playback uses controls from the supplied INP. The Python run never snaps to the reference path. The camera alignment uses a three-frame offset measured on the opening straight. The full 2,254-update comparison gives 1,932 exact sprite observations. At 908 the first difference in Blue’s heading is one step. At 910 the first observed centre difference is one pixel. At 1054 there is a large speed discrepancy during contact. Red and Yellow have earlier differences. The Python car never completes lap one. Earlier timing tests still inject a win for the purpose of isolating the finish sequence.

## Chapter 92 · Calibrated drive (historical baseline)

The new trace agrees with the first recording across 2,254 updates for all four cars on the shared fields of speed, heading, progress, laps and the two saved coordinates. Blue’s target also agrees. Python receives only two logged inputs. Comparing raw position, heading, speed, travel angle, laps and progress yields exact agreement through 1299 inclusive. Yellow differs at 1300 and Blue at 1302. The first four-lap win belongs to the MAME replay. Python reaches one lap by that time. The measurements cover a solo drive on Track 1. The timing changes apply to the cabinet race. Practice retains the immediate probe path.

### Attract log comparison

The first tour in SS_attract.csv supplied 10,267 race samples. Tracks 2–8 were complete. Track 1 ends after 226 samples. The headless cabinet starts from boot and drives itself. The comparator advances through intervening title and score pages independently. It uses gaps in the capture to identify new races. It never loads positions, seeds or input values from the recording into the cabinet.

The 56 fields are eight shared values (course, slot, clock, hold, live, queued, contact and site) and twelve per car (X, Y, heading, speed, expected checkpoint, progress, laps, road cell, partner, spanners, route and close mask). All 574,952 comparisons agreed. Coordinates refer to the latched object origin in units of 1/64 pixel. The test excludes screen pixels, sound, title and score page durations, and the other logged registers. The extra foreground interval once per 256 scoreboard phases is a timing model calibrated against this capture. It is not a cycle-level T-11 simulation.

The demo preserves the driving clock, road addresses, gate directions and wallets across courses. Green collected all three spanners, on Tracks 2, 7 and 8. The cabinet uses the horizontal component after the quadrant swap on the jump. The isolated jump and hazard lessons keep their earlier pre-swap calculations for their recorded experiments.

### Can we repeat a demonstration?

Run `python tests/test_demo_repeat.py assets/ssprint.dat` to compare two fresh starts across two tours each. Corresponding tours match across boots. The tours themselves can differ because the clock and road addresses carry forward. The first Python tour took 10,995 updates and the second 10,954. A second MAME tour was not recorded.


## Rechecking a paid race after the attract fixes

The original capture and the second MAME run used byte-identical INP recordings. The first trace saved recovery locations in x_raw and y_raw. Comparing those with the cars on screen would report thousands of false differences. The second trace records both locations. Its saved coordinates agree with the first capture for all four cars on frames 787–3040.

The cabinet receives only wheel and calibrated pedal values during the drive. After the results appear, test_cabinet_drive.py checks the controls, the first capture’s speed, heading, progress, laps, Blue target and driving counter, and the second capture’s moving origins and travel angles. All 9,016 seven-field records agree before and after the change. Display phase still differs at frames 1236, 1429, 1558, 2522, 2564, 2779 and 3036.

The live clock decides when foreground work can run. The demonstration estimates that delay every 257 updates. Both now suspend gate timers for the missed pass. Gate direction is shared across grids, including grids without doors. The paid gate test deliberately advances a timer to its limit and checks the next two grids. The later Track 5 video adds a visual comparison below.

The demonstration retains its rolling start counter, inherited road samples, all-drone pickup selection and probes during the finish hold. Paid races have their own start, player pickups and results handling. The driving comparison ends at the winning frame. It does not verify every post-finish update, sound or pixel.

## Track 5 paid race on video

Frame numbers start at zero. The red area in each 48 × 13 gate window distinguishes six visible states. The windows start at (144, 96), (200, 182) and (144, 264). The nearest red pixel counts are 0, 24, 56, 98, 130 and 208. This rejects a single stray red pixel on frame 2768. Track5_gates.csv pairs successive changes by door with a fresh Track 5 cabinet run. Step 0 means open and 5 means shut. The first middle gate change at frame 1392 corresponds to Python update 9, so the lead equals the video frame minus 1383 minus the Python update.

This test used a stationary player and triggered the finish at update 2054 to compare the hold. It did not replay the recorded inputs. Of 150 paired changes, 30 align exactly, five lead by one frame, 89 by nine, 11 by ten and 15 by eleven. Two additional top gate changes occur at updates 2224 and 2232. No timing offsets were added to the game. Exact collision timing remains unverified.

The red 150, 150, 150 and 100 appeared in that order in the recording. The game draws sites and types independently from the shared selector. The tests check both award amounts, their displayed artwork, pickup expiry, score persistence and the podium amounts from the displayed times. They do not assert the same draw sequence as the AVI.

## Traffic cones and the Items explorer

The game initialises objects 1B–1F from F696. The first four entries are type 08. The fifth is type 03, skipped at 9F5C. The 9D40 routine uses a stride of five. Adding 1B to the indexed operands 51BD and 51E5 gives the first X and Y bytes at 51D8 and 5200. The fifth coordinate is available for inspection only.

E39C handles the picture changes. E59E tests one car per foreground pass using DDCA. The speed word shifts right twice and the cone enters its removal sequence. Human contacts request the station-specific effect through FBAC. Tests cover the four difficulty columns, all stages and courses, both selector outcomes, collision boundaries, one-time speed loss, animation, audio request and a new grid. The palette is approximate. No late-stage MAME capture has verified the exact contact frame, colours or sound.
