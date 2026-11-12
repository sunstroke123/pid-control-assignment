"""Reproducible PID assignment simulations. Run: python pid_project.py"""
from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

OUT = Path(__file__).resolve().parent
FIG = OUT / "figures"
FIG.mkdir(exist_ok=True)
plt.rcParams.update({"figure.dpi": 130, "savefig.dpi": 180, "font.size": 9,
                     "axes.grid": True, "grid.alpha": .25})


@dataclass
class PID:
    """Discrete PID using derivative on measurement and conditional anti-windup."""
    kp: float
    ki: float = 0.0
    kd: float = 0.0
    u_min: float = -np.inf
    u_max: float = np.inf
    integral_limit: float = np.inf
    derivative_tau: float = 0.0
    anti_windup: bool = True
    integral: float = 0.0
    prev_y: float | None = None
    d_filtered: float = 0.0

    def update(self, setpoint: float, measured: float, dt: float) -> float:
        error = setpoint - measured
        raw_d = 0.0 if self.prev_y is None else -(measured - self.prev_y) / dt
        self.prev_y = measured
        if self.derivative_tau > 0:
            a = dt / (self.derivative_tau + dt)
            self.d_filtered += a * (raw_d - self.d_filtered)
        else:
            self.d_filtered = raw_d
        candidate_i = float(np.clip(self.integral + error * dt,
                                    -self.integral_limit, self.integral_limit))
        raw = self.kp * error + self.ki * candidate_i + self.kd * self.d_filtered
        u = float(np.clip(raw, self.u_min, self.u_max))
        # Conditional integration: stop integrating farther into saturation.
        pushes_high = raw > self.u_max and error > 0
        pushes_low = raw < self.u_min and error < 0
        if (not self.anti_windup) or not (pushes_high or pushes_low):
            self.integral = candidate_i
            raw = self.kp * error + self.ki * self.integral + self.kd * self.d_filtered
            u = float(np.clip(raw, self.u_min, self.u_max))
        return u


def simulate_mass(kp: float, ki: float = 0, kd: float = 0, *, dt=.002, duration=5,
                  force_limit=np.inf, noise=0, seed=7, target=1, tau_d=0,
                  sample_every=1, setpoint_kick=False, ki_limit=np.inf, anti_windup=True):
    """Euler simulation: x'=v, v'=(u-10v-20x)/1, with zero-order hold."""
    n = int(round(duration / dt)) + 1
    t = np.arange(n) * dt
    x = np.zeros(n); v = np.zeros(n); u = np.zeros(n); measured = np.zeros(n)
    rng = np.random.default_rng(seed)
    controller = PID(kp, ki, kd, -force_limit, force_limit, ki_limit, tau_d,
                     anti_windup=anti_windup)
    held_u = 0.0
    prev_target = 0.0
    for i in range(n - 1):
        measured[i] = x[i] + (rng.uniform(-noise, noise) if noise else 0)
        sp = target if t[i] >= .05 else 0.0
        if i % sample_every == 0:
            if setpoint_kick:
                # Demonstration variant: derivative of error, rather than measurement.
                e = sp - measured[i]
                d_error = 0 if i == 0 else (e - (prev_target - measured[i-1])) / (dt*sample_every)
                held_u = controller.kp*e + controller.ki*controller.integral + controller.kd*d_error
                held_u = float(np.clip(held_u, -force_limit, force_limit))
            else:
                held_u = controller.update(sp, measured[i], dt*sample_every)
            prev_target = sp
        u[i] = held_u
        a = (held_u - 10*v[i] - 20*x[i])
        x[i+1] = x[i] + dt*v[i]
        v[i+1] = v[i] + dt*a
    measured[-1] = x[-1] + (rng.uniform(-noise, noise) if noise else 0)
    u[-1] = u[-2]
    return {"t":t, "x":x, "v":v, "u":u, "measured":measured}


