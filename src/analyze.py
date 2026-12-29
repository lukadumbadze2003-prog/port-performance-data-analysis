"""Validate port-call records, calculate operational KPIs, and export analysis."""
import argparse
from pathlib import Path
import sqlite3
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

ROOT = Path(__file__).resolve().parents[1]
TIMESTAMPS = ["arrival_utc", "planned_berth_utc", "berth_utc", "departure_utc"]
REQUIRED = ["call_id", "port", "vessel_type", *TIMESTAMPS, "cargo_volume", "cargo_unit", "delay_cause"]

def load_calls(path):
    raw = pd.read_csv(path, keep_default_na=False)
    missing = set(REQUIRED) - set(raw.columns)
    if missing:
        raise ValueError(f"Missing columns: {sorted(missing)}")
    d = raw[REQUIRED].copy()
    if d.empty or d.isna().any().any() or d.eq("").any().any() or d.call_id.duplicated().any():
        raise ValueError("Data must be nonempty, complete, and contain unique call IDs")
    for column in TIMESTAMPS:
        d[column] = pd.to_datetime(d[column], utc=True, errors="raise")
    if ((d.berth_utc < d.arrival_utc) | (d.departure_utc <= d.berth_utc)).any():
        raise ValueError("Invalid timestamp sequence")
    d["cargo_volume"] = pd.to_numeric(d["cargo_volume"], errors="raise")
    if (d.cargo_volume <= 0).any() or not d.cargo_unit.isin(["tonnes", "TEU"]).all():
        raise ValueError("Invalid cargo quantity or unit")
    if not ((d.vessel_type == "Container") == (d.cargo_unit == "TEU")).all():
        raise ValueError("Container records must use TEU; other cargo must use tonnes")
    d["year"] = d.arrival_utc.dt.year
    d["month"] = d.arrival_utc.dt.strftime("%Y-%m")
    d["waiting_hours"] = (d.berth_utc - d.arrival_utc).dt.total_seconds() / 3600
    d["service_hours"] = (d.departure_utc - d.berth_utc).dt.total_seconds() / 3600
    d["turnaround_hours"] = d.waiting_hours + d.service_hours
    d["berth_slippage_hours"] = (d.berth_utc - d.planned_berth_utc).dt.total_seconds() / 3600
    d["on_time"] = d.berth_slippage_hours <= 2
    d["long_wait"] = d.waiting_hours > 6
    return d

def summarize(d, by):
    return (d.groupby(by, as_index=False)
            .agg(calls=("call_id", "size"),
                 avg_wait_hours=("waiting_hours", "mean"),
                 median_wait_hours=("waiting_hours", "median"),
                 p90_wait_hours=("waiting_hours", lambda s: s.quantile(.9)),
                 avg_service_hours=("service_hours", "mean"),
                 avg_turnaround_hours=("turnaround_hours", "mean"),
                 on_time_rate=("on_time", "mean"),
                 long_wait_rate=("long_wait", "mean")))

def cargo_summary(d):
    out = d.groupby(["year", "port", "vessel_type", "cargo_unit"], as_index=False).agg(
        calls=("call_id", "size"), cargo_volume=("cargo_volume", "sum"),
        service_hours=("service_hours", "sum"))
    out["cargo_per_berth_hour"] = out.cargo_volume / out.service_hours
    return out

def plots(d, ports, monthly, delays, out):
    plt.rcParams.update({"font.family":"DejaVu Sans", "font.size":10, "axes.spines.top":False,
                         "axes.spines.right":False, "axes.labelcolor":"#34465A",
                         "xtick.color":"#34465A", "ytick.color":"#34465A", "text.color":"#18314A",
                         "figure.facecolor":"white", "axes.titleweight":"bold"})
    navy, teal, gray = "#163B5C", "#08A49C", "#ABBAC9"
    def finish(fig, name):
        fig.text(.01,.012,"Source: simulated records for demonstration • Not real port statistics",fontsize=8,color="#607080")
        fig.tight_layout(rect=(0,.05,1,1))
        fig.savefig(out / name, dpi=160, bbox_inches="tight")
        plt.close(fig)
    years = sorted(d.year.unique())
    pivot = ports.pivot(index="port", columns="year", values="avg_wait_hours")
    fig, ax = plt.subplots(figsize=(9,4.8))
    pivot.plot(kind="barh", ax=ax, color=[gray, teal][:len(years)] if len(years)<=2 else None)
    ax.set_title("Average pre-berth waiting time by port", loc="left")
    ax.set_xlabel("Hours per call"); ax.set_ylabel(""); ax.legend(title="Arrival year")
    ax.grid(axis="x",alpha=.2); ax.set_axisbelow(True)
    finish(fig,"port_wait_comparison.png")
    fig, ax = plt.subplots(figsize=(9,4.4))
    ax.plot(pd.to_datetime(monthly.month),monthly.avg_wait_hours,color=teal,marker="o",label="Average wait")
    ax.plot(pd.to_datetime(monthly.month),monthly.p90_wait_hours,color=navy,linestyle="--",label="90th percentile")
    ax.set_title("Monthly delay trend",loc="left"); ax.set_ylabel("Waiting hours")
    ax.legend(frameon=False); ax.grid(axis="y",alpha=.2); fig.autofmt_xdate()
    finish(fig,"monthly_wait_trend.png")
    fig, ax = plt.subplots(figsize=(8,4.6))
    by_port = d.groupby("port")[["waiting_hours","service_hours"]].mean().sort_values("waiting_hours")
    by_port.plot.barh(stacked=True, ax=ax, color=[teal,navy])
    ax.set_title("Where turnaround time is spent",loc="left"); ax.set_xlabel("Mean hours per call"); ax.set_ylabel("")
    ax.legend(["Pre-berth wait","At berth"],frameon=False); ax.grid(axis="x",alpha=.2); ax.set_axisbelow(True)
    finish(fig,"turnaround_breakdown.png")
    fig, ax = plt.subplots(figsize=(8,4.5))
    delay = delays.sort_values("calls")
    ax.barh(delay.delay_cause,delay.calls,color=teal)
    ax.set_title("Reported causes of waits longer than six hours",loc="left")
    ax.set_xlabel("Calls"); ax.grid(axis="x",alpha=.2); ax.set_axisbelow(True)
    finish(fig,"delay_causes.png")

def run(path, output):
    output.mkdir(parents=True, exist_ok=True)
    d = load_calls(path)
    annual = summarize(d, ["year"])
    ports = summarize(d, ["year","port"])
    monthly = summarize(d, ["month"])
    vessel = summarize(d, ["year","vessel_type"])
    delays = d.loc[d.long_wait].groupby("delay_cause", as_index=False).agg(calls=("call_id","size"),waiting_hours=("waiting_hours","sum"))
    cargo = cargo_summary(d)
    for name, frame in {"annual_kpis":annual,"port_kpis":ports,"monthly_kpis":monthly,
                        "vessel_kpis":vessel,"delay_causes":delays,"cargo_kpis":cargo}.items():
        frame.to_csv(output / f"{name}.csv", index=False, float_format="%.4f")
    with sqlite3.connect(output / "port_calls.sqlite") as con:
        d.to_sql("port_calls", con,index=False,if_exists="replace")
    plots(d,ports,monthly,delays,output)
    print(annual.to_string(index=False,float_format=lambda x:f"{x:.2f}"))

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input", type=Path, default=ROOT/"data/port_calls.csv")
    p.add_argument("--output", type=Path, default=ROOT/"outputs")
    a = p.parse_args()
    run(a.input,a.output)
