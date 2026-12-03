"""Ray-march 3D pixel "thug life" sunglasses into ASCII frames.

The glasses are a voxel extrusion of the classic pixel pattern, with arms
that reach back so the shape reads as 3D while it turns. Pure numpy.
Used by build_hero.py.
"""
import numpy as np

# Sparse-to-dense glyphs, ordered by measured ink coverage in JetBrains Mono.
RAMP = " .,-~:;=!|rL}z1Z2w#DRB$W"

# The pixel pattern, front view, matching the classic pixel shades:
# a solid top bar, two identical lenses stepped on the left, and a checkered
# staircase of white glints. '#' = frame, 'o' = glint, '.' = empty.
_LENS = [                 # one lens, rows 1-5 (both lenses are identical)
    "#o#o########",
    ".#o#o#######",
    "..#o#o######",
    "...#########",
    "....#######.",
]
PATTERN = ["#" * 28] + [
    lens + ("####" if r == 0 else "....") + lens for r, lens in enumerate(_LENS)
]
# Mirror image of the reference photo: the hero shows the glasses facing right,
# so the steps and glints flip to the other side too.
PATTERN = [row[::-1] for row in PATTERN]
VOXEL = 0.16           # size of one pixel in world units (square, as in the reference)
VOXEL_Y = VOXEL
DEPTH = 0.12           # half depth of the frame
ARM_LEN = 2.6          # how far the arms reach back
ARM_HALF = (0.045, 0.07)  # thin arms: half width, half height
HOOK_LEN = 0.55        # the ear hook bends down at the end of each arm


def _rot_y(a: float) -> np.ndarray:
    c, s = np.cos(a), np.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def _rot_x(a: float) -> np.ndarray:
    c, s = np.cos(a), np.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def _box(p: np.ndarray, center, half) -> np.ndarray:
    q = np.abs(p - np.asarray(center)) - np.asarray(half)
    return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(axis=-1), 0)


def _boxes() -> tuple[list, list]:
    """Merge each row's runs of pixels into boxes: (frame boxes, glint boxes)."""
    rows, cols = len(PATTERN), len(PATTERN[0])
    x_off, y_off = cols * VOXEL / 2, rows * VOXEL_Y / 2
    frame, glint = [], []
    for r, line in enumerate(PATTERN):
        c = 0
        while c < cols:
            ch = line[c]
            if ch == ".":
                c += 1
                continue
            start = c
            while c < cols and line[c] == ch:
                c += 1
            cx = (start + c) / 2 * VOXEL - x_off
            cy = y_off - (r + 0.5) * VOXEL_Y
            half_x = (c - start) * VOXEL / 2
            if ch == "#":
                frame.append(((cx, cy, 0), (half_x, VOXEL_Y / 2, DEPTH)))
            else:
                # Glints sit a hair in front of the lens so they catch the eye.
                glint.append(((cx, cy, -0.02), (half_x, VOXEL_Y / 2, DEPTH)))
    # Arms: thin rods running back from the outer ends of the top bar,
    # each ending in a short ear hook that bends down.
    arms = []
    arm_y = y_off - VOXEL_Y / 2
    for side in (-1, 1):
        x = side * (x_off - ARM_HALF[0])
        arms.append(((x, arm_y, ARM_LEN / 2), (ARM_HALF[0], ARM_HALF[1], ARM_LEN / 2)))
        hook_c = (x, arm_y - HOOK_LEN / 2 * 0.8, ARM_LEN + HOOK_LEN / 2 * 0.55)
        arms.append(("hook", hook_c, (ARM_HALF[0], ARM_HALF[1], HOOK_LEN / 2)))
    return frame, glint, arms


FRAME_BOXES, GLINT_BOXES, ARM_BOXES = _boxes()
HOOK_ANGLE = np.radians(55)   # how steeply the hook bends down


def _union(p: np.ndarray, boxes: list) -> np.ndarray:
    d = np.full(p.shape[:-1], 1e9)
    for c, h in boxes:
        d = np.minimum(d, _box(p, c, h))
    return d


def _arms(p: np.ndarray) -> np.ndarray:
    d = np.full(p.shape[:-1], 1e9)
    for box in ARM_BOXES:
        if box[0] == "hook":
            _, c, h = box
            q = (p - np.asarray(c)) @ _rot_x(-HOOK_ANGLE)  # tip the hook downwards
            d = np.minimum(d, _box(q, (0, 0, 0), h))
        else:
            d = np.minimum(d, _box(p, *box))
    return d


def _frame(p: np.ndarray) -> np.ndarray:
    return np.minimum(_union(p, FRAME_BOXES), _arms(p))


def scene(p: np.ndarray) -> np.ndarray:
    return np.minimum(_frame(p), _union(p, GLINT_BOXES))


def _normal(p: np.ndarray) -> np.ndarray:
    e = 1e-3
    n = np.stack([
        scene(p + [e, 0, 0]) - scene(p - [e, 0, 0]),
        scene(p + [0, e, 0]) - scene(p - [0, e, 0]),
        scene(p + [0, 0, e]) - scene(p - [0, 0, e]),
    ], axis=-1)
    return n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9)


def render(cols: int, rows: int, angle: float, cell_aspect: float, tilt: float = -0.32,
           view: float = 2.45) -> tuple[list[str], np.ndarray]:
    """Return the frame as text rows plus a per-cell mask of glint cells."""
    half_w = view
    half_h = view * (rows / cols) / cell_aspect
    gx, gy = np.meshgrid(np.linspace(-half_w, half_w, cols), np.linspace(half_h, -half_h, rows))
    # Orthographic camera looking down +z, centred on the glasses' middle.
    centre = np.array([0, -0.15, ARM_LEN * 0.42])
    rot = _rot_y(angle) @ _rot_x(tilt)
    origin = np.stack([gx, gy, np.full_like(gx, -6.0)], axis=-1) @ rot + centre
    direction = np.broadcast_to(np.array([0, 0, 1.0]) @ rot, origin.shape)
    t = np.zeros(gx.shape)
    hit = np.zeros(gx.shape, bool)
    for _ in range(100):
        p = origin + direction * t[..., None]
        d = scene(p)
        hit |= d < 1e-3
        t = np.where(hit, t, t + d)
        if np.all(hit | (t > 14)):
            break
    p = origin + direction * t[..., None]
    n = _normal(p)
    glint = hit & (_union(p, GLINT_BOXES) < _frame(p) + 1e-4)
    light = np.array([0.55, 0.65, -0.55]) @ rot   # from the upper right, the side the glasses face
    light /= np.linalg.norm(light)
    diff = np.clip((n * light).sum(-1), 0, 1)
    half = light - direction
    half /= np.linalg.norm(half, axis=-1, keepdims=True)
    spec = np.clip((n * half).sum(-1), 0, 1) ** 24
    # The frame is black plastic: keep it in the lower-middle of the ramp so the
    # white glints, drawn with the densest glyph, stand out like the real thing.
    shade = np.clip(0.14 + 0.42 * diff + 0.22 * spec, 0, 0.78)
    shade = np.where(glint, 1.0, shade) * hit
    idx = np.where(hit, np.maximum(1, (shade * (len(RAMP) - 1)).round().astype(int)), 0)
    lines = ["".join(RAMP[i] for i in row) for row in idx]
    return lines, glint
