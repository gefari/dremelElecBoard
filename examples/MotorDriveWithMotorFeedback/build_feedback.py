"""Build MotorDriveWithMotorFeedback from the last saved U2008B_MotorDrive sheet + block F."""
import os, re, shutil, sys
sys.path.insert(0, r"C:/Projects/Private/DremelElectricControl/kicad_mcp")
from sch_core import Sch, esc, unesc, kids, kid, pkey

SRC = r"C:/Projects/Private/DremelElectricControl/U2008B_MotorDrive"
NAME = "MotorDriveWithMotorFeedback"
DST = r"C:/Projects/Private/DremelElectricControl/examples/" + NAME
P = f"{DST}/{NAME}.kicad_sch"

if os.path.exists(P) and "--force" not in sys.argv:
    sys.exit(f"{P} exists; use --force to rebuild")
os.makedirs(DST, exist_ok=True)
shutil.copy(f"{SRC}/U2008B_MotorDrive.kicad_pro", f"{DST}/{NAME}.kicad_pro")
txt = open(f"{SRC}/U2008B_MotorDrive.kicad_sch", encoding="utf-8", newline="").read()
txt = txt.replace('(project "U2008B_MotorDrive"', f'(project "{NAME}"')
txt = re.sub(r'\(title "[^"]*"\)', '(title "U2008B motor control + armature feedback (230 V)")', txt)
txt = re.sub(r'\(comment 1 "[^"]*"\)', '(comment 1 "Derived from U2008B_MotorDrive: block F closes the speed loop through U1 pin 3")', txt)
open(P, "w", encoding="utf-8", newline="").write(txt)

s = Sch(P)


def sym(ref):
    r = s.find(ref)
    assert len(r) == 1, ref
    return r[0]


def set_value(ref, v):
    for p in kids(sym(ref)["node"], "property"):
        if unesc(p[1]) == "Value":
            p[2] = esc(v)
    s.log.append(f"{ref} value = {v}")


def label_at(pt):
    return [l for l in s.top("label") if pkey(*s.at(l)) == pkey(*pt)]


def rm_wire(a, b):
    for w in s.top("wire"):
        e = s.wire_pts(w)
        if {pkey(*e[0]), pkey(*e[1])} == {pkey(*a), pkey(*b)}:
            s.remove(w, f"wire {a}-{b}")
            return
    raise SystemExit(f"wire {a}-{b} not found")


def stub(ref, pin, net):
    return s.stub_label(s.pin(ref, pin), net)


def W(*pts):
    for a, b in zip(pts, pts[1:]):
        s.add_wire(a, b)


def J(x, y):
    s.add_junction(x, y)


# ---------------- changes to the existing blocks ----------------
# C. supply: design B + backup zener
for r, v in (("R1A1", "9.1 k 2 W"), ("R1B1", "9.1 k 2 W"), ("R3", "150"), ("C3", "4.7n C0G"),
             ("R8", "180 k"), ("RV2", "250k trim"), ("R14", "27 k"), ("R7", "47 k")):
    set_value(r, v)
s.add_part("Device:D_Zener", "DZ1", "18V 1.3W (1N4746A)", 113.03, 101.6, rot=90)
stub("DZ1", "1", "GND")
stub("DZ1", "2", "VS_NEG")

# B. motor connector: 3 wires (field / brush tap / armature)
s.remove_part("J2")
s.add_part("Connector_Generic:Conn_01x03", "J2", "Motor (field, brush tap, armature)", 360.68, 68.58)
stub("J2", "1", "L_F")
stub("J2", "2", "BRUSH")
stub("J2", "3", "MOT_RET")

# D. pin 1: soft start instead of shunt sensing
for l in label_at((201.93, 114.3)):
    assert unesc(l[1]) == "SHUNT"
    l[1] = esc("SS")
s.log.append("U1 pin 1 label SHUNT -> SS")
s.add_part("Device:C", "C5", "4.7u X7R", 198.12, 146.05)
stub("C5", "1", "SS")
stub("C5", "2", "GND")

# E. P1 wiper -> SP_W (to error amp); RV3 replaced by R15 = PI_OUT -> CTRL
rm_wire((165.1, 113.03), (182.88, 113.03))
rm_wire((182.88, 113.03), (182.88, 114.3))
stub("P1", "2", "SP_W")
s.remove(sym("RV3")["node"], "part RV3")
rm_wire((186.69, 118.11), (189.23, 118.11))
rm_wire((189.23, 118.11), (189.23, 123.19))
rm_wire((189.23, 123.19), (182.88, 123.19))
s.add_part("Device:R", "R15", "10 k", 182.88, 118.11)
stub("R15", "1", "PI_OUT")
W((182.88, 123.19), (185.42, 123.19))       # junction at 182.88,123.19 stays
s.add_label("CTRL", 185.42, 123.19, 0)

