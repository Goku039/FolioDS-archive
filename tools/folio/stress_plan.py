"""Independent jobs for full navigation coverage and optional frame replays."""
WIDTHS = (640, 1024)
BATCHES = 50
NAVIGATION = {f'extended-{width}-{part}': (width, range(part*25, (part+1)*25))
              for width in WIDTHS for part in range(2)}
# The headless renderer advances the UI by 1/60 second per frame.
REPLAY_FRAMES = 2 * 60 * 60 * 60
REPLAY_WORKERS = 8
BLOCK = 600


def replay_range(worker, workers=REPLAY_WORKERS):
    if workers not in (1, REPLAY_WORKERS) or worker not in range(workers):
        raise ValueError('Invalid replay worker')
    blocks = REPLAY_FRAMES // BLOCK // workers
    return range(worker*blocks, (worker+1)*blocks)
