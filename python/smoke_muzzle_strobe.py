"""Smoke test for gizmos/MuzzleStrobe.nk (Nuke 16).

    Nuke16.1.exe -t python/smoke_muzzle_strobe.py

Pastes the .nk into a fresh script, feeds it a constant plate and checks, per frame,
that with the defaults (start 1, length 20, 7 full frames, 3 off frames):
  * exactly 7 frames are at 100%, exactly 3 at 0, every other frame is in [0.15, 1),
  * full and off frames never share a frame, for any seed 0..100,
  * the pattern is the same when read twice and changes with the seed,
  * frames outside the range are untouched,
  * edge cases (0 full, 0 off, full + off >= length, start frame 1001) hold,
  * the image really is plate * intensity (rendered to EXR), and mix 0 gives the plate back.
"""
import os
import shutil
import sys
import tempfile
import nuke

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NK = os.path.join(ROOT, "gizmos", "MuzzleStrobe.nk").replace("\\", "/")

fails = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + ("  " + detail if detail else ""))
    if not ok:
        fails.append(name)


plate = nuke.nodes.Constant()
plate["color"].setValue([0.5, 0.4, 0.3, 1])
nuke.nodePaste(NK)
g = nuke.toNode("MuzzleStrobe")
check("group pasted", g is not None)
g.setInput(0, plate)


def series(first, last, node=None):
    node = node or g
    return [node["intensity"].getValueAt(f) for f in range(first, last + 1)]


def n_full(vals):
    return sum(1 for v in vals if v == 1.0)


def n_off(vals):
    return sum(1 for v in vals if v == 0.0)


def mids_ok(vals, lo=0.15):
    return all(lo <= x < 1 for x in vals if x not in (0.0, 1.0))


v = series(1, 20)
print("defaults:", " ".join("{:.2f}".format(x) for x in v))
check("default off_frames is 3", g["off_frames"].value() == 3)
check("exactly 7 full frames", n_full(v) == 7, str(n_full(v)))
check("exactly 3 frames at 0", n_off(v) == 3, str(n_off(v)))
mids = [x for x in v if x not in (0.0, 1.0)]
check("the other 10 frames are in [0.15, 1)", len(mids) == 10 and mids_ok(v),
      "min {:.3f} max {:.3f}".format(min(mids), max(mids)))
check("mid frames are not all equal", len(set(round(x, 4) for x in mids)) > 5)
check("repeatable", v == series(1, 20))
check("full frames spread over the range",
      all(sum(1 for i, x in enumerate(v) if x == 1.0 and lo <= i < hi) >= 1
          for lo, hi in ((0, 10), (10, 20))))

g["seed"].setValue(5)
v5 = series(1, 20)
check("seed changes the pattern", v5 != v)
g["seed"].setValue(0)
bad = []
for s in range(0, 101):
    g["seed"].setValue(s)
    sv = series(1, 20)
    if n_full(sv) != 7 or n_off(sv) != 3 or not mids_ok(sv) or len(
            [x for x in sv if x not in (0.0, 1.0)]) != 10:
        bad.append(s)
check("seeds 0..100: always 7 full, 3 off, 10 mids in [0.15, 1)", not bad, str(bad))
g["seed"].setValue(0)

# a second paste (named MuzzleStrobe1) is independent of the first
nuke.nodePaste(NK)
g2 = nuke.toNode("MuzzleStrobe1")
check("second paste gets its own name", g2 is not None)
g2["seed"].setValue(9)
g2["full_frames"].setValue(4)
g2["off_frames"].setValue(0)
a = series(1, 20)
b = series(1, 20, g2)
check("pastes evaluate independently",
      n_full(a) == 7 and n_off(a) == 3 and n_full(b) == 4 and n_off(b) == 0 and a == v and a != b)
nuke.delete(g2)

check("outside the range is untouched",
      series(-5, 0) == [1.0] * 6 and series(21, 40) == [1.0] * 20)

# off frames
g["off_frames"].setValue(0)
check("0 off frames: no zeros, still 7 full", n_off(series(1, 20)) == 0 and n_full(series(1, 20)) == 7)
for m in (1, 2, 5, 10, 13):
    g["off_frames"].setValue(m)
    vm = series(1, 20)
    check("off {} gives exactly {} zeros and 7 full".format(m, m),
          n_off(vm) == m and n_full(vm) == 7 and mids_ok(vm))
g["off_frames"].setValue(3)

