"""Build the assignment PDF from the simulation figures and metrics."""
from pathlib import Path
import csv

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Image, Table,
                                TableStyle, PageBreak, KeepTogether)
from reportlab.graphics.shapes import Drawing, Rect, String, Line

ROOT = Path(__file__).resolve().parent
FIG = ROOT / "figures"
OUT = ROOT / "output" / "pdf" / "PID_Control_Guide.pdf"
OUT.parent.mkdir(parents=True, exist_ok=True)

NAVY = colors.HexColor("#13324D")
BLUE = colors.HexColor("#1976A8")
PALE = colors.HexColor("#EAF3F8")
INK = colors.HexColor("#202B35")
MUTED = colors.HexColor("#536574")

styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name="CoverTitle", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=25, leading=30, textColor=NAVY, alignment=TA_LEFT, spaceAfter=8))
styles.add(ParagraphStyle(name="Deck", parent=styles["Normal"], fontSize=12, leading=17, textColor=MUTED, spaceAfter=12))
styles.add(ParagraphStyle(name="Section", parent=styles["Heading1"], fontName="Helvetica-Bold", fontSize=17, leading=21, textColor=NAVY, spaceBefore=0, spaceAfter=9))
styles.add(ParagraphStyle(name="Sub", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=11, leading=14, textColor=BLUE, spaceBefore=7, spaceAfter=4))
styles.add(ParagraphStyle(name="Body2", parent=styles["BodyText"], fontSize=9.2, leading=13, textColor=INK, spaceAfter=6))
styles.add(ParagraphStyle(name="Small", parent=styles["BodyText"], fontSize=7.8, leading=10, textColor=MUTED, spaceAfter=4))
styles.add(ParagraphStyle(name="Caption", parent=styles["BodyText"], fontSize=8, leading=10, textColor=MUTED, alignment=TA_LEFT, spaceBefore=3, spaceAfter=6))
styles.add(ParagraphStyle(name="Callout", parent=styles["BodyText"], fontSize=9, leading=13, textColor=NAVY, backColor=PALE, borderColor=BLUE, borderWidth=.6, borderPadding=7, spaceBefore=5, spaceAfter=8))
styles.add(ParagraphStyle(name="Equation", parent=styles["BodyText"], fontName="Courier", fontSize=10, leading=15, textColor=NAVY, leftIndent=12, spaceBefore=3, spaceAfter=6))

def P(txt, style="Body2"):
    return Paragraph(txt, styles[style])

def figure(filename, width=6.8*inch):
    # Load dimensions before resizing; lazy Image setup otherwise restores the
    # original pixel width during wrap and clips the chart on the PDF page.
    img=Image(str(FIG/filename),lazy=0)
    img.drawWidth=width; img.drawHeight=width*img.imageHeight/img.imageWidth
    return img

def diagram():
    d=Drawing(490,76)
    labels=[("Target",10), ("Controller",125), ("Machine / plant",250), ("Sensor",390)]
    for text,x in labels:
        d.add(Rect(x,28,88,32,rx=5,ry=5,fillColor=PALE,strokeColor=BLUE,strokeWidth=1.1))
        d.add(String(x+44,40,text,fontName="Helvetica-Bold",fontSize=8.5,fillColor=NAVY,textAnchor="middle"))
    for x1,x2 in [(98,125),(213,250),(338,390)]:
        d.add(Line(x1,44,x2,44,strokeColor=BLUE,strokeWidth=1.5))
        d.add(Line(x2-5,47,x2,44,strokeColor=BLUE,strokeWidth=1.5)); d.add(Line(x2-5,41,x2,44,strokeColor=BLUE,strokeWidth=1.5))
    d.add(Line(434,28,434,12,strokeColor=BLUE,strokeWidth=1.2))
    d.add(Line(434,12,54,12,strokeColor=BLUE,strokeWidth=1.2))
    d.add(Line(54,12,54,27,strokeColor=BLUE,strokeWidth=1.2))
    d.add(Line(51,22,54,27,strokeColor=BLUE,strokeWidth=1.2)); d.add(Line(57,22,54,27,strokeColor=BLUE,strokeWidth=1.2))
    d.add(String(55,1,"measured value",fontName="Helvetica",fontSize=7,fillColor=MUTED))
    return d

