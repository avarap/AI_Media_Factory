"""Curl: three seconds of preparation, six four-second cycles, three seconds of rest."""

from dataclasses import dataclass

FPS = 24
REPS = 6
HALF = 2 * FPS
START = 3 * FPS
END = START + 2 * HALF * REPS
FRAMES = END + START


@dataclass(frozen=True)
class Moment:
    pose: int
    rep: int
    phase: str
    remaining: int
    progress: float


def moment(i):
    if not 0 <= i < FRAMES:
        raise ValueError(i)
    step = (i - START) % (2 * HALF)
    phase = "lift" if step < HALF else "lower"
    if i < START or i >= END:
        phase = "ready" if i < START else "rest"
        step = 0
    progress = max(0, min(REPS, (i - START) / (2 * HALF)))
    rep = max(0, min(REPS, (i - START) // (2 * HALF) + 1))
    return Moment(min(step, 2 * HALF - step), rep, phase, (FRAMES - i + FPS - 1) // FPS, progress)
