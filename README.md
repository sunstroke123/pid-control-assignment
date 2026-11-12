# PID control intern assignment

This project contains the explanatory report and a small, reproducible Python simulation. It uses NumPy for the simulation and Matplotlib for the plots; the PID update is implemented in `pid_project.py` without a control-system library. The feedback-loop diagram is drawn in Python with ReportLab when the PDF is rebuilt.

## Requirements

- Python 3.10 or newer
- NumPy
- Matplotlib
- ReportLab (only needed to rebuild the PDF)

Install the packages with:

```bash
python -m pip install numpy matplotlib reportlab
```

## Approach

The project models the assigned 1 kg mass–spring–damper plant and implements a discrete PID controller directly in Python. It compares P, PI, PD, and PID responses, measures rise time, overshoot, settling time, and final error, then demonstrates saturation windup, derivative noise, setpoint kick, slower sampling, and Ziegler–Nichols tuning. The report explains the equations and interprets the generated results. A brief reflection on what worked, limitations, and next steps is in [`REFLECTION.md`](REFLECTION.md).

## Setup and run

Install Python 3.10 or newer and the packages above. From the repository root, run `python pid_project.py` to recreate the figures and metric CSV files. Then run `python make_report.py` to rebuild the PDF guide.

## Recreate the graphs and metrics

From this folder, run:

```bash
python pid_project.py
```

The command writes six PNG files to `figures/`, and updates `metrics.csv` and `zn_metrics.csv`. It prints the comparison metrics and the Ziegler–Nichols gains. The report embeds the same figures. To recreate the PDF (including its loop diagram) after changing the simulations or text, run:

```bash
python make_report.py
```

## Model and conventions

The main plant is a 1 kg mass attached to a 20 N/m spring and a 10 N s/m damper. Positive control force is in newtons; position is in metres. The model integrates `x' = v` and `v' = (u - 10 v - 20 x) / 1` using explicit Euler with a 2 ms plant step. Unless a plot says otherwise, the reference steps from 0 m to 1 m at 0.05 s. Rise and settling times are measured from that step; rise means first 90% crossing, settling means last entry into the ±2% band, overshoot is relative to 1 m, and final error is averaged over the last 5% of samples. `—` means the trace did not reach that threshold or settle during its simulated window.

The reusable controller includes derivative on the measured output (to avoid setpoint kick), an optional first-order derivative filter, conditional integration under actuator saturation, and force and integral limits. The noisy sensor uses bounded uniform noise between -1 mm and +1 mm with a fixed seed. The practical-problem graphs intentionally disable anti-windup or filtering only in the case labelled as the uncorrected example.

## Important interpretation

The final example gains are `Kp = 200 N/m`, `Ki = 100 N/(m s)`, and `Kd = 15 N s/m`. They are hand-selected for this idealized plant and sample time, not universal robot settings. Simulation results are not hardware safety guarantees. Read the report and be prepared to explain the model, update equations, and why the measured behavior changes when a parameter changes.

## AI assistance

AI assistance was used to organize the explanation, help draft the simulation/report code, and check calculations and wording. The code uses explicit equations and numerical integration in this project; no ready-made PID/control library is used. Review the code and be ready to explain it before submission.