def page(canvas, doc):
    canvas.saveState()
    w,h=letter
    canvas.setStrokeColor(colors.HexColor("#D8E3EA")); canvas.setLineWidth(.5)
    canvas.line(doc.leftMargin, h-0.48*inch, w-doc.rightMargin, h-0.48*inch)
    canvas.setFont("Helvetica",7.5); canvas.setFillColor(MUTED)
    canvas.drawString(doc.leftMargin,0.36*inch,"PID control | Intern assignment")
    canvas.drawRightString(w-doc.rightMargin,0.36*inch,f"{doc.page}")
    canvas.restoreState()

story=[]

# Page 1: section 1 and the central loop.
story += [Spacer(1,8), P("PID CONTROL", "CoverTitle"),
          P("A beginner-friendly guide to feedback, step responses, tuning, and practical fixes", "Deck"),
          P("Intern assignment • Physical AI • Reproducible Python simulations", "Small"), Spacer(1,10),
          P("1. The basic idea", "Section"),
          P("A controller keeps comparing a <b>target</b> with what a sensor says is actually happening. Their difference is the <b>error</b>. The controller uses that error to choose an input for the machine. The sensor measures the result, and the loop repeats. If the machine is below its target, the controller pushes it upward; as it approaches the target, the push should ease off.","Body2"),
          P("Think about a shower: you want warm water (the target), feel the water temperature (the measurement), and turn the tap (the control input). If it is too cold, you add hot water. If you turn the tap too far, the water overshoots and you correct in the other direction. A robot uses the same idea for speed, position, or angle, with sensors and motors doing the feeling and turning.","Body2"),
          diagram(), P("The measured output feeds back to the controller, closing the loop.","Caption"),
          P("This report first explains the equations, then tests them on a spring-mounted block. All figures are regenerated by the included Python script. The simulation is a teaching model, not a guarantee about real hardware.","Callout"), PageBreak()]

# Page 2: formula and units.
story += [P("2. The PID formula", "Section"),
          P("A PID controller combines three reactions to error. The continuous-time form is:","Body2"),
          P("e(t) = r(t) - y(t)<br/>u(t) = Kp e(t) + Ki integral_0^t e(tau) d(tau) + Kd de(t)/dt", "Equation"),
          P("Here <b>r</b> is the setpoint, <b>y</b> is the measured output, <b>e</b> is error, and <b>u</b> is the actuator command. For the position example, r and y are metres, e is metres, and u is force in newtons. Kp has units N/m; Ki has units N/(m·s); Kd has units N·s/m. With these units, each term in u is a force.","Body2"),
          P("P reacts to the present error: more gap means a stronger push. I adds up error over time, so a small persistent gap eventually asks for extra force. D reacts to the error's trend: if position is moving quickly toward the target, D pushes against that motion and can reduce bouncing. Too much I can cause overshoot; too much D can amplify sensor noise.","Body2"),
          P("A computer updates in small steps of duration Δt. One practical implementation computes the derivative from the measurement, which avoids a derivative spike when the target jumps:","Body2"),
          P("e[k] = r[k] - y[k]<br/>I[k] = I[k-1] + e[k] Δt<br/>D[k] = -(y[k] - y[k-1]) / Δt<br/>u[k] = Kp e[k] + Ki I[k] + Kd D[k]", "Equation"),
          P("The program clips u to the available force range. It also stops integrating when saturation and error would drive the command farther into the limit (conditional anti-windup). Its derivative can be low-pass filtered to reduce noise.","Callout"), PageBreak()]

