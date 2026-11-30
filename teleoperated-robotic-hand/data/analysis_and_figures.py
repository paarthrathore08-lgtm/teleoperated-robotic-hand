import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11})
OUT = "/home/claude/fig_"
EDGE = "#3b4a5a"
ACC = "#1f6fb2"
TINT = "#eef3f8"


def box(ax, x, y, w, h, title, body=None, accent=False, fs=11):
    fc = "#dbe8f5" if accent else "white"
    ec = ACC if accent else EDGE
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h,
                                boxstyle="round,pad=0.02,rounding_size=0.08",
                                fc=fc, ec=ec, lw=2 if accent else 1.3))
    if body:
        ax.text(x, y + 0.12 * h, title, ha="center", va="center", fontsize=fs, fontweight="bold")
        ax.text(x, y - 0.22 * h, body, ha="center", va="center", fontsize=fs - 2, color="#444")
    else:
        ax.text(x, y, title, ha="center", va="center", fontsize=fs, fontweight="bold")


def arrow(ax, x1, y1, x2, y2, dashed=False, color=EDGE, cs="arc3"):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=14,
                                 lw=1.4, color=color, linestyle="--" if dashed else "-",
                                 connectionstyle=cs))


# ---------- Fig 1: System architecture ----------
fig, ax = plt.subplots(figsize=(11, 6.6))
ax.set_xlim(0, 11); ax.set_ylim(0, 6.6); ax.axis("off")
for x0, label in [(0.3, "OPERATOR GLOVE (MASTER)"), (6.7, "ROBOTIC HAND (SLAVE)")]:
    ax.add_patch(FancyBboxPatch((x0, 0.3), 4.0, 5.7, boxstyle="round,pad=0.02,rounding_size=0.15",
                                fc=TINT, ec=EDGE, lw=1))
    ax.text(x0 + 0.2, 5.7, label, fontsize=11, fontweight="bold", color=EDGE)
gx, hx = 2.3, 8.7
box(ax, gx, 4.8, 3.3, 0.8, "5 x 2.2\" flex sensors", "finger bend measurement")
box(ax, gx, 3.3, 3.3, 0.8, "Glove ESP32", "filtering, mapping, ESP-NOW TX")
box(ax, gx, 1.8, 3.3, 0.8, "Haptic & alert outputs", "vibration motor, buzzer, LED")
box(ax, hx, 4.8, 3.3, 0.8, "FSR402 x2 + MQ-135", "grip force and gas sensing")
box(ax, hx, 3.3, 3.3, 0.8, "Hand ESP32", "force limit, slip reflex, fail-safe", accent=True)
box(ax, hx, 1.8, 3.3, 0.8, "PCA9685 + 5 servos", "4 finger servos + thumb swing")
arrow(ax, gx, 4.4, gx, 3.7); arrow(ax, gx, 2.9, gx, 2.2)
arrow(ax, hx, 4.4, hx, 3.7); arrow(ax, hx, 2.9, hx, 2.2)
arrow(ax, gx + 1.65, 3.45, hx - 1.65, 3.45)
arrow(ax, hx - 1.65, 3.12, gx + 1.65, 3.12, dashed=True)
ax.text(5.5, 3.95, "ESP-NOW wireless link (2.4 GHz)", ha="center", fontsize=10, fontweight="bold", color="#555")
ax.text(5.5, 3.6, "finger angle commands", ha="center", fontsize=9.5, color="#555")
ax.text(5.5, 2.8, "contact / slip / gas status", ha="center", fontsize=9.5, color="#555")
ax.text(hx, 0.75, "Power: 2S Li-ion + BMS -> 5 A buck (5 V)", ha="center", fontsize=9, color="#555")
ax.text(gx, 0.75, "Power: USB power bank (5 V)", ha="center", fontsize=9, color="#555")
plt.tight_layout(); plt.savefig(OUT + "architecture.png", dpi=200); plt.close()

# ---------- Fig 2: Methodology workflow ----------
steps = ["Problem\ndefinition", "Literature\nreview", "Concept &\nspecification", "CAD modelling\n(SolidWorks)",
         "Kinematic &\ndynamic analysis", "Motion study\n& FEA", "Fabrication &\nintegration", "Calibration\n& testing"]
