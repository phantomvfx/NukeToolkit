"""Smoke test for gizmos/AOV_Split.nk.   Run: Nuke16.1.exe -t python/smoke_aov_split.py"""
import os
import nuke

NK = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                  "gizmos", "AOV_Split.nk")
DD, DI, SD, SI, REST = 0.20, 0.10, 0.05, 0.01, 0.07
BEAUTY = DD + DI + SD + SI + REST

node = nuke.nodes.Constant(channels="rgba", format="8 8 1.0")
node["color"].setValue([BEAUTY, BEAUTY, BEAUTY, 0.7])
for layer, v in (("diffuse_direct", DD), ("diffuse_indirect", DI),
                 ("specular_direct", SD), ("specular_indirect", SI), ("other", 0.5)):
    nuke.Layer(layer, [layer + "." + c for c in ("red", "green", "blue")])
    e = nuke.nodes.Expression(inputs=[node])
    for i, c in enumerate(("red", "green", "blue")):
        e["channel%d" % i].setValue("%s.%s" % (layer, c))
        e["expr%d" % i].setValue(str(v))
    e["channel3"].setValue("none")
    node = e

nuke.nodePaste(NK)
g = nuke.toNode("AOV_Split")
g.setInput(0, node)
fails = []


def check(label, got, want, tol=1e-4):
    ok = abs(got - want) <= tol
    print("%-36s got %-9.5f want %-9.5f %s" % (label, got, want, "ok" if ok else "FAIL"))
    if not ok:
        fails.append(label)


def val(ch="rgba.red"):
    return g.sample(ch, 4.5, 4.5)


check("default = beauty", val(), BEAUTY)
check("alpha kept", val("rgba.alpha"), 0.7)
check("other layer passes through", val("other.red"), 0.5)
g["diffuse_gain"].setValue(2.0)
check("diffuse gain x2", val(), BEAUTY + DD + DI)
g["diffuse_gain"].setValue(1.0)
g["spec_gain"].setValue(0.0)
check("spec gain 0 (spec removed)", val(), BEAUTY - SD - SI)
g["spec_gain"].setValue(1.0)
g["spec_clamp"].setValue(0.03)
check("spec clamp 0.03 (sum 0.06 -> 0.03)", val(), BEAUTY - 0.03)
g["spec_clamp"].setValue(0.0)
g["spec_blur"].setValue(5)
check("blur on flat spec", val(), BEAUTY, 1e-3)
g["spec_blur"].setValue(0)
g["diffuse_sat"].setValue(0.0)
check("diffuse sat 0 (grey stays)", val(), BEAUTY)
g["diffuse_sat"].setValue(1.0)
g["view"].setValue("diffuse only")
check("view diffuse only", val(), DD + DI)
g["view"].setValue("spec only")
check("view spec only", val(), SD + SI)
g["view"].setValue("original")
check("view original", val(), BEAUTY)
print("RESULT:", "FAIL " + ", ".join(fails) if fails else "ALL OK")