# Page 3: plant.
story += [P("3. The test system", "Section"),
          P("We simulate a 1 kg block connected to a spring and a damper. A motor applies force u; x is the block's position from its natural resting point. The assignment gives spring stiffness k = 20 N/m and damping c = 10 N·s/m. The target position is 1 m.","Body2"),
          P("m * d^2x/dt^2 + c * dx/dt + k*x = u<br/>v = dx/dt<br/>dv/dt = (u - c*v - k*x) / m", "Equation"),
          P("The spring pulls toward its natural position with force k*x. At x = 1 m, it pulls back with 20 N. So the motor must keep applying a constant 20 N just to hold the block there; if the motor force goes to zero, the spring pulls it back. The damper force is c*(dx/dt) and opposes motion; once the block stops, that force is zero.","Body2"),
          P("The code integrates these equations with explicit Euler at Δt = 0.002 s: first update position using the current velocity, then update velocity using the current acceleration. The PID force is held between controller updates. Initial position and velocity are zero. The setpoint changes from 0 m to 1 m at 0.05 s.","Body2"),
          P("For a P-only controller at equilibrium, velocity is zero and u = Kp(1 - x). Balancing that force with the spring gives Kp(1 - x) = 20x, so x = Kp/(Kp + 20) and the remaining error is 20/(Kp + 20) m. At Kp = 50 N/m, the block stops at 0.714 m with 0.286 m error. P must retain some error to keep producing the needed 20 N.","Callout"), PageBreak()]

# Page 4: performance measures.
story += [P("4. How to judge a result", "Section"),
          P("A step response is the output after a sudden target change. We report four measures so that controller choices can be compared with numbers:","Body2"),
          P("<b>Rise time:</b> time from the step until position first reaches 90% of the 1 m target (0.9 m). <b>Overshoot:</b> the peak above 1 m, as a percentage of the target. <b>Settling time:</b> the last time the response enters and stays within ±2% of the target (0.98–1.02 m). <b>Steady-state error:</b> target minus the average position over the final 5% of the simulation.","Body2"),
          figure("04_metrics.png",6.7*inch),
          P("The markers show the 90% crossing, peak overshoot, last entry into the ±2% band, and final error for the selected PID run.","Caption"),
          P("If a response never reaches 0.9 m or does not settle during the simulated window, its rise or settling time is shown as not reached (—), rather than inventing a value.","Small"), PageBreak()]

# Page 5: P, I, D contributions.
story += [P("5. Each part alone, then in combination", "Section"),
          P("The first graph uses four P gains. Increasing Kp shrinks the final offset, but does not remove it. From the equilibrium formula, Kp = 5, 20, 50, and 100 N/m leave errors of 0.800, 0.500, 0.286, and 0.167 m, respectively. Those values match the plateaus in the simulation.","Body2"),
          figure("01_p_only.png",6.65*inch),
          P("Four P-only traces approach different equilibrium positions; stronger P reduces but cannot eliminate the spring-load error.","Caption"),
          P("Adding I accumulates that persistent offset and supplies the holding force, so PI and PID reach the target. Adding D resists rapid movement. In the next graph, P-only with Kp = 200 overshoots by 21.9%; adding Kd = 15 N·s/m (PD) reduces the overshoot to 0% in this run, while leaving the P-only steady error. The full PID combines D damping with I's zero final error.","Body2"),
          figure("02_add_i_d.png",6.65*inch),
          P("I removes the offset; D reduces the oscillation after a fast P response.","Caption"), PageBreak()]

# Page 6: comparison table.
story += [P("6. Comparing P, PI, PD, and PID", "Section"),
          P("The selected final gains are Kp = 200 N/m, Ki = 100 N/(m·s), and Kd = 15 N·s/m. These are a hand-selected compromise for this particular model and 2 ms update step. They give a quick 90% rise, zero overshoot in this run, and zero final error. PI reaches zero error too, but overshoots more; PD damps motion but retains the spring-load offset.","Body2"),
          figure("03_controller_comparison.png",6.65*inch),
          P("PI and PID remove steady error; derivative action gives a more damped transient for the chosen gains.","Caption"),
          P("Measured values (rounded; a dash means the threshold was not reached within the 12 s run):","Small")]

