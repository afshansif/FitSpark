-- Step 3.10: questions about our own data, in the style of the taxi queries.
-- Run with bigquery/run_sql.py, which fills in PROJECT_ID. The tables are loaded by bigquery/etl.py.

-- A. Sessions and money by city
SELECT b.sim_city, COUNT(*) AS sessions,
       SUM(s.sim_quantity * s.sim_unit_price) AS revenue,
       SUM(s.sim_quantity * (s.sim_unit_price - s.sim_unit_cost)) AS profit
FROM `PROJECT_ID.sales_dw.sessions` AS s
JOIN `PROJECT_ID.sales_dw.branches` AS b USING (sim_branch_id)
GROUP BY b.sim_city
ORDER BY revenue DESC;

-- B. The three hardest sessions of each workout type
SELECT workout_type, sim_session_id, calories_burned
FROM `PROJECT_ID.sales_dw.sessions`
WHERE TRUE
QUALIFY ROW_NUMBER() OVER (PARTITION BY workout_type ORDER BY calories_burned DESC) <= 3
ORDER BY workout_type, calories_burned DESC;

-- C. Unusual sessions: more than 2 standard deviations from the average of their type
WITH stats AS (
  SELECT workout_type, AVG(calories_burned) AS mean, STDDEV(calories_burned) AS sd
  FROM `PROJECT_ID.sales_dw.sessions`
  GROUP BY workout_type
)
SELECT s.sim_session_id, s.workout_type, s.calories_burned,
       ROUND((s.calories_burned - t.mean) / t.sd, 2) AS z
FROM `PROJECT_ID.sales_dw.sessions` AS s
JOIN stats AS t USING (workout_type)
WHERE ABS(s.calories_burned - t.mean) > 2 * t.sd
ORDER BY ABS(z) DESC;
