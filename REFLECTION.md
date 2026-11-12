# Project reflection

## Approach

The project models the assigned 1 kg spring–damper system and implements the discrete PID update directly in Python. It compares P, PI, PD, and PID control with the same plant, measures four step-response metrics, and includes focused simulations for saturation windup, noisy derivative action, setpoint kick, slower updates, and Ziegler–Nichols tuning. NumPy and Matplotlib produce the simulations, figures, and metric files; the PDF explains the model and results.

## What worked

- The P-only equilibrium calculation matched the simulated final positions and showed why proportional control leaves an offset under the spring load.
- Integral action removed the final offset, while derivative action reduced overshoot for the selected spring–mass–damper gains.
- Conditional integration and derivative filtering made the force-limited and noisy-sensor examples easier to control.
- The code regenerates the figures and measured metrics from a fixed model and random seed.

## What did not work as well

- The classic Ziegler–Nichols PID settings were aggressive on the second example: the simulation showed about 52.5% overshoot. A hand-refined setting removed overshoot and settled sooner, but took longer to reach 90% of the target.
- P-only control could not eliminate the steady-state error caused by the spring's holding force.
- The simulations are idealized; they do not establish safe gains for real hardware and omit effects such as changing loads, communication delay, and unmodeled actuator behavior.

## What I would explore next

With more time, I would compare additional tuning methods against explicit goals such as rise time, overshoot, and actuator effort; test robustness to mass and damping changes; and include sensor and communication delays. I would then validate the model and controller on hardware only with suitable force, speed, and emergency-stop limits.