with (ROOT/"metrics.csv").open(encoding="utf-8",newline="") as f: metric_rows=list(csv.DictReader(f))
table_data=[["Control","Kp","Ki","Kd","Rise to 90%","Overshoot","Settle ±2%","Final error"]]
for row in metric_rows:
    val=lambda k: row[k]
    fmt=lambda s,n: "—" if s=="nan" else f"{float(s):.{n}f}"
    table_data.append([row["controller"],row["Kp_N_per_m"],row["Ki_N_per_m_s"],row["Kd_N_s_per_m"],
                       fmt(val("rise_90_s"),2)+" s",fmt(val("overshoot_pct"),1)+"%",
                       fmt(val("settling_2pct_s"),2)+" s",fmt(val("steady_state_error_m"),3)+" m"])
t=Table(table_data, colWidths=[.64*inch,.48*inch,.48*inch,.48*inch,.83*inch,.67*inch,.82*inch,.78*inch], repeatRows=1)
t.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),NAVY),("TEXTCOLOR",(0,0),(-1,0),colors.white),
                       ("FONTNAME",(0,0),(-1,0),"Helvetica-Bold"),("FONTSIZE",(0,0),(-1,-1),7),
                       ("GRID",(0,0),(-1,-1),.35,colors.HexColor("#BBCBD5")),
                       ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,PALE]),
                       ("ALIGN",(1,1),(-1,-1),"CENTER"),("VALIGN",(0,0),(-1,-1),"MIDDLE"),
                       ("TOPPADDING",(0,0),(-1,-1),5),("BOTTOMPADDING",(0,0),(-1,-1),5)]))
story += [t, Spacer(1,6), P("The graph and table use the same gains and code as the standalone script. Rise and settling are measured mechanically from the simulated position trace, not estimated by eye.","Small"), PageBreak()]

# Page 7: real-world issues.
story += [P("7. Real-world problems and fixes", "Section"),
          P("(a) A force-limited motor cannot exceed 30 N. During saturation, a naive integrator keeps accumulating error (windup); when the output finally has room to respond, stored integral can drive a large overshoot. Conditional integration pauses accumulation when it would push farther into the force limit. The demonstration intentionally uses aggressive Ki = 300 to make the difference visible; it is not the final tuning.","Body2"),
          P("(b) A sensor with ±1 mm noise makes a raw derivative jump because D divides sample-to-sample changes by a short Δt. A first-order low-pass filter on D smooths the control force. (c) Differentiating error makes a sudden target step look like an instantaneous huge slope, called derivative kick. Differentiating measured position instead avoids that target-induced spike. (d) A controller that updates every 0.2 s instead of every 0.002 s holds old commands longer and reacts later; slow updates can add lag, rough motion, or instability, especially for faster plants.","Body2"),
          figure("05_real_world_problems.png",6.85*inch),
          P("The four panels compare an uncorrected case with its fix or faster update: windup, noisy D, setpoint kick, and update interval.","Caption"),
          P("These figures isolate one issue at a time. Real robots may combine sensor filtering, actuator limits, communication delays, changing loads, and safety constraints, so test gains cautiously on hardware.","Small"), PageBreak()]

