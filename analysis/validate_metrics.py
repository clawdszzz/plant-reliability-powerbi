"""Independent check of the headline Power BI numbers with pandas.

Run from the project folder:  python analysis/validate_metrics.py
"""
from pathlib import Path
import pandas as pd

DATA = Path(__file__).resolve().parent.parent / "data"
Y0, Y1 = pd.Timestamp("2015-01-01"), pd.Timestamp("2016-01-01")

def in_2015(df):
    return df[(df.datetime >= Y0) & (df.datetime < Y1)]

tele = pd.concat(pd.read_csv(f, parse_dates=["datetime"]) for f in sorted((DATA / "telemetry").glob("*.csv")))
tele = in_2015(tele)
fail = in_2015(pd.read_csv(DATA / "PdM_failures.csv", parse_dates=["datetime"]))
maint_all = pd.read_csv(DATA / "PdM_maint.csv", parse_dates=["datetime"])
errors = in_2015(pd.read_csv(DATA / "PdM_errors.csv", parse_dates=["datetime"]))
machines = pd.read_csv(DATA / "PdM_machines.csv")

hours = len(tele)
events = fail[["machineID", "datetime"]].drop_duplicates()
print(f"Operating hours        {hours:,}")
print(f"Component failures     {len(fail):,}")
print(f"Failure events         {len(events):,}")
print(f"MTBF (hours)           {hours / len(events):,.0f}")

ev = events.merge(machines, on="machineID")
per_model = (machines.groupby("model").size() * 8760) / ev.groupby("model").size()
print("\nMTBF by model (hours)\n" + per_model.round(0).to_string())

older = machines.age > 10
mtbf_young = older.eq(False).sum() * 8760 / ev[ev.age <= 10].shape[0]
mtbf_old = older.sum() * 8760 / ev[ev.age > 10].shape[0]
print(f"\nMTBF age <=10: {mtbf_young:,.0f} h   age >10: {mtbf_old:,.0f} h   ({mtbf_old / mtbf_young - 1:+.0%})")

share = fail.failure.value_counts(normalize=True)
print("\nFailure share by component\n" + share.round(3).to_string())

# Preventive vs corrective and replacement intervals (history from 2014 is used for the interval)
m = maint_all.sort_values(["machineID", "comp", "datetime"]).copy()
m["days"] = m.groupby(["machineID", "comp"]).datetime.diff().dt.total_seconds() / 86400
m = m.merge(fail.rename(columns={"failure": "comp"}).assign(corrective=True), on=["machineID", "datetime", "comp"], how="left")
m["type"] = m.corrective.fillna(False).map({True: "Corrective", False: "Preventive"})
m = in_2015(m)
print(f"\nReplacements 2015      {len(m):,}")
print(m.type.value_counts().to_string())
print(f"Preventive share       {(m.type == 'Preventive').mean():.1%}")
print("Avg days since previous replacement\n" + m.groupby("type").days.mean().round(1).to_string())
print(f"\nErrors                 {len(errors):,}")

# Sensor signature in the 48 h before each failure vs. yearly average
base = tele[["volt", "rotate", "pressure", "vibration"]].mean()
window = pd.DataFrame([(r.machineID, r.datetime - pd.Timedelta(hours=h), r.failure)
                       for r in fail.itertuples() for h in range(1, 49)], columns=["machineID", "datetime", "comp"])
pre = window.merge(tele, on=["machineID", "datetime"])
dev = pre.groupby("comp")[["volt", "rotate", "pressure", "vibration"]].mean() / base - 1
print("\nDeviation from normal in the 48 h before failure\n" + (dev * 100).round(1).to_string())