fig, ax = plt.subplots(figsize=(11, 3.2))
ax.set_xlim(0, 11); ax.set_ylim(0, 3.2); ax.axis("off")
xs = [0.8 + i * 1.34 for i in range(8)]
for i, (x, s) in enumerate(zip(xs, steps)):
    box(ax, x, 1.6, 1.18, 1.1, s, accent=(i in (3, 5)), fs=9)
    if i < 7:
        arrow(ax, x + 0.6, 1.6, xs[i + 1] - 0.6, 1.6)
arrow(ax, xs[7], 1.03, xs[3], 1.03, dashed=True, cs="arc3,rad=0.25")
ax.text((xs[3] + xs[7]) / 2, 0.25, "design iteration if tests fail", ha="center", fontsize=9, color="#555")
plt.tight_layout(); plt.savefig(OUT + "workflow.png", dpi=200); plt.close()

# ---------- Fig 3: Finger kinematics ----------
L1, L2, L3 = 30.0, 26.0, 23.5           # index finger segment lengths measured from STL (mm)
qmax = np.radians([90, 100, 80])        # MCP, PIP, DIP limits
s = np.linspace(0, 1, 60)               # tendon closure fraction (coupled joints)
q1, q2, q3 = (s * qmax[0]), (s * qmax[1]), (s * qmax[2])
x = L1 * np.cos(-q1) + L2 * np.cos(-(q1 + q2)) + L3 * np.cos(-(q1 + q2 + q3))
y = L1 * np.sin(-q1) + L2 * np.sin(-(q1 + q2)) + L3 * np.sin(-(q1 + q2 + q3))
fig, axs = plt.subplots(1, 2, figsize=(11, 4.6))
ax = axs[0]
for frac, alpha in [(0, 1.0), (0.35, 0.6), (0.7, 0.4), (1.0, 0.25)]:
    a1, a2, a3 = frac * qmax
    px = [0, L1 * np.cos(-a1)]; py = [0, L1 * np.sin(-a1)]
    px.append(px[-1] + L2 * np.cos(-(a1 + a2))); py.append(py[-1] + L2 * np.sin(-(a1 + a2)))
    px.append(px[-1] + L3 * np.cos(-(a1 + a2 + a3))); py.append(py[-1] + L3 * np.sin(-(a1 + a2 + a3)))
    ax.plot(px, py, "-o", color=ACC, alpha=alpha, lw=3, ms=6)
ax.plot(x, y, "--", color="#c0392b", lw=1.5, label="fingertip path")
ax.text(-4, 4, "MCP", fontsize=9); ax.text(L1 - 4, 4, "PIP", fontsize=9); ax.text(L1 + L2 - 4, 4, "DIP", fontsize=9); ax.set_ylim(-62, 12)
ax.set_aspect("equal"); ax.set_xlabel("x (mm)"); ax.set_ylabel("y (mm)")
ax.set_title("(a) Planar 3-link finger model, closing sequence", fontsize=11)
ax.grid(alpha=0.3); ax.legend(loc="lower left", fontsize=9)
ax = axs[1]
ax.plot(s * 100, np.degrees(q1), label="MCP (θ1)")
ax.plot(s * 100, np.degrees(q2), label="PIP (θ2)")
ax.plot(s * 100, np.degrees(q3), label="DIP (θ3)")
ax.set_xlabel("Tendon closure (%)"); ax.set_ylabel("Joint angle (deg)")
ax.set_title("(b) Coupled joint angles vs tendon closure", fontsize=11)
ax.grid(alpha=0.3); ax.legend(fontsize=9)
plt.tight_layout(); plt.savefig(OUT + "kinematics.png", dpi=200); plt.close()