# Page 8: tuning and ZN.
story += [P("8. Choosing the gains", "Section"),
          P("A practical hand-tuning sequence is: (1) start with Ki = 0 and Kd = 0; use a small Kp and increase it until the response is quick but still controlled. (2) Add a little Ki to remove steady offset; increase slowly and watch for extra overshoot or long settling. (3) Add Kd if the response bounces; increase it gradually and filter it if sensor noise makes the command jump. (4) Repeat after changes to load, sampling rate, or actuator limits, and validate with the real constraints.","Body2"),
          P("For a second system, G(s) = 1/(s + 1)³, the Ziegler–Nichols closed-loop recipe first uses P only. Its closed-loop characteristic equation is (s+1)³ + Kp = 0. At the sustained-oscillation boundary, the Routh condition gives Ku = 8. The imaginary roots are ±j√3, so the ultimate period is Pu = 2π/√3 = 3.628 s; the simulated peak-to-peak period is about 3.63 s. The dotted trace shows the sustained oscillation at Ku.","Body2"),
          P("The classic ultimate-gain recipe is a starting point. Convert the integral and derivative times to parallel gains with Ki = Kp/Ti and Kd = Kp*Td.","Body2")]
tzn=Table([["Mode","Recipe","Result (Kp, Ki, Kd)"],
           ["P","Kp = 0.50 Ku","(4.00, 0, 0)"],
           ["PI","Kp = 0.45 Ku; Ti = Pu/1.2","(3.60, 1.19, 0)"],
           ["PID","Kp = 0.60 Ku; Ti = Pu/2; Td = Pu/8","(4.80, 2.65, 2.18)"]],
          colWidths=[.55*inch,3.75*inch,2.1*inch],repeatRows=1)
tzn.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),NAVY),("TEXTCOLOR",(0,0),(-1,0),colors.white),
                         ("FONTNAME",(0,0),(-1,0),"Helvetica-Bold"),("FONTSIZE",(0,0),(-1,-1),7.2),
                         ("GRID",(0,0),(-1,-1),.35,colors.HexColor("#BBCBD5")),
                         ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,PALE]),
                         ("VALIGN",(0,0),(-1,-1),"MIDDLE"),("TOPPADDING",(0,0),(-1,-1),4),
                         ("BOTTOMPADDING",(0,0),(-1,-1),4)]))
with (ROOT/"zn_metrics.csv").open(encoding="utf-8",newline="") as f: zn_rows=list(csv.DictReader(f))
zn_metric_data=[["Controller / gains", "Rise to 90%", "Overshoot", "Settle ±2%"]]
for row in zn_rows:
    zn_metric_data.append([f"{row['controller']} ({float(row['Kp']):.1f}, {float(row['Ki']):.2f}, {float(row['Kd']):.1f})",
                           f"{float(row['rise_90_s']):.2f} s",f"{float(row['overshoot_pct']):.1f}%",
                           f"{float(row['settling_2pct_s']):.2f} s"])
zt=Table(zn_metric_data,colWidths=[2.65*inch,1.2*inch,1.05*inch,1.25*inch],repeatRows=1)
zt.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),NAVY),("TEXTCOLOR",(0,0),(-1,0),colors.white),
                        ("FONTNAME",(0,0),(-1,0),"Helvetica-Bold"),("FONTSIZE",(0,0),(-1,-1),7.2),
                        ("GRID",(0,0),(-1,-1),.35,colors.HexColor("#BBCBD5")),
                        ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,PALE]),
                        ("ALIGN",(1,1),(-1,-1),"CENTER"),("VALIGN",(0,0),(-1,-1),"MIDDLE"),
                        ("TOPPADDING",(0,0),(-1,-1),4),("BOTTOMPADDING",(0,0),(-1,-1),4)]))
story += [tzn, Spacer(1,5),
          P("As a tuning example, we then reduced the classic ZN PID gains to Kp = 3, Ki = 0.5, Kd = 3. On this model, overshoot drops from 52.5% to 0% and settling improves from 9.91 s to 6.99 s, at the cost of a slower 90% rise (1.52 s to 3.38 s). This is an explicit trade-off, not a universal improvement for every goal.","Body2"),
          zt, Spacer(1,5), figure("06_ziegler_nichols.png",6.35*inch),
          P("The dotted P-only trace shows sustained oscillation at Ku = 8; the other traces compare classic Ziegler–Nichols recipe gains with the measured hand-refinement.","Caption"),
          P("These classic settings can be aggressive, so treat them as starting points and improve against the actual goal and limits.","Small"), PageBreak()]

