-- Steps 3.8 to 3.10: New York yellow taxi trips, 2018.
-- These are the project's own queries on the themes named in the brief. They are NOT queries 1 to 10 of the
-- instructor's lab manual. If you have the manual, use its text for the submission.
-- Run with bigquery/run_sql.py, which fills in MONTH_START (for example 2018-01-01).

-- 1. Basics: trips, distance and money in the month
SELECT COUNT(*) AS trips, ROUND(AVG(trip_distance), 2) AS avg_miles,
       ROUND(AVG(fare_amount), 2) AS avg_fare, ROUND(SUM(total_amount), 0) AS total_paid
FROM `bigquery-public-data.new_york_taxi_trips.tlc_yellow_trips_2018`
WHERE DATE(pickup_datetime) BETWEEN DATE 'MONTH_START' AND LAST_DAY(DATE 'MONTH_START');

-- 2. Basics: trips per day
SELECT DATE(pickup_datetime) AS day, COUNT(*) AS trips
FROM `bigquery-public-data.new_york_taxi_trips.tlc_yellow_trips_2018`
WHERE DATE(pickup_datetime) BETWEEN DATE 'MONTH_START' AND LAST_DAY(DATE 'MONTH_START')
GROUP BY day
ORDER BY day;

-- 3. Basics: the busiest hours
SELECT EXTRACT(HOUR FROM pickup_datetime) AS hour, COUNT(*) AS trips
FROM `bigquery-public-data.new_york_taxi_trips.tlc_yellow_trips_2018`
WHERE DATE(pickup_datetime) BETWEEN DATE 'MONTH_START' AND LAST_DAY(DATE 'MONTH_START')
GROUP BY hour
ORDER BY trips DESC;

-- 4. Basics: payment types. Tips are only recorded for cards, so cash trips show almost none.
SELECT CASE CAST(payment_type AS STRING) WHEN '1' THEN 'Card' WHEN '2' THEN 'Cash' ELSE 'Other' END AS payment,
       COUNT(*) AS trips, ROUND(AVG(tip_amount), 2) AS avg_tip
FROM `bigquery-public-data.new_york_taxi_trips.tlc_yellow_trips_2018`
WHERE DATE(pickup_datetime) BETWEEN DATE 'MONTH_START' AND LAST_DAY(DATE 'MONTH_START')
GROUP BY payment
ORDER BY trips DESC;

-- 5. Location: the ten busiest pickup zones
SELECT z.zone_name, z.borough, COUNT(*) AS trips
FROM `bigquery-public-data.new_york_taxi_trips.tlc_yellow_trips_2018` AS t
JOIN (SELECT DISTINCT zone_id, zone_name, borough
      FROM `bigquery-public-data.new_york_taxi_trips.taxi_zone_geom`) AS z
  ON CAST(t.pickup_location_id AS STRING) = CAST(z.zone_id AS STRING)
WHERE DATE(t.pickup_datetime) BETWEEN DATE 'MONTH_START' AND LAST_DAY(DATE 'MONTH_START')
GROUP BY z.zone_name, z.borough
ORDER BY trips DESC
LIMIT 10;

-- 6. Fare: average fare and fare per mile by pickup borough
SELECT z.borough, COUNT(*) AS trips, ROUND(AVG(t.fare_amount), 2) AS avg_fare,
       ROUND(SUM(t.fare_amount) / SUM(t.trip_distance), 2) AS fare_per_mile
FROM `bigquery-public-data.new_york_taxi_trips.tlc_yellow_trips_2018` AS t
JOIN (SELECT DISTINCT zone_id, borough
      FROM `bigquery-public-data.new_york_taxi_trips.taxi_zone_geom`) AS z
  ON CAST(t.pickup_location_id AS STRING) = CAST(z.zone_id AS STRING)
WHERE DATE(t.pickup_datetime) BETWEEN DATE 'MONTH_START' AND LAST_DAY(DATE 'MONTH_START')
  AND t.trip_distance > 0 AND t.fare_amount > 0
GROUP BY z.borough
ORDER BY trips DESC;

-- 7. Fare: how it grows with distance
SELECT CASE WHEN trip_distance < 1 THEN 'a: under 1 mile' WHEN trip_distance < 3 THEN 'b: 1 to 3'
            WHEN trip_distance < 10 THEN 'c: 3 to 10' ELSE 'd: 10 or more' END AS distance,
       COUNT(*) AS trips, ROUND(AVG(fare_amount), 2) AS avg_fare
FROM `bigquery-public-data.new_york_taxi_trips.tlc_yellow_trips_2018`
WHERE DATE(pickup_datetime) BETWEEN DATE 'MONTH_START' AND LAST_DAY(DATE 'MONTH_START')
  AND trip_distance > 0 AND fare_amount > 0
GROUP BY distance
ORDER BY distance;

-- 8. Windows: daily trips with a seven-day moving average and the change from the day before
WITH daily AS (
  SELECT DATE(pickup_datetime) AS day, COUNT(*) AS trips
  FROM `bigquery-public-data.new_york_taxi_trips.tlc_yellow_trips_2018`
  WHERE DATE(pickup_datetime) BETWEEN DATE 'MONTH_START' AND LAST_DAY(DATE 'MONTH_START')
  GROUP BY day
)
SELECT day, trips, ROUND(AVG(trips) OVER (ORDER BY day ROWS BETWEEN 6 PRECEDING AND CURRENT ROW), 0) AS avg_7_days,
       trips - LAG(trips) OVER (ORDER BY day) AS change
FROM daily
ORDER BY day;

-- 9. Windows: the three busiest pickup zones of each borough
SELECT z.borough, z.zone_name, COUNT(*) AS trips,
       RANK() OVER (PARTITION BY z.borough ORDER BY COUNT(*) DESC) AS place
FROM `bigquery-public-data.new_york_taxi_trips.tlc_yellow_trips_2018` AS t
JOIN (SELECT DISTINCT zone_id, zone_name, borough
      FROM `bigquery-public-data.new_york_taxi_trips.taxi_zone_geom`) AS z
  ON CAST(t.pickup_location_id AS STRING) = CAST(z.zone_id AS STRING)
WHERE DATE(t.pickup_datetime) BETWEEN DATE 'MONTH_START' AND LAST_DAY(DATE 'MONTH_START')
GROUP BY z.borough, z.zone_name
QUALIFY place <= 3
ORDER BY z.borough, place;

-- 10. Anomalies: days whose trip count is more than 1.5 standard deviations from the month's average
WITH daily AS (
  SELECT DATE(pickup_datetime) AS day, COUNT(*) AS trips
  FROM `bigquery-public-data.new_york_taxi_trips.tlc_yellow_trips_2018`
  WHERE DATE(pickup_datetime) BETWEEN DATE 'MONTH_START' AND LAST_DAY(DATE 'MONTH_START')
  GROUP BY day
),
scored AS (
  SELECT day, trips, (trips - AVG(trips) OVER ()) / STDDEV(trips) OVER () AS z
  FROM daily
)
SELECT day, trips, ROUND(z, 2) AS z
FROM scored
WHERE ABS(z) > 1.5
ORDER BY ABS(scored.z) DESC;