# ---------- Circuit block diagrams ----------
def pin_diagram(fname, title, left_items, mcu_label, right_items, note):
    fig, ax = plt.subplots(figsize=(11, 5.6))
    ax.set_xlim(0, 11); ax.set_ylim(0, 5.6); ax.axis("off")
    ax.text(0.2, 5.3, title, fontsize=12, fontweight="bold")
    ax.add_patch(FancyBboxPatch((4.3, 0.7), 2.4, 4.1, boxstyle="round,pad=0.02,rounding_size=0.1",
                                fc="#dbe8f5", ec=ACC, lw=2))
    ax.text(5.5, 4.45, mcu_label, ha="center", fontsize=11, fontweight="bold")
    n = len(left_items)
    for i, (dev, pin) in enumerate(left_items):
        yy = 4.0 - i * (3.1 / max(n - 1, 1))
        box(ax, 1.9, yy, 3.0, 0.48, dev, fs=9)
        ax.plot([3.4, 4.3], [yy, yy], color=EDGE, lw=1.2)
        ax.text(4.4, yy, pin, va="center", fontsize=8.5)
    n = len(right_items)
    for i, (dev, pin) in enumerate(right_items):
        yy = 4.0 - i * (3.1 / max(n - 1, 1))
        box(ax, 9.1, yy, 3.0, 0.48, dev, fs=9)
        ax.plot([6.7, 7.6], [yy, yy], color=EDGE, lw=1.2)
        ax.text(6.6, yy, pin, va="center", ha="right", fontsize=8.5)
    ax.text(5.5, 0.25, note, ha="center", fontsize=9, color="#555")
    plt.tight_layout(); plt.savefig(OUT + fname, dpi=200); plt.close()


pin_diagram("glove_circuit.png", "Glove circuit (ESP32 #1)",
            [("Flex 1 (thumb) + 47k divider", "GPIO32"), ("Flex 2 (index) + 47k divider", "GPIO33"),
             ("Flex 3 (middle) + 47k divider", "GPIO34"), ("Flex 4 (ring) + 47k divider", "GPIO35"),
             ("Flex 5 (little) + 47k divider", "GPIO36")],
            "ESP32 DevKit V1\n(glove)",
            [("Vibration motor via BC547", "GPIO25"), ("Active buzzer via BC547", "GPIO27"),
             ("Red LED + 220 Ω", "GPIO14"), ("USB power bank", "5V / GND")],
            "Each flex sensor: 3.3 V -> sensor -> GPIO -> 47 kΩ -> GND.  1N4007 flyback diode across the motor.")

pin_diagram("hand_circuit.png", "Hand circuit (ESP32 #2)",
            [("FSR402 thumb + 47k divider", "GPIO34"), ("FSR402 index + 47k divider", "GPIO35"),
             ("MQ-135 AO via 10k/20k divider", "GPIO32"), ("5 V rail from buck converter", "VIN / GND")],
            "ESP32 DevKit V1\n(hand)",
            [("PCA9685 SDA", "GPIO21"), ("PCA9685 SCL", "GPIO22"), ("Thumb, index, middle servos", "PCA ch 0-2"),
             ("Ring+little servo", "PCA ch 3"), ("Thumb swing servo", "PCA ch 5")],
            "2S Li-ion -> 2S BMS -> switch -> 5 A buck (5.1 V) -> PCA9685 V+, ESP32 VIN, MQ-135.  1000 µF across V+.  Common ground.")

# ---------- Fig: Control flowchart (hand) ----------
fig, ax = plt.subplots(figsize=(8.7, 9))
ax.set_xlim(0, 8.7); ax.set_ylim(1.1, 9.8); ax.axis("off")
cx = 3.4
nodes = [(9.3, "Start: init PCA9685, ESP-NOW, sensors"), (8.3, "Receive target finger angles from glove"),
         (7.3, "Read FSRs (filtered) and MQ-135")]
for yv, t in nodes:
    box(ax, cx, yv, 5.0, 0.6, t, fs=10)
arrow(ax, cx, 9.0, cx, 8.6); arrow(ax, cx, 8.0, cx, 7.6)


def diamond(ax, x, y, w, h, t):
    ax.add_patch(plt.Polygon([[x - w / 2, y], [x, y + h / 2], [x + w / 2, y], [x, y - h / 2]],
                             fc="white", ec=EDGE, lw=1.3))
    ax.text(x, y, t, ha="center", va="center", fontsize=9.5, fontweight="bold")