# full frames (off frames out of the way)
g["off_frames"].setValue(0)
g["full_frames"].setValue(0)
v0 = series(1, 20)
check("0 full frames, 0 off: all frames are mids", n_full(v0) == 0 and n_off(v0) == 0 and mids_ok(v0))
g["off_frames"].setValue(3)
v03 = series(1, 20)
check("0 full frames, 3 off: 3 zeros, no 100%", n_full(v03) == 0 and n_off(v03) == 3)
g["off_frames"].setValue(0)
g["full_frames"].setValue(20)
check("full frames = length: all 100%", series(1, 20) == [1.0] * 20)
g["full_frames"].setValue(50)
check("full frames > length: all 100%", series(1, 20) == [1.0] * 20)
for n in (1, 3, 13, 19):
    g["full_frames"].setValue(n)
    check("full frames {} gives exactly {}".format(n, n), n_full(series(1, 20)) == n)

# full + off more than the range: off gets cut back, full is kept, every frame is an event
g["full_frames"].setValue(15)
g["off_frames"].setValue(10)
vo = series(1, 20)
check("full 15 + off 10 > length: 15 full, 5 off, no mids", n_full(vo) == 15 and n_off(vo) == 5)
g["full_frames"].setValue(20)
g["off_frames"].setValue(5)
check("full 20, off 5: all 100%, no zeros", series(1, 20) == [1.0] * 20)
g["full_frames"].setValue(7)
g["off_frames"].setValue(3)

g["start_frame"].setValue(1001)
g["length"].setValue(24)
vs = series(1001, 1024)
check("start 1001 length 24: 7 full, 3 off, outside untouched",
      n_full(vs) == 7 and n_off(vs) == 3 and series(1000, 1000) == [1.0]
      and series(1025, 1025) == [1.0])
g["start_frame"].setValue(1)
g["length"].setValue(20)

g["off_level"].setValue(0.2)
vl = series(1, 20)
check("off level 0.2: no zeros, 3 frames at 0.2, rest unchanged",
      n_off(vl) == 0 and sum(1 for x in vl if abs(x - 0.2) < 1e-9) == 3
      and all(a == b for a, b in zip(vl, v) if b != 0.0))
g["off_level"].setValue(0)
check("off level 0 is the default", series(1, 20) == v)

g["min_level"].setValue(0.5)
g["curve"].setValue(1)
vc = series(1, 20)
check("min level 0.5 / curve 1 keeps mids in [0.5, 1)", mids_ok(vc, 0.5))
g["min_level"].setValue(0.15)
g["curve"].setValue(2)


# The image really is plate * intensity. Node.sample() ignores the frame in a
# headless session, so render real frames to EXR and read them back.
def set_raw(node):
    for cs in node["colorspace"].values():
        if cs.lower().split("/")[-1].strip() == "raw":
            node["colorspace"].setValue(cs)
            return


def render_and_read(tag, first, last):
    d = tempfile.mkdtemp(prefix="muzzle_strobe_").replace("\\", "/")
    w = nuke.nodes.Write(file="{}/{}.####.exr".format(d, tag), file_type="exr",
                         datatype="32 bit float", inputs=[g])
    set_raw(w)
    nuke.execute(w, first, last)
    nuke.delete(w)
    out = {}
    for f in range(first, last + 1):
        r = nuke.nodes.Read(file="{}/{}.{:04d}.exr".format(d, tag, f), first=f, last=f)
        set_raw(r)
        out[f] = r.sample("red", 10.5, 10.5)
        nuke.delete(r)
    shutil.rmtree(d, ignore_errors=True)
    return out


want = series(1, 20)
got = render_and_read("mix1", 1, 20)
check("rendered output = 0.5 * intensity on all 20 frames",
      all(abs(got[f] - 0.5 * want[f - 1]) < 1e-4 for f in range(1, 21)),
      " ".join("{:.2f}".format(got[f]) for f in range(1, 21)))
check("render has 7 frames at the full 0.5 and 3 frames at exactly 0",
      sum(1 for f in got if abs(got[f] - 0.5) < 1e-5) == 7
      and sum(1 for f in got if got[f] == 0.0) == 3)
g["mix"].setValue(0)
got0 = render_and_read("mix0", 1, 20)
check("mix 0 renders the plate unchanged", all(abs(v - 0.5) < 1e-5 for v in got0.values()))
g["mix"].setValue(1)

check("no node errors", not any(n.hasError() for n in nuke.allNodes(recurseGroups=True)))

print("RESULT", "FAIL: " + ", ".join(fails) if fails else "ALL PASS")
sys.exit(1 if fails else 0)
