# Plant Reliability & Maintenance Command Center (Power BI)

A Power BI report that turns one year of hourly sensor data, error logs and maintenance records from 100 industrial machines into reliability KPIs, a downtime business case and an early-warning rule for maintenance planning.

![Executive Summary](docs/screenshots/01_executive_summary.png)

## Business questions

1. Which machines and machine models are least reliable (lowest MTBF)?
2. Which components cause most failures (Pareto)?
3. Do sensors show a pattern before a component fails, and how early?
4. Does machine age affect the failure rate?
5. What does unplanned downtime cost, and what could early warning save?

## Key findings (calendar year 2015)

| Finding | Number |
| --- | --- |
| Machine breakdowns / component failures | 719 / 761 |
| Fleet MTBF | 1,218 operating hours |
| Model 1 vs. Model 4 MTBF | 801 h vs. 1,630 h (Model 1 breaks down about 2x as often) |
| Machines older than 10 years | MTBF about 40% lower than machines up to 10 years old |
| Top two components (comp2 + comp1) | 59% of all component failures |
| Early-warning window | Each failure type shifts one sensor, starting 48 h before breakdown |
| Signature per component | comp1 voltage +12%, comp2 rotation -18%, comp3 pressure +25%, comp4 vibration +25% |
| Preventive share of replacements | 74%, yet failed parts had run ~90 days since their last replacement vs. ~50 days for preventive swaps |

## Dataset

Microsoft Azure Predictive Maintenance dataset (simulated by Microsoft, published on Kaggle). Five CSV files:

| File | Content | Rows used (2015) |
| --- | --- | --- |
| PdM_telemetry | Hourly voltage, rotation, pressure, vibration for 100 machines | 875,400 |
| PdM_errors | Non-breaking machine errors | 3,917 |
| PdM_maint | Component replacements (2014-2015) | 2,879 |
| PdM_failures | Component replacements caused by a failure | 761 |
| PdM_machines | Machine model and age | 100 |

Telemetry is stored as four quarterly CSV files in `data/telemetry/` and combined in Power Query.

## Data model

Star schema: three dimensions (`dim_date`, `dim_machine`, `dim_component`) filter five fact tables (`fact_telemetry`, `fact_failures`, `fact_maint`, `fact_errors`, `fact_prefailure`). All relationships are one-to-many and single-direction. Four disconnected what-if parameter tables drive the cost scenario. All 39 measures live in a dedicated `_Measures` table with display folders and descriptions.

## Power Query (M) highlights

- **Folder combine**: every CSV in `data/telemetry` is parsed and appended, so new periods can be added by dropping in a file.
- **Days since previous replacement**: grouped by machine and component, sorted, and shifted by one row to compute the interval (uses the 2014 history, then filters to 2015).
- **Corrective vs. preventive**: a replacement that matches a failure record (same machine, time and component) is corrective; all others are preventive.
- **Pre-failure window** (`fact_prefailure`): each failure is expanded into the 168 hours before it and joined to telemetry, about 124,000 rows that power the early-warning page.

## DAX highlights

```DAX
MTBF (hours) = DIVIDE ( [Operating Hours], [Failure Events] )

Availability % = DIVIDE ( [MTBF (hours)], [MTBF (hours)] + [MTTR Hours Value] )

Cumulative Failure Share % =
VAR CurrentFailures = [Component Failures]
VAR Ranked = ADDCOLUMNS ( ALLSELECTED ( dim_component[Component] ), "@Failures", [Component Failures] )
VAR Total = SUMX ( Ranked, [@Failures] )
RETURN IF ( NOT ISBLANK ( CurrentFailures ),
    DIVIDE ( SUMX ( FILTER ( Ranked, [@Failures] >= CurrentFailures ), [@Failures] ), Total ) )

Signature Sensor =
VAR Deviations = { ( "Voltage", ABS ( [Voltage Deviation %] ) ), ( "Rotation", ABS ( [Rotation Deviation %] ) ),
                   ( "Pressure", ABS ( [Pressure Deviation %] ) ), ( "Vibration", ABS ( [Vibration Deviation %] ) ) }
RETURN IF ( ISBLANK ( [Voltage Deviation %] ), BLANK (), MAXX ( TOPN ( 1, Deviations, [Value2], DESC ), [Value1] ) )
```

## Report pages

| Page | Purpose |
| --- | --- |
| Executive Summary | KPIs, monthly failures, machine ranking, what-if cost assumptions |
| Reliability | MTBF by model and age, Pareto, breakdown-rate heatmap, age vs. breakdown scatter |
| Early Warning | Sensor signature in the 168 h before failure and the resulting maintenance rule |
| Maintenance | Preventive vs. corrective replacements, intervals, machine errors |
| Machine Detail | Drill-through page per machine: KPIs, daily sensor trends, replacement history |

![Reliability](docs/screenshots/02_reliability.png)
![Early Warning](docs/screenshots/03_early_warning.png)
![Maintenance](docs/screenshots/04_maintenance.png)
![Machine Detail](docs/screenshots/05_machine_detail.png)

## Assumptions and limitations

- The data is simulated; the early-warning pattern is cleaner than real plant data would be.
- The dataset has no repair durations or costs. MTTR (default 8 h), downtime cost (default USD 1,000/h), share of failures caught early (default 30%) and planned repair time (default 2 h) are what-if parameters, labelled as assumptions in the report.
- Availability is inherent availability, MTBF / (MTBF + MTTR).

## How to open

1. Install Power BI Desktop (Windows, free).
2. Open `PlantReliability.pbip`.
3. If the folder was moved, change the `DataFolder` parameter (Transform data > Manage parameters) to the new `data\` path, then select **Refresh**.

`analysis/validate_metrics.py` recalculates the headline numbers in pandas as an independent check of the DAX results.

## Tools

Power BI Desktop (Power Query M, DAX, PBIP/TMDL project format), Python (pandas) for validation.

## Author

Sahat Samuel Frederick Hutasoit, Electrical Engineering (Control Systems), Institut Teknologi Sepuluh Nopember.
