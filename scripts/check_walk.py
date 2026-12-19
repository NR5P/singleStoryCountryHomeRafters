"""Can you walk into every room? Uses the walkthrough's own colliders (walls, doors standing open, furniture, appliances,
fixtures) and its walker (8.64 in. radius, body from 11 in. to 67 in. over the floor), floods the floor from just inside the
front door, and reports every room that can't be reached, and how much of each room's floor you can stand on.

    .venv/bin/python scripts/check_walk.py
"""
import contextlib
import io
import os
import sys
import tempfile
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np  # noqa: E402
import make_walkthrough as W  # noqa: E402
import options  # noqa: E402
import structure as S  # noqa: E402

RAD = 0.72 * 12.0           # the walker's radius in the walkthrough (RAD = 0.72 ft)
LO, HI = 0.95 * 12.0, 5.6 * 12.0
STEP = 1.0                  # grid, inches
START = (540.0, 30.0)       # just inside the front door
# rooms you walk into (reach-in closets and the coat closet are opened, not entered)
SKIP = ("CL.", "COAT")
GREAT = {"LIVING": (386.25, 6.5, 520.0, 170.0), "DINING": (520.0, 6.5, 665.5, 236.0), "KITCHEN": (434.25, 236.0, 665.5, 377.5)}


def walkable():
    with contextlib.redirect_stdout(io.StringIO()):
        W.main(tempfile.mkdtemp())
    FF = S.FF
    x0, y0, x1, y1 = -12.0, -12.0, S.L + 12.0, S.D + 12.0
    nx, ny = int((x1 - x0) / STEP) + 1, int((y1 - y0) / STEP) + 1
    blocked = np.zeros((ny, nx), dtype=bool)
    xs = x0 + np.arange(nx) * STEP
    ys = y0 + np.arange(ny) * STEP
    for (a, b, c, d, z0, z1) in W.COLL:
        if z0 >= FF + HI or z1 <= FF + LO:
            continue
        ia, ib = np.searchsorted(xs, a - RAD), np.searchsorted(xs, c + RAD)
        ja, jb = np.searchsorted(ys, b - RAD), np.searchsorted(ys, d + RAD)
        if ib <= ia or jb <= ja:
            continue
        sub = blocked[ja:jb, ia:ib]
        X, Y = np.meshgrid(xs[ia:ib], ys[ja:jb])
        dx = np.maximum(np.maximum(a - X, 0), X - c)
        dy = np.maximum(np.maximum(b - Y, 0), Y - d)
        sub |= dx * dx + dy * dy < RAD * RAD
    return blocked, xs, ys


def flood(blocked, xs, ys, seed):
    i, j = int(np.searchsorted(xs, seed[0])), int(np.searchsorted(ys, seed[1]))
    seen = np.zeros_like(blocked)
    if blocked[j, i]:
        return seen
    q = deque([(j, i)])
    seen[j, i] = True
    H, Wd = blocked.shape
    while q:
        r, c = q.popleft()
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            rr, cc = r + dr, c + dc
            if 0 <= rr < H and 0 <= cc < Wd and not seen[rr, cc] and not blocked[rr, cc]:
                seen[rr, cc] = True
                q.append((rr, cc))
    return seen


def check():
    blocked, xs, ys = walkable()
    seen = flood(blocked, xs, ys, START)
    p = options.plan_C()
    rooms = {rm["name"]: rm["r"] for rm in p.rooms if not any(rm["name"].startswith(s_) for s_ in SKIP)}
    rooms.update(GREAT)
    probs, notes = [], []
    for nm, (a, b, c, d) in rooms.items():
        m = (xs[None, :] > a + 1) & (xs[None, :] < c - 1) & (ys[:, None] > b + 1) & (ys[:, None] < d - 1)
        reach = (seen & m).sum()
        free = (~blocked & m).sum()
        if reach == 0:
            probs.append(f"PROBLEM {nm}: you can't get into it from the front door ({free} sq in. of open floor inside, none reachable)")
        elif reach < 0.6 * free:
            probs.append(f"PROBLEM {nm}: only {reach / 144:.1f} of its {free / 144:.1f} sq ft of open floor can be reached (something blocks the way in)")
        else:
            notes.append(f"note    {nm}: {reach / 144:.1f} sq ft you can stand on, all reachable")
    return probs, notes


if __name__ == "__main__":
    pr, nt = check()
    for s in nt + pr:
        print(s)
    print(len(pr), "problems")
