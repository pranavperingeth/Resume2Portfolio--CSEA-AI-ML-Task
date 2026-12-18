"""Pipe render output here for stills, or pass the renderer path for motion."""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image

output = Path(__file__).resolve().parents[2] / "frontend" / "src" / "assets"
models = (
    "cube coil gear chip molecule flask helix crystal towers bridge "
    "turbine bearing satellite signal orbit knot wave layers gem bloom"
).split()


def read_frame(stream, size):
    pixels = stream.read(size * size * 4)
    return Image.frombytes("RGBA", (size, size), pixels)


def animate(index):
    count, size = 37, 448
    args = [sys.argv[1], str(index), str(count), str(size)]
    with subprocess.Popen(args, stdout=subprocess.PIPE) as renderer:
        frames = [read_frame(renderer.stdout, size) for _ in range(count)]
    if renderer.returncode:
        raise RuntimeError(f"Render failed for {models[index]}")
    frames[0].save(
        output / "motion" / f"{models[index]}.webp",
        save_all=True,
        append_images=frames[1:] + frames[-2:0:-1],
        duration=46, loop=0, quality=78, method=3,
    )


if len(sys.argv) == 2:
    (output / "motion").mkdir(exist_ok=True)
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(animate, range(len(models))))
else:
    (output / "art").mkdir(exist_ok=True)
    for model in models:
        image = read_frame(sys.stdin.buffer, 960)
        image.resize((720, 720), Image.Resampling.LANCZOS).save(
            output / "art" / f"{model}.webp", quality=92
        )