# ---------------- block F ----------------
for l in s.top("label"):          # leftover CTRL label from the old RV3 wiper
    if unesc(l[1]) == "CTRL" and pkey(*s.at(l)) == pkey(189.23, 118.11):
        s.remove(l, "dangling CTRL label")
s.add_text("F. Speed feedback: armature voltage (BRUSH - MOT_RET) -> rectifier -> PI error amp -> U1 pin 3",
           20.32, 160.02, size=2.0)


def fields(ref, rx, ry, vx, vy, ang=0, just="left", unit=1):
    """place Reference / Value text (absolute sheet position; ang compensates the symbol rotation)"""
    node = [x for x in s.find(ref) if x["unit"] == unit][0]["node"]
    for p in kids(node, "property"):
        name = unesc(p[1])
        if name in ("Reference", "Value"):
            x, y = (rx, ry) if name == "Reference" else (vx, vy)
            at = kid(p, "at"); at[1], at[2] = x, y
            if len(at) > 3: at[3] = ang
            else: at.append(ang)
            eff = kid(p, "effects")
            for j in kids(eff, "justify"): eff.remove(j)
            if just != "center":
                eff.append(["justify", just])


def hres(ref, val, x, y, above=True):
    s.add_part("Device:R", ref, val, x, y, rot=90)
    dy = (-5.08, -2.54) if above else (2.54, 5.08)
    fields(ref, x, y + dy[0], x, y + dy[1], ang=90, just="center")


A = 109.22   # U2A centre x
s.add_part("Amplifier_Operational:TL062", "U2", "TL062", A, 187.96, unit=1)
fields("U2", A + 2.54, 179.07, A + 2.54, 181.61)
hres("R20", "1M 350V", 60.96, 177.8); hres("R21", "1M 350V", 76.2, 177.8)
hres("R22", "1M 350V", 60.96, 198.12, above=False); hres("R23", "1M 350V", 76.2, 198.12, above=False)
s.add_part("Device:R", "R24", "30 k 0.1%", 88.9, 172.72)
s.add_part("Device:R", "R25", "30 k 0.1%", 93.98, 203.2)
fields("R25", 91.44, 202.57, 91.44, 205.11, just="right")
s.add_part("Device:D", "D4", "1N4148", 106.68, 195.58, rot=180)
fields("D4", 106.68, 198.12, 106.68, 200.66, just="center")
s.add_part("Device:D", "D3", "1N4148", 128.27, 187.96, rot=180)
fields("D3", 128.27, 184.15, 128.27, 181.61, just="center")
s.add_part("Device:R", "R26", "47 k", 139.7, 210.82)
hres("R27", "100 k", 148.59, 187.96)
s.add_part("Device:C", "C6", "1u", 157.48, 191.77)
hres("R28", "100 k", 166.37, 187.96)
s.add_part("Device:R", "R29", "470 k", 175.26, 191.77)
B = 195.58   # U2B centre x
s.add_part("Amplifier_Operational:TL062", "U2", "TL062", B, 185.42, unit=2)
fields("U2", B + 2.54, 179.07, B + 2.54, 176.53, unit=2)
s.add_part("Device:R_Potentiometer_Trim", "RV4", "100k trim (Kp)", 187.96, 205.74, rot=90)
fields("RV4", 187.96, 212.09, 187.96, 214.63, ang=90, just="center")
s.add_part("Device:C", "C7", "1u film", 201.93, 205.74, rot=90)
fields("C7", 201.93, 210.82, 201.93, 213.36, ang=90, just="center")
s.add_part("Device:R", "R31", "39 k", 231.14, 182.88)
s.add_part("Device:R", "R32", "62 k", 231.14, 198.12)
s.add_part("Device:C", "C8", "1u", 243.84, 190.5)
s.add_part("Amplifier_Operational:TL062", "U2", "TL062", 259.08, 190.5, unit=3)
fields("U2", 261.62, 189.23, 261.62, 191.77, unit=3)
s.add_part("Device:C", "C9", "100n", 271.78, 190.5)
s.add_part("power:PWR_FLAG", "#FLG01", "PWR_FLAG", 284.48, 184.15)
s.add_part("power:PWR_FLAG", "#FLG02", "PWR_FLAG", 294.64, 196.85, rot=180)

