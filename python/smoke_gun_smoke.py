"""Smoke test for gizmos/GunSmoke.nk (Nuke 16, needs a NukeX licence for the particles).

    L:/Apps/Nuke16.1v4/Nuke16.1.exe -t python/smoke_gun_smoke.py

Pastes the .nk into a fresh script (separate process from the builder) and checks:
  * paste works twice, the copies are independent, no node errors,
  * the smoke lands on "emitter pos" in the img's pixel space, on a plate that is not the
    root format (2048x858 plate, HD root),
  * smoke-only output is premultiplied (rgb <= alpha) and alpha stays in [0, 1],
  * a burst that ends before the first plate frame still leaves smoke there (pre-roll),
  * fractional linger rates (0.3 / frame) still emit,
  * after emission stops, the smoke fades smoothly to 0 (no pop when particles die),
  * motion blur samples > 1 renders,
  * mix 0 gives the plate back.
Images are rendered to EXR and read back: Node.sample() ignores the frame when headless.
"""
import os
import shutil
import sys
import tempfile
import nuke

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NK = os.path.join(ROOT, "gizmos", "GunSmoke.nk").replace("\\", "/")
W, H = 2048, 858
fails = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + ("  " + detail if detail else ""))
    if not ok:
        fails.append(name)


def set_raw(node):
    for cs in node["colorspace"].values():
        if cs.lower().split("/")[-1].strip() == "raw":
            node["colorspace"].setValue(cs)
            return


nuke.root()["format"].setValue("HD_1080")
nuke.addFormat("%d %d 1 GS_test_plate" % (W, H))
plate = nuke.nodes.Constant(format="GS_test_plate")
plate["color"].setValue([0.1, 0.1, 0.1, 1])

nuke.nodePaste(NK)
g = nuke.toNode("GunSmoke")
check("group pasted", g is not None)
g.setInput(0, plate)
nuke.nodePaste(NK)
g2 = nuke.toNode("GunSmoke1")
check("second paste gets its own name", g2 is not None)
g2.setInput(0, plate)
check("no node errors after paste",
      not any(n.hasError() for n in nuke.allNodes(recurseGroups=True)))

STEP = 8