diamond(ax, cx, 6.2, 3.6, 0.9, "Link lost > 0.5 s?")
arrow(ax, cx, 7.0, cx, 6.65)
box(ax, 7.1, 6.2, 2.4, 0.6, "Open hand slowly\n(fail-safe)", fs=9)
arrow(ax, cx + 1.8, 6.2, 5.9, 6.2); ax.text(5.35, 6.3, "yes", fontsize=9)
diamond(ax, cx, 5.0, 3.6, 0.9, "Force > F_max?")
arrow(ax, cx, 5.75, cx, 5.45); ax.text(cx + 0.1, 5.55, "no", fontsize=9)
box(ax, 7.1, 5.0, 2.4, 0.6, "Block further\nclosing", fs=9)
arrow(ax, cx + 1.8, 5.0, 5.9, 5.0); ax.text(5.35, 5.1, "yes", fontsize=9)
diamond(ax, cx, 3.8, 3.6, 0.9, "dF/dt < -k (slip)?")
arrow(ax, cx, 4.55, cx, 4.25); ax.text(cx + 0.1, 4.35, "no", fontsize=9)
box(ax, 7.1, 3.8, 2.4, 0.6, "Reflex: tighten\nby Δθ", accent=True, fs=9)
arrow(ax, cx + 1.8, 3.8, 5.9, 3.8); ax.text(5.35, 3.9, "yes", fontsize=9)
box(ax, cx, 2.6, 5.0, 0.6, "Step servos toward targets (smoothed)", fs=10)
arrow(ax, cx, 3.35, cx, 2.9); ax.text(cx + 0.1, 3.1, "no", fontsize=9)
box(ax, cx, 1.6, 5.0, 0.6, "Send contact / slip / gas status to glove", fs=10)
arrow(ax, cx, 2.3, cx, 1.9)
for yy in (6.2, 5.0, 3.8):
    ax.plot([8.3, 8.5], [yy, yy], color=EDGE, lw=1.2)
ax.plot([8.5, 8.5], [6.2, 2.6], color=EDGE, lw=1.2)
arrow(ax, 8.5, 2.6, cx + 2.5, 2.6)
ax.plot([cx - 2.5, 0.3, 0.3], [1.6, 1.6, 8.3], color=EDGE, lw=1.2)
arrow(ax, 0.3, 8.3, cx - 2.5, 8.3)
ax.text(0.4, 5.0, "loop ~50 Hz", rotation=90, fontsize=9, color="#555", va="center")
plt.tight_layout(); plt.savefig(OUT + "flowchart.png", dpi=200); plt.close()

# ---------- Fig: Servo torque requirement ----------
g, mu, n_contacts = 9.81, 0.5, 2
L_tip, r_mcp, r_p = 0.0795, 0.008, 0.0115      # m (L_tip, r_p measured from STL; r_mcp estimated)
masses = np.linspace(0.02, 0.40, 50)          # kg
F = masses * g / (mu * n_contacts)            # required normal force per contact (N)
T = F * L_tip / r_mcp                         # tendon tension (N)
tau = T * r_p / 9.81 * 100                    # servo torque (kg·cm)
fig, ax = plt.subplots(figsize=(9, 4.6))
ax.plot(masses * 1000, tau, color=ACC, lw=2.2, label="Required servo torque (static model)")
ax.axhline(1.8, color="#c0392b", ls="--", lw=1.5, label="MG90S stall torque ≈ 1.8 kg·cm (4.8 V)")
ax.axhline(9.4, color="#27ae60", ls="--", lw=1.5, label="MG996R stall torque ≈ 9.4 kg·cm (4.8 V)")
ax.axhline(1.8 / 1.5, color="#c0392b", ls=":", lw=1.2, label="MG90S with safety factor 1.5")
ax.set_xlabel("Object mass held in pinch grip (g)"); ax.set_ylabel("Torque (kg·cm)")
ax.set_ylim(0, 10.5); ax.grid(alpha=0.3); ax.legend(fontsize=9, loc="upper left")
plt.tight_layout(); plt.savefig(OUT + "torque.png", dpi=200); plt.close()

