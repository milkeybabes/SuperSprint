# Race recording and verification

[Back to the README](../README.md) · [Cabinet test](../docs/index.html#shared)

Commands start in the project root. The input recording and comparison tables stay separate from the game. For optional MAME playback, copy `race.inp` and the two files in `mame/` beside your MAME executable. Use a separate directory for new captures to preserve the reference data.

## One clock for live play and replay · Chapter 98

Choose **Verify the cabinet** in docs/index.html. Step across frame 1300 to see driving continue during a missed collision pass. Then compare frame 1412, where the driving count holds at 625. The eight busy foreground samples and one busy interrupt have different effects.

From the project root run `python tools/run_tests.py test_cabinet_drive.py`. This independent test presses 5, 1, 1 and Enter, waits through the grid, then supplies calibrated wheel and pedal samples to the cabinet input latch. It reaches the Winner’s Circle before opening the reference positions. It tests gameplay from that latch onward. It does not test a physical controller, replay the menu timings or use MAME to pace the race.

The recorded solo race has 2,254 screen samples and 2,253 driving updates. Blue wins on frame 3040 with four laps. The other cars finish the recording with three each. All 9,016 car records and 2,254 Blue targets agree. Seven display readings differ. The two- and three-seat checks exercise the same scheduler across a redraw and a new grid. Multiplayer timing remains an extrapolation from solo play.

Follow Cabinet._race_frame in game/play.py. Championship.start creates a fresh RaceClock and ScoreWork for each grid. Interrupt entry advances the request byte at 051A. A busy handler at 0515 can prevent a new 0514 driving update while queued object motion becomes visible. A busy foreground can suppress the pair call at 5524 while driving continues. Scoreboard.update follows the display phase at 0DE2. Estimated sampling delays only affect the reported counter. Practice and the isolated studies retain their own clocks.

## When the scoreboard changes the outcome of a race · Chapter 97

Open **docs/index.html** and choose **One check, two drives**. Replay the encounter or select a point on the checkpoint chart. The experiment adds a single Blue–Yellow contact test to the native replay at sample 1300. Both runs use the same inputs. Blue finishes lap one 35 frames earlier with the extra check, then completes no further laps before the recording ends. The driver could have adapted to the changed line in live play.

Run `python tools/score_outcome.py` to regenerate docs/One_check.csv. The original run is checked against all 9,016 reference car records after simulation. The optional extra test is confined to this experiment. Normal replay and live play leave this extra check disabled. The seven display-counter differences are accepted as the limit of this timing study.

## Scoreboard timing · Chapter 96

Choose **Inspect the scoreboard** in the atlas to compare the earlier and revised estimates for each screen sample. The sampling calculation in game/score_work.py counts the numeric work for the recorded solo race. Its thresholds are calibrated on this drive. It does not adjust car movement, the next foreground pass or live play. All 9,016 car samples still agree, with 2,247 of 2,254 display samples matching. The seven exceptions are 1236, 1429, 1558, 2522, 2564, 2779 and 3036.

The input remains controls.csv. The generated replay/native_score.csv lists each scheduled pass, colour initials, glyph count, decimal subtractions, work estimate, budget and delay decision. The fixed audit in docs/Score_audit.csv compares against MAME. A phase of -1 means no new display job was started. The chapter 95 audit is retained as a baseline.

## Native race clock · Chapter 95

Run **launchers/replay_drive.bat** after the one-time import. Space plays or pauses, Left and Right step, 4 jumps to Yellow, Esc exits. The silent viewer shows the counters in hex. The native run reads only replay/controls.csv for race input. It writes replay/native.csv and replay/native_clock.csv. For a console run use `python replay.py --headless`.

**launchers/replay_compare.bat** runs the model first, then opens SS_drive.csv to compare positions and other fields. Cyan is MAME and gold is Python. **launchers/replay_every_pass.bat** runs the comparison with uninterrupted foreground checks. SS_pairs.csv is historical evidence only.

Open docs/index.html and choose **Run the native clock**. The audit in docs/Clock_audit.csv uses decimal values. See game/race_clock.py for the shared scheduler. It starts at display phase 1 and calibrated sound poll phase 15. The duration of full redraws and coincident wall and sound requests is estimated. All 9,016 seven-field car samples and all drive counter samples agree on this recording. The earlier model differed on 31 of 2,254 display samples. This is a screen-level model for the recorded solo drive. Chapter 98 applies the scheduler to live races.

Run `python replay.py --compare --headless` to regenerate comparison.csv. Each update has four rows for Blue, Red, Yellow and Green, numbered 0 through 3. Coordinates are the motion-object origin in units of 1/64 pixel with Y increasing upwards. The centre on screen is X divided by 64 plus 16 and 496 minus Y divided by 64, using integer division. The separate nose heading has 32 steps. Travel angles and speeds use eight fractional bits. The contact label persists until another contact.

The previous comparison is in first_attempt.csv. The old reference.csv contains saved positions and visible.txt contains image matches. Those files are historical. The original logger in mame is retained for reference. To repeat playback use the isolated calibration kit, since normal NVRAM can change the start time.