# Page 9: reusable code.
story += [P("9. The code", "Section"),
          P("The reusable PID class in <b>pid_project.py</b> has explicit Kp, Ki, and Kd gains; bounded output; conditional anti-windup; optional integral bounds; derivative on measurement; and an optional first-order derivative filter. Its update receives the target, measured value, and time step, then returns a force command. The model is integrated in the same file, so no ready-made control library is involved.","Body2"),
          P("To regenerate the graphs and metrics, install NumPy and Matplotlib, then run <b>python pid_project.py</b> from the project folder. The script recreates six figures under <b>figures/</b> and updates <b>metrics.csv</b> and <b>zn_metrics.csv</b>. To rebuild this report after regenerating the figures, install ReportLab and run <b>python make_report.py</b>. The README lists the requirements and commands.","Body2"),
          P("Before changing a gain, predict the effect from the equations. For example, raising Kp should reduce P-only steady error because x∞ = Kp/(Kp+20), but it can also increase overshoot. Raising Ki removes offset more forcefully but can cause windup under a force limit. Raising Kd damps motion, while unfiltered D reacts strongly to measurement noise.","Body2"),
          P("Reproducibility note: the script uses a fixed random seed for the bounded ±1 mm sensor-noise plots. `metrics.csv` reports rise and settling times measured from the 0.05 s target step, peak overshoot, and final error averaged over the last 5% of each simulation. Values depend on the model, step size, and chosen simulation duration.","Callout"), PageBreak()]

# Page 10: examples, myths, and transparent AI note.
story += [P("10. Real robots and common myths", "Section"),
          P("<b>Motor speed:</b> a tachometer measures rotations per minute; PID adjusts voltage or current to maintain the requested speed as load changes. <b>Drone attitude:</b> gyroscopes measure angular rate and orientation; fast inner loops change motor thrust to stabilize roll, pitch, and yaw. <b>Robot arm:</b> encoders measure joint angle; a controller drives each joint toward its commanded angle while compensating for inertia and disturbances. <b>Line follower:</b> optical sensors estimate the line's position relative to the robot; steering correction changes with the lateral error and its trend. Vehicle cruise control is another common speed-control use.","Body2"),
          P("<b>Myth: PID always makes a system stable.</b> Incorrect: poor gains, delays, saturation, or a badly modeled plant can destabilize it. <b>Myth: bigger Kp is always better.</b> It usually reduces error but can increase overshoot and oscillation. <b>Myth: I is always required.</b> It removes constant offset, but can create windup; some systems can tolerate a small offset or use feedforward. <b>Myth: D is always required.</b> It can improve damping, but noise may make it harmful. <b>Myth: one tuning works everywhere.</b> Gains depend on the plant, units, sampling, actuator, and load.","Body2"),
          P("Interview check: be ready to predict and explain what changes when the gain, mass, noise, force limit, or update interval changes. For example, doubling mass reduces acceleration for the same net force, so response generally slows; reducing the force limit clips commands sooner; increasing measurement noise makes raw D noisier.","Callout"),
          P("AI-use note: AI assistance helped organize and draft the explanations and code, and helped check calculations and wording. The equations and PID logic are shown explicitly here; no ready-made control library was used. The author should review and understand the code and results before submission.","Small"),
          P("Submission contents: this PDF, `pid_project.py`, `make_report.py`, `README.md`, `metrics.csv`, `zn_metrics.csv`, and the six generated graphs in `figures/`.","Small")]

doc=SimpleDocTemplate(str(OUT),pagesize=letter,rightMargin=.62*inch,leftMargin=.62*inch,topMargin=.68*inch,bottomMargin=.58*inch,title="PID Control: A Beginner-Friendly Guide",author="PID Intern Assignment")
doc.build(story,onFirstPage=page,onLaterPages=page)
print(OUT)
