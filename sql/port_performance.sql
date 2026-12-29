-- Run against outputs/port_calls.sqlite after python src/analyze.py.
-- KPIs are computed from validated, derived call-level records.

-- 1. Port operational performance by year.
SELECT year, port, COUNT(*) AS calls,
       ROUND(AVG(waiting_hours), 2) AS mean_wait_hours,
       ROUND(AVG(turnaround_hours), 2) AS mean_turnaround_hours,
       ROUND(100.0 * AVG(on_time), 1) AS on_time_pct
FROM port_calls
GROUP BY year, port
ORDER BY year, mean_wait_hours DESC;

-- 2. Year-over-year change in average waiting hours by port.
WITH yearly AS (
  SELECT port, year, AVG(waiting_hours) AS mean_wait
  FROM port_calls GROUP BY port, year
), compared AS (
  SELECT *, LAG(mean_wait) OVER (PARTITION BY port ORDER BY year) AS prior_wait,
            LAG(year) OVER (PARTITION BY port ORDER BY year) AS prior_year
  FROM yearly
)
SELECT port, year, ROUND(mean_wait, 2) AS wait_hours,
       ROUND(100 * (mean_wait - prior_wait) / NULLIF(prior_wait, 0), 1) AS yoy_pct
FROM compared WHERE year = prior_year + 1 ORDER BY yoy_pct;

-- 3. Delay causes for calls waiting more than 6 hours.
SELECT delay_cause, COUNT(*) AS delayed_calls,
       ROUND(SUM(waiting_hours), 1) AS total_wait_hours
FROM port_calls WHERE long_wait = 1
GROUP BY delay_cause ORDER BY delayed_calls DESC;

-- 4. Weighted berth productivity (never combine tonnes and TEU).
SELECT year, port, vessel_type, cargo_unit, SUM(cargo_volume) AS total_cargo,
       ROUND(SUM(cargo_volume) / NULLIF(SUM(service_hours), 0), 2) AS cargo_per_berth_hour
FROM port_calls
GROUP BY year, port, vessel_type, cargo_unit
ORDER BY year, port, vessel_type;