pin = lambda r, n: (s.pin(r, n)["x"], s.pin(r, n)["y"])


def ends(ref):
    """pins 1/2 sorted left->right, or top->bottom"""
    a, b = pin(ref, "1"), pin(ref, "2")
    return tuple(sorted((a, b), key=lambda p: (p[0], p[1])))


def lab(ref, pt, net, ox, oy):
    n = "1" if pkey(*pin(ref, "1")) == pkey(*pt) else "2"
    s.stub_label({**s.pin(ref, n), "ox": ox, "oy": oy}, net)


inp, inn, out = pin("U2", "3"), pin("U2", "2"), pin("U2", "1")
# + input: MOT_RET -> R20 -> R21 -> node(88.9) -> +, R24 up to VREF
l20, r20 = ends("R20"); l21, r21 = ends("R21")
lab("R20", l20, "MOT_RET", -1, 0); W(r20, l21)
W(r21, (93.98, 177.8), (93.98, inp[1]), inp)
t24, b24 = ends("R24"); W(b24, (88.9, 177.8)); J(88.9, 177.8); lab("R24", t24, "VREF", 0, -1)
# - input: BRUSH -> R22 -> R23 -> node(93.98,198.12) -> -, R25 down, D4
l22, r22 = ends("R22"); l23, r23 = ends("R23")
lab("R22", l22, "BRUSH", -1, 0); W(r22, l23)
W(r23, (93.98, 198.12), (93.98, inn[1]), inn)
t25, b25 = ends("R25"); W((93.98, 198.12), t25); J(93.98, 198.12)
d4a, d4k = pin("D4", "2"), pin("D4", "1")
W((93.98, d4a[1]), d4a); J(93.98, d4a[1])
d3a, d3k = pin("D3", "2"), pin("D3", "1")
W(out, d3a)
W(d4k, (121.92, d4k[1]), (121.92, out[1])); J(121.92, out[1])
# RECT node x = 139.7
W(d3k, (139.7, 187.96))
l27, r27 = ends("R27"); W((139.7, 187.96), l27); J(139.7, 187.96)
t26, b26 = ends("R26")
W((139.7, 187.96), t26); W(b25, (139.7, b25[1])); J(139.7, b25[1])
lab("R26", b26, "VREF", 0, 1)
s.add_label("RECT", 139.7, 187.96, 90)
# FB node x = 157.48
t6, b6 = ends("C6"); assert pkey(*t6) == pkey(157.48, 187.96)
l28, r28 = ends("R28"); W(r27, t6, l28); J(*t6)
s.add_label("FB", 157.48, 187.96, 90)
lab("C6", b6, "VREF", 0, 1)
# SUM node -> U2B inverting input
inn2, inp2, out2 = pin("U2", "6"), pin("U2", "5"), pin("U2", "7")
W(r28, inn2)
t29, b29 = ends("R29"); assert pkey(*t29) == pkey(175.26, inn2[1]); J(*t29)
lab("R29", b29, "SP_W", 0, 1)
s.stub_label({**s.pin("U2", "5"), "ox": -1, "oy": 0}, "VREF")
# integrator: SUM -> RV4 (rheostat) -> C7 -> output
rv = sorted((pin("RV4", "1"), pin("RV4", "3"))); rvw = pin("RV4", "2")
W((180.34, inn2[1]), (180.34, rv[0][1]), rv[0]); J(180.34, inn2[1])
l7, r7 = ends("C7")
W(rv[1], l7)
W(rvw, (194.31, rvw[1]), (194.31, rv[1][1])); J(194.31, rv[1][1])
W(r7, (208.28, r7[1]), (208.28, out2[1]))
W(out2, (213.36, out2[1])); J(208.28, out2[1])
s.add_label("PI_OUT", 213.36, out2[1], 0)
# VREF divider, decoupling, op-amp supply, power flags
t31, b31 = ends("R31"); t32, b32 = ends("R32")
lab("R31", t31, "GND", 0, -1); W(b31, t32)
W((231.14, 190.5), (233.68, 190.5)); J(231.14, 190.5)
s.add_label("VREF", 233.68, 190.5, 0)
lab("R32", b32, "VS_NEG", 0, 1)
stub("C8", "1", "GND"); stub("C8", "2", "VREF")
stub("U2", "8", "GND"); stub("U2", "4", "VS_NEG")
stub("C9", "1", "GND"); stub("C9", "2", "VS_NEG")
s.stub_label({**s.pin("#FLG01", "1"), "ox": 0, "oy": 1}, "GND")
s.stub_label({**s.pin("#FLG02", "1"), "ox": 0, "oy": -1}, "VS_NEG")