# ---------- Fig: Flex sensor divider response (47k, measured points) ----------
R = np.logspace(np.log10(20e3), np.log10(2e6), 200)
V = 3.3 * 47e3 / (47e3 + R)
fig, ax1 = plt.subplots(figsize=(9, 4.2))
ax1.semilogx(R / 1e3, V / 3.3 * 4095, color=ACC, lw=2.2, label="47 kΩ divider (theory)")
meas = {"Thumb": (1744, 160), "Index": (1588, 44), "Middle": (1995, 473), "Ring": (2199, 491), "Little": (2378, 2)}
for k, (o, c) in meas.items():
    for adc, mk in ((o, "o"), (c, "s")):
        r = 47 * (4095 / max(adc, 1) - 1)
        ax1.plot(r, adc, mk, color="#c0392b" if mk == "o" else "#27ae60", ms=6)
ax1.plot([], [], "o", color="#c0392b", label="measured: hand open")
ax1.plot([], [], "s", color="#27ae60", label="measured: fist")
ax1.set_xlabel("Flex sensor resistance (kΩ, log scale)"); ax1.set_ylabel("ESP32 ADC count (12-bit)")
ax1.grid(alpha=0.3, which="both"); ax1.legend(fontsize=9)
plt.tight_layout(); plt.savefig(OUT + "flex_response.png", dpi=200); plt.close()

# ---------- Fig: measured glove output (calibrated closure) ----------
rows = []
t = 13093
for _ in range(33): rows.append([0, 0, 0, 0, 0])
for _ in range(7): rows.append([0, 0, 0, 0, 1])
rows += [[2,0,0,0,0],[41,0,0,0,0],[83,70,47,65,64],[100,97,97,100,94],[100,100,100,100,99],[100,100,100,100,99],
 [100,100,100,100,99],[99,100,100,100,99],[98,100,100,100,99],[98,100,100,100,99],[97,100,100,100,90],[97,100,100,100,85],
 [96,100,100,100,84],[95,100,100,100,83],[95,100,100,100,87],[95,100,100,100,83],[95,100,100,100,82],[94,100,100,100,81],
 [94,100,100,100,81],[94,100,100,100,81],[94,100,100,100,81],[94,100,99,100,80],[93,99,99,100,80],[93,100,99,100,80],
 [93,100,99,99,80],[93,100,99,99,80],[93,99,99,99,80],[93,99,99,99,79],[93,99,98,99,79],[93,99,99,99,79],[92,99,98,99,79],
 [94,99,98,98,79],[96,98,98,97,96],[98,96,94,93,99],[64,70,49,56,81],[0,0,0,10,18],[0,0,0,0,2]]
for _ in range(4): rows.append([0, 0, 0, 0, 0])
for m in [3,5,7,8,9,10,11,11,12,12,13,13,12,11,9,8,9,9,10,10,9,10,9,7,6]: rows.append([0, 0, m, 0, 0])
rows += [[0,0,0,0,0],[3,0,0,0,0],[45,54,6,30,49],[92,94,85,91,86],[99,100,100,100,97],[99,100,100,100,99],[98,100,100,100,99],
 [97,100,100,100,99],[96,100,100,100,99],[95,100,100,100,99],[94,100,100,100,99],[94,100,100,99,99],[94,100,100,98,100],
 [94,100,100,97,100],[93,100,100,97,100],[93,100,100,96,100],[93,100,100,96,100],[92,100,100,95,100],[92,100,100,95,100],
 [92,100,100,95,100],[92,100,100,95,100],[92,100,100,94,100],[92,100,99,94,100],[92,100,99,94,100],[93,100,99,94,100],
 [65,91,75,69,78],[0,0,2,10,16],[0,0,0,0,2],[0,0,0,0,0]]
G = np.array(rows); tt = (13093 + 100 * np.arange(len(G))) / 1000
fig, ax = plt.subplots(figsize=(9.5, 4.2))
for k, nm in enumerate(["Thumb", "Index", "Middle", "Ring", "Little"]):
    ax.plot(tt, G[:, k], lw=1.8, label=nm)