def render(node, frame):
    """Render one frame to EXR and read a grid of (x, y, r, a) back."""
    d = tempfile.mkdtemp(prefix="gun_smoke_").replace("\\", "/")
    w = nuke.nodes.Write(file=d + "/s.####.exr", file_type="exr", channels="rgba",
                         datatype="32 bit float", inputs=[node])
    set_raw(w)
    nuke.execute(w, frame, frame)
    nuke.delete(w)
    r = nuke.nodes.Read(file="%s/s.%04d.exr" % (d, frame))
    set_raw(r)
    fmt = r.format()
    check_fmt = (fmt.width(), fmt.height())
    pts = []
    for y in range(STEP // 2, fmt.height(), STEP):
        for x in range(STEP // 2, fmt.width(), STEP):
            pts.append((x + 0.5, y + 0.5, r.sample("red", x + 0.5, y + 0.5),
                        r.sample("alpha", x + 0.5, y + 0.5)))
    nuke.delete(r)
    shutil.rmtree(d, ignore_errors=True)
    return check_fmt, pts


def total(pts):
    return sum(p[3] for p in pts)


def centroid(pts):
    t = total(pts)
    if t <= 0:
        return None
    return (sum(p[0] * p[3] for p in pts) / t, sum(p[1] * p[3] for p in pts) / t)


# --- placement: still smoke (no speed, no forces) must sit on emitter pos
g["output"].setValue(1)
for k, v in (("burst_density", 0), ("linger_speed", 0), ("linger_spread", 0), ("rise", 0),
             ("turbulence", 0), ("spin", 0), ("soften", 0)):
    g[k].setValue(v)
g["wind"].setValue([0, 0])
g["emit_pos"].setValue([1500, 250])
g["fire_start"].setValue(1)
g["fire_end"].setValue(10)
fmt, pts = render(g, 10)
check("output has the plate's format, not root", fmt == (W, H), str(fmt))
c = centroid(pts)
check("smoke centred on emitter pos (1500, 250)",
      c is not None and abs(c[0] - 1500) < 12 and abs(c[1] - 250) < 12, str(c))
check("smoke only: alpha in [0, 1] and rgb <= alpha (premultiplied)",
      all(0 <= p[3] <= 1.0001 and p[2] <= p[3] + 1e-4 for p in pts))

# second copy is independent: moved emitter, own centroid
g2["output"].setValue(1)
for k, v in (("burst_density", 0), ("linger_speed", 0), ("linger_spread", 0), ("rise", 0),
             ("turbulence", 0), ("spin", 0), ("soften", 0)):
    g2[k].setValue(v)
g2["wind"].setValue([0, 0])
g2["emit_pos"].setValue([400, 600])
g2["fire_end"].setValue(10)
c2 = centroid(render(g2, 10)[1])
c1 = centroid(render(g, 10)[1])
check("copies are independent", c2 is not None and abs(c2[0] - 400) < 12 and abs(c2[1] - 600) < 12
      and abs(c1[0] - 1500) < 12, "%s %s" % (c1, c2))
nuke.delete(g2)

# --- fractional linger rate still emits
g["linger_density"].setValue(0.3)
check("linger density 0.3 / frame still emits", total(render(g, 10)[1]) > 0)
g["linger_density"].setValue(2)

# --- defaults back, burst entirely before the plate starts: smoke still there
for k, v in (("burst_density", 8), ("linger_speed", 2), ("linger_spread", 0.4), ("rise", 0.08),
             ("turbulence", 1.2), ("spin", 3), ("soften", 3)):
    g[k].setValue(v)
g["wind"].setValue([1.5, 0])
g["emit_pos"].setValue([700, 300])
g["fire_start"].setValue(970)
g["fire_end"].setValue(990)
g["linger_time"].setValue(60)
nuke.root()["first_frame"].setValue(1001)
nuke.root()["last_frame"].setValue(1100)
t_first = total(render(g, 1001)[1])
check("burst at 970-990, plate from 1001: smoke at frame 1001", t_first > 1, "%.1f" % t_first)

# --- smooth fade after emission stops: linger ends at 1050, linger life 70 -> gone by ~1122
curve = []
for f in (1060, 1080, 1100, 1110, 1118, 1121, 1124, 1130):
    curve.append(total(render(g, f)[1]))
print("tail alpha totals:", " ".join("%.1f" % x for x in curve))
check("tail fades monotonically", all(b <= a * 1.15 + 0.5 for a, b in zip(curve, curve[1:])))
check("tail is near 0 before the particles die (no pop)", curve[-3] < 0.05 * max(curve[0], 1),
      "%.2f vs %.2f" % (curve[-3], curve[0]))
check("empty after the tail", curve[-1] < 0.01)

# --- motion blur samples
g["mb_samples"].setValue(4)
t_mb = total(render(g, 1001)[1])
check("motion blur samples 4 renders smoke", t_mb > 1, "%.1f" % t_mb)
g["mb_samples"].setValue(1)

# --- comp output and mix
g["output"].setValue(0)
pts = render(g, 1001)[1]
check("comp over img: background is the plate", abs(pts[0][2] - 0.1) < 1e-4, str(pts[0][2]))
g["mix"].setValue(0)
check("mix 0 gives the plate back", all(abs(p[2] - 0.1) < 1e-4 for p in render(g, 1001)[1]))
g["mix"].setValue(1)

# --- follow track: emitter = emit_pos + (track(frame) - track(ref))
src = nuke.nodes.Transform(name="fake_track")
src["translate"].setAnimated()
for f, (x, y) in {1001: (100, 200), 1020: (160, 170)}.items():
    src["translate"].setValueAt(x, f, 0)
    src["translate"].setValueAt(y, f, 1)
g["track_point"].setExpression("fake_track.translate.x", 0)
g["track_point"].setExpression("fake_track.translate.y", 1)
g["track_ref"].setValue(1001)
emit = g.node("emit_linger")
check("follow off: emitter stays on emitter pos",
      emit["translate"].getValueAt(1020, 0) == 700 and emit["translate"].getValueAt(1020, 1) == 300)
g["follow_track"].setValue(True)
pos_ref = (emit["translate"].getValueAt(1001, 0), emit["translate"].getValueAt(1001, 1))
pos_20 = (emit["translate"].getValueAt(1020, 0), emit["translate"].getValueAt(1020, 1))
check("follow on: emitter pos at the reference frame", pos_ref == (700, 300), str(pos_ref))
check("follow on: emitter moved by the track offset (+60, -30)", pos_20 == (760, 270), str(pos_20))
check("burst emitter follows too", g.node("emit_burst")["translate"].getValueAt(1020, 0) == 760)

# link button with a real Tracker4
trk = nuke.nodes.Tracker4(name="GunTrack")
trk["add_track"].execute()
for n in nuke.allNodes():
    n.setSelected(n is trk)
g["follow_track"].setValue(False)
g["track_index"].setValue(1)
nuke.frame(1010)
g["link_tracker"].execute()
check("link button: expression to the selected Tracker",
      g["track_point"].hasExpression(0) and "GunTrack.tracks.1.track_x" in g["track_point"].toScript(),
      g["track_point"].toScript())
check("link button: follow on, reference = current frame",
      g["follow_track"].value() and g["track_ref"].value() == 1010,
      "follow %s ref %s frame %s" % (g["follow_track"].value(), g["track_ref"].value(), nuke.frame()))
check("linked track evaluates without error", not trk.hasError() and not g.hasError())
nuke.delete(trk)
nuke.delete(src)

check("no node errors", not any(n.hasError() for n in nuke.allNodes(recurseGroups=True)))
print("RESULT", "FAIL: " + ", ".join(fails) if fails else "ALL PASS")
sys.exit(1 if fails else 0)