def metrics(s, target=1.0):
    t, x = s["t"], s["x"]
    step_time = 0.05
    reached = np.flatnonzero(x >= .9*target)
    rise = float(t[reached[0]]-step_time) if len(reached) else float("nan")
    overshoot = max(0.0, (float(np.max(x))-target)/target*100)
    outside = np.flatnonzero(np.abs(x-target) > .02*abs(target))
    settling = float(t[outside[-1]+1]-step_time) if len(outside) and outside[-1]+1 < len(t) else (0.0 if not len(outside) else float("nan"))
    final = float(np.mean(x[-max(1, len(x)//20):]))
    return {"rise_90_s":rise, "overshoot_pct":overshoot, "settling_2pct_s":settling,
            "steady_state_error_m":target-final, "final_position_m":final}


def plot_response(path, series, title, caption, *, annotate=False):
    fig, ax = plt.subplots(figsize=(7.2,3.8))
    ax.axhline(1, color="black", ls="--", lw=1, label="target (1 m)")
    for label, s in series.items(): ax.plot(s["t"], s["x"], lw=1.6, label=label)
    ax.set(title=title, xlabel="Time (s)", ylabel="Position (m)")
    ax.legend(fontsize=8); fig.tight_layout(); fig.savefig(FIG/path); plt.close(fig)


def main():
    # Sequential P strengths, then integral and derivative additions.
    p_gains = [5, 20, 50, 100]
    p = {f"P only Kp={k} N/m": simulate_mass(k, duration=4) for k in p_gains}
    plot_response("01_p_only.png", p, "P-only control: stronger gains reduce the offset",
                  "All stable P-only cases stop short because a nonzero error is needed to make the holding force.")
    stages = {"P: Kp=200":simulate_mass(200,duration=5),
              "PI: Kp=200, Ki=100":simulate_mass(200,100,duration=5),
              "PD: Kp=200, Kd=15":simulate_mass(200,0,15,duration=5),
              "PID: 200, 100, 15":simulate_mass(200,100,15,duration=5)}
    plot_response("02_add_i_d.png", stages, "Adding I removes offset; D damps motion",
                  "Integral action supplies the spring's holding force; derivative action damps the transient.")

    # Calibrated comparison: common proportional gain; simple hand-selected gains.
    controllers = {"P":(200,0,0), "PI":(200,100,0), "PD":(200,0,15), "PID":(200,100,15)}
    results = {name:simulate_mass(*g,duration=12) for name,g in controllers.items()}
    plot_response("03_controller_comparison.png", results,
                  "P, PI, PD and PID on the spring-mass-damper",
                  "PID combines zero steady error from I with transient damping from D.")
    rows=[]
    for name, s in results.items():
        rows.append({"controller":name,"Kp_N_per_m":controllers[name][0],"Ki_N_per_m_s":controllers[name][1],"Kd_N_s_per_m":controllers[name][2],**metrics(s)})
    with (OUT/"metrics.csv").open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)

    # Mark all four metrics on a single response graph.
    s=results["PID"]; m=metrics(s); fig,ax=plt.subplots(figsize=(7.2,3.8))
    ax.plot(s["t"],s["x"],label="PID position",lw=1.7); ax.axhline(1,color="black",ls="--",label="target")
    ax.axhspan(.98,1.02,color="green",alpha=.09,label="±2% settling band")
    ax.axvline(m["rise_90_s"]+.05,color="C2",ls=":",label=f"90% rise = {m['rise_90_s']:.2f} s")
    peak=int(np.argmax(s["x"])); ax.scatter([s["t"][peak]],[s["x"][peak]],color="C3",zorder=5,label=f"overshoot = {m['overshoot_pct']:.1f}%")
    ax.axvline(m["settling_2pct_s"]+.05,color="C4",ls="-.",label=f"settling = {m['settling_2pct_s']:.2f} s")
    ax.annotate(f"final error = {m['steady_state_error_m']:.3f} m",xy=(4.1,s["x"][-1]),xytext=(2.5,.82),arrowprops={"arrowstyle":"->"})
    ax.set(title="How to measure a step response (PID: 200, 100, 15)",xlabel="Time (s)",ylabel="Position (m)"); ax.legend(fontsize=7,ncol=2); fig.tight_layout(); fig.savefig(FIG/"04_metrics.png"); plt.close(fig)

    # Practical problems: (a) actuator saturation and windup, (b) noisy D,
    # (c) setpoint kick, (d) slow sampling. Baseline fixes are shown alongside.
    cases={"windup_no_aw":simulate_mass(60,300,0,duration=6,force_limit=30,anti_windup=False),
           "windup_fixed":simulate_mass(60,300,0,duration=6,force_limit=30),
           "noise_raw":simulate_mass(30,4,5,duration=3,noise=.001,seed=2),
           "noise_filtered":simulate_mass(30,4,5,duration=3,noise=.001,seed=2,tau_d=.03),
           "kick":simulate_mass(25,2,8,duration=3,setpoint_kick=True),
           "no_kick":simulate_mass(25,2,8,duration=3),
           "fast":simulate_mass(50,20,10,duration=3,sample_every=1),
           "slow":simulate_mass(50,20,10,duration=3,sample_every=100)}
    fig,axs=plt.subplots(2,2,figsize=(9,6.2))
    for ax,key_a,key_b,title,signal,ylab in [
        (axs[0,0],"windup_no_aw","windup_fixed","(a) 30 N force limit: anti-windup","x","Position (m)"),
        (axs[0,1],"noise_raw","noise_filtered","(b) ±1 mm sensor noise: filtered D","u","Force (N)"),
        (axs[1,0],"kick","no_kick","(c) Setpoint kick: derivative on error vs measurement","u","Control force (N)"),
        (axs[1,1],"fast","slow","(d) Update interval: 2 ms vs 200 ms","x","Position (m)")]:
        ax.plot(cases[key_a]["t"],cases[key_a][signal],label=key_a.replace('_',' ')); ax.plot(cases[key_b]["t"],cases[key_b][signal],label=key_b.replace('_',' '));
        if signal=="x": ax.axhline(1,color="black",ls="--",lw=.8)
        ax.set(title=title,xlabel="Time (s)",ylabel=ylab); ax.legend(fontsize=7)
        if key_a=="kick": ax.set_xlim(0,.2)
        if key_a=="fast": ax.set_xlim(0,3)
    fig.tight_layout(); fig.savefig(FIG/"05_real_world_problems.png"); plt.close(fig)

    # Ziegler-Nichols ultimate-gain experiment on G(s)=1/(s+1)^3.
    # State-space cascade: x1'= -x1 + u; x2'= -x2+x1; y'= -y+x2.
    ku=8.0; pu=2*np.pi/np.sqrt(3); dt=.0002; t=np.arange(0,18+dt,dt)
    def sim_third(kp,ki=0,kd=0):
        x1=x2=y=integ=prev_y=0.; ys=[]
        for ti in t:
            e=1-y; integ+=e*dt; d=0 if ti==0 else -(y-prev_y)/dt; prev_y=y
            u=kp*e+ki*integ+kd*d
            x1n=x1+dt*(-x1+u); x2n=x2+dt*(-x2+x1); yn=y+dt*(-y+x2)
            x1,x2,y=x1n,x2n,yn; ys.append(y)
        return np.asarray(ys)
    # Classic ZN closed-loop rules.
    zn={"P":(.5*ku,0,0),"PI":(.45*ku,.45*ku/(pu/1.2),0),
        "PID":(.6*ku,.6*ku/(.5*pu),.6*ku*.125*pu)}
    # A deliberately more conservative hand-refinement: trade some rise speed
    # for much less overshoot and a shorter time to remain inside the 2% band.
    refined=(3.0,.5,3.0)
    zn_pid_trace=sim_third(*zn["PID"])
    refined_trace=sim_third(*refined)

    def third_metrics(y):
        rise_idx=np.flatnonzero(y>=.9)
        outside=np.flatnonzero(np.abs(y-1.0)>.02)
        settling=(float(t[outside[-1]+1]) if len(outside) and outside[-1]+1<len(t)
                  else (0.0 if not len(outside) else float("nan")))
        return {"rise_90_s":float(t[rise_idx[0]]) if len(rise_idx) else float("nan"),
                "overshoot_pct":max(0.0,(float(np.max(y))-1.0)*100),
                "settling_2pct_s":settling}

    zn_rows=[{"controller":"ZN PID","Kp":zn["PID"][0],"Ki":zn["PID"][1],"Kd":zn["PID"][2],**third_metrics(zn_pid_trace)},
             {"controller":"Hand-refined PID","Kp":refined[0],"Ki":refined[1],"Kd":refined[2],**third_metrics(refined_trace)}]
    with (OUT/"zn_metrics.csv").open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=zn_rows[0].keys()); w.writeheader(); w.writerows(zn_rows)
    fig,ax=plt.subplots(figsize=(7.2,3.8))
    ax.axhline(1,color="black",ls="--",label="target")
    ax.plot(t,sim_third(ku),color="C3",ls=":",lw=1.4,
            label=f"P at Ku={ku:.1f}: sustained oscillation")
    for name,g in zn.items(): ax.plot(t,sim_third(*g),label=f"ZN {name}: {g[0]:.2f}, {g[1]:.2f}, {g[2]:.2f}")
    ax.plot(t,refined_trace,color="C4",lw=1.7,
            label=f"Hand-refined PID: {refined[0]:.1f}, {refined[1]:.1f}, {refined[2]:.1f}")
    ax.set(title=f"Ziegler–Nichols on 1/(s+1)³ (Ku={ku:.1f}, Pu={pu:.2f} s)",xlabel="Time (s)",ylabel="Output (unit step)"); ax.legend(fontsize=7); fig.tight_layout(); fig.savefig(FIG/"06_ziegler_nichols.png"); plt.close(fig)

    # Plot numeric summary for users who run the script.
    print("Controller metrics (90% rise, 2% settling band):")
    for row in rows: print(row)
    print(f"ZN experiment: Ku={ku:.2f}, Pu={pu:.3f} s; gains={zn}")
    print("ZN PID refinement metrics:")
    for row in zn_rows: print(row)
    print(f"Figures: {FIG}")


if __name__ == "__main__": main()