ax.axhline(70, color="#555", ls="--", lw=1); ax.axhline(30, color="#555", ls=":", lw=1)
ax.text(tt[0] + 0.1, 72, "close threshold (70 %)", fontsize=8.5, color="#555")
ax.text(tt[0] + 0.1, 32, "open threshold (30 %)", fontsize=8.5, color="#555")
ax.set_xlabel("Time (s)"); ax.set_ylabel("Calibrated finger closure (%)"); ax.set_ylim(-5, 108)
ax.grid(alpha=0.3); ax.legend(fontsize=9, ncol=5, loc="upper center", bbox_to_anchor=(0.5, -0.18))
plt.tight_layout(); plt.savefig(OUT + "glove_log.png", dpi=200); plt.close()

# ---------- Fig: measured FSR and gas readings ----------
gas = [633,635,619,609,605,594,593,591,579,567,555,544,535,528,525,510,507,500,495,490,485,476,474,469,457,462,453,450,443,444,435,435,432,431,426,417,417,415,408,403,403,399,401,398,389,389,387,383,383,378,375,372,371,368,364,368,362,358,357,353,347,349,347,351,349,352,368,369,368,368,361,367,368,375,382,385,391,395,379,366,355,348,339,333,331,326,328,
 320,320,320,317,314,311,314,304,307,304,304,304,304,304,304,303,299,301,
 301,299,298,298,300,
 293,291,297,289,290,293,289,289,285,288,287,289,288,
 285,282,286,284,280,286,281,281,
 275,280,277,281,278,273,272,279,276,
 273,274,274,272,267,269,272,272,272,272,272,265,269,265,
 271,266,
 263,267,266,265,261,
 263,259,263,266,262,261,258,259,260,257,265,258,259,
 257,250,253,257,256,256,255,250,254,251,250,264,249,242,243,247]
th = [0]*87 + [94,133,178,171,197,152,137,160,165,129,151,174,141,164,194,135,162,210] + [0]*5 + [0]*13 + [0]*8 + \
     [53,113,101,176,151,159,183,128,143] + [0]*14 + [78,87] + [0]*5 + [0]*13 + [0]*16
ix = [0]*87 + [0]*18 + [0]*5 + [311,543,688,677,685,734,669,719,687,716,701,711,503] + [0]*8 + [0]*9 + [0]*14 + [0]*2 + [0]*5 + \
     [320,432,479,497,560,556,477,528,503,532,507,371,329] + [0]*16
n = min(len(gas), len(th), len(ix)); ts = np.arange(n) * 0.2
fig, axs = plt.subplots(1, 2, figsize=(11, 4.0))
axs[0].plot(ts, th[:n], label="Thumb FSR", color=ACC); axs[0].plot(ts, ix[:n], label="Index FSR", color="#c0392b")
axs[0].axhline(50, color=ACC, ls=":", lw=1); axs[0].axhline(150, color="#c0392b", ls=":", lw=1)
axs[0].set_xlabel("Time (s)"); axs[0].set_ylabel("ADC count"); axs[0].set_title("(a) Fingertip FSR presses (47 kΩ divider)", fontsize=10)
axs[0].grid(alpha=0.3); axs[0].legend(fontsize=9)
axs[1].plot(ts, gas[:n], color="#7d3c98"); axs[1].axhline(500, color="#c0392b", ls="--", lw=1.2)
axs[1].text(0.5, 515, "alarm level 500", fontsize=8.5, color="#c0392b")
axs[1].set_xlabel("Time after power-on in clean air (s)"); axs[1].set_ylabel("ADC count")
axs[1].set_title("(b) MQ-135 warm-up in clean air (perfume: >1500)", fontsize=10); axs[1].grid(alpha=0.3)
plt.tight_layout(); plt.savefig(OUT + "sensor_log.png", dpi=200); plt.close()
print("n sensor rows", n, len(gas), len(th), len(ix))

print("figures done")
print("tau at 100 g:", np.interp(0.1, masses, tau), " at 200 g:", np.interp(0.2, masses, tau))

print("tip x range", x.min().round(1), x.max().round(1), "y min", y.min().round(1))
for mm in (50,100,150,200,300):
    F=mm/1000*9.81/1.0; T=F*79.5/8; tau=T*0.0115/9.81*100
    print(mm, round(F,2), round(T,1), round(tau,2))
