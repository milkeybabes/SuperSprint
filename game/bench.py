"""Replay the same control samples on flat, unobstructed ground."""

from driver import Drone
from gearbox import Gearbox, MODES
from handling import Human, control, exercise


def run(board, tune, samples, mode="atari", shifts=None):
    car = Drone(0, 0, 0, 0, player=Human(tune=list(tune)))
    h = car.player
    h.box = Gearbox(mode)
    path = []
    for t, (wheel, pedal) in enumerate(samples):
        if shifts is not None and mode == "manual":
            h.box.high = shifts[t]
        control(car, wheel, pedal)
        h.update(car, board.performance, t, 0)
        dx, dy = board.vector(h.angle >> 8, car.speed, player=h)
        car.x += dx
        car.y += dy
        path.append(
            [
                car.x / 64,
                -car.y / 64,
                car.heading,
                h.angle,
                car.speed,
                car.target,
                h.slip(car),
            ]
        )
        if shifts is not None:
            path[-1].append(int(h.box.high) if mode != "atari" else -1)
    return path


def standard_run():
    return [exercise(t) for t in range(240)]


def guide_data(board):
    p = board.performance
    samples = standard_run()
    return dict(
        velocity=p.velocity,
        grip=p.grip,
        thrust=p.thrust,
        brake=p.brake,
        pedal=p.pedal,
        samples=samples,
        runs=[
            run(board, t, samples)
            for t in ((0, 0, 0), (5, 0, 0), (0, 5, 0), (0, 0, 5), (5, 5, 5))
        ],
    )


def gear_trial(board, tune=(0, 0, 0), recording=None, shift_tick=60):
    # Wheel, pedal and manual lever position. All cars receive the same first two.
    if recording is None:
        recording = [
            (
                int(78 <= t < 108) - int(208 <= t < 238),
                0 if 108 <= t < 200 or t >= 292 else 63,
                shift_tick <= t < 110 or t >= 200 + shift_tick,
            )
            for t in range(360)
        ]
    inputs = [(w, p) for w, p, _ in recording]
    shifts = [high for _, _, high in recording]
    return dict(
        inputs=inputs, paths=[run(board, tune, inputs, m, shifts) for m in MODES]
    )


def gearbox_data(board):
    curves = [
        [box.values(board.performance, 0, i)[0] for i in range(32)]
        for box in (Gearbox(), Gearbox("manual"), Gearbox("manual", True))
    ]
    return dict(
        curves=curves, trials=[gear_trial(board, shift_tick=n) for n in (20, 60, 92)]
    )