fields("DZ1", 109.22, 101.6, 106.68, 101.6, ang=0, just="center")
# ---------------- notes ----------------
def retext(match, new):
    t = s.find_text(match)
    t[2][1] = esc(new)
    s.log.append(f"text '{match}' rewritten")


def deltext(match):
    s.remove(s.find_text(match)[2], f"text '{match}'")


retext("Supply: R1 = R1A + R1B", "- Supply (design B): R1 = R1A + R1B = 18.2 k.\n"
       "Load: IC 3 mA max + gate 0.2 mA\n+ TL062 0.4 mA + dividers 0.4 mA = 4 mA.\n"
       "Simulated: about 0.8 mA spare at 207 V, start-up 0.6 s.\n"
       "Dissipation 1.0-1.6 W, split over two 2 W resistors.\n"
       "D1 half-wave charges C1 to -VS\n(internally limited to -14.5..-16.5 V).\n"
       "DZ1 18 V: backup clamp if U1 is missing\nor open (normally off).")
retext("Ramp: C3", "Ramp: C3 = 4.7 nF on pin 2, R8 + RV2 = 180..430 k on pin 6 (Fig. 5-1).\n"
       "Set RV2 so the motor just stops at the slow end of P1.\nGate pulse tp = 9 us/nF x 4.7 nF = 42 us.")
retext("Gate: R3", "Gate: R3 = 150 ohm gives ~50 mA (Fig. 5-2);\nT435-600 needs IGT <= 35 mA in quadrants II/III.")
retext("Set point: R14", "Set point: R14 / P1 / R7 from -VS to GND.\nWiper SP_W: about -5.9 V (R7 end: stop)\n"
       "to -12.1 V (R14 end: full speed).\nIf the knob works backwards, swap P1 pins 1 and 3.")
retext("E. Speed set point", "E. Speed set point")
deltext("Soft start (alternative)")
retext("Load compensation:", "Pin 1: soft start, C5 4.7 uF to GND (Fig. 1-2).\n"
       "Load-current compensation is not used: block F regulates the speed.\n"
       "R6 stays as the TRIAC A1 return (current monitor test point).\n"
       "R15 + C4: 1 ms filter between the PI output and pin 3.")
s.add_text(
    "Block F notes (starting values, verify in simulation / on the bench):\n"
    "- Motor assumed L_F - field - BRUSH (tap) - armature - MOT_RET. Check with an ohmmeter: the armature pair reads a value that flickers as the shaft turns.\n"
    "- IC3A: difference amp, gain 30k/2M = 0.015, reads the armature voltage BRUSH - MOT_RET. Common mode at 253 V: -6 +/- 5.4 V (TL062 needs > -VS + 4 V).\n"
    "  D3/D4 make it a precision half-wave rectifier: RECT = VREF + 0.015 x Varm on one half-cycle. Full speed ~ 90 V average -> ~1.3 V.\n"
    "  R20-R23: 0.25 W through-hole, 350 V rated. R24/R25 and the 1M pairs must match (0.1 %) or mains common mode leaks into the signal.\n"
    "- R27 + C6: 100 ms average -> FB. IC3B: PI error amp, equilibrium FB - VREF = (VREF - SP_W) x R28/R29.\n"
    "  Motor slows -> FB falls -> PI_OUT rises toward -1.5 V -> smaller firing angle -> more power.\n"
    "- RV4 sets the proportional gain (0..1), R28 x C7 = 0.1 s integral time. Too fast: hunting. Too slow: sluggish under load.\n"
    "- Lost BRUSH wire = FB stuck at VREF = full speed (the Dremel symptom). Optional: add a window comparator to stop on loss of feedback.",
    20.32, 251.46)

for match, pos in (("Supply (design B)", (190.5, 63.754)), ("Pin 1: soft start", (248.92, 147.32)),
                   ("Set point: R14", (132.08, 123.698))):
    at = kid(s.find_text(match)[2], "at"); at[1], at[2] = pos
print("\n".join(s.log))
print(s.commit())
