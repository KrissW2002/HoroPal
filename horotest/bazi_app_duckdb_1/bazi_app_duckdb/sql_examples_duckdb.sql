-- Example queries on bazi.duckdb (DuckDB). Open with the duckdb CLI: duckdb bazi.duckdb

-- 1. Month-start solar terms (sheet sart2) for พ.ศ. 2541
SELECT month, day, strftime(TIMESTAMP '2000-01-01' + to_seconds(CAST(round(time_frac*86400) AS BIGINT)), '%H:%M') AS time FROM solar_terms
WHERE be_year = 2541 AND kind = 'jie' ORDER BY month;

-- 2. The term the month pillar uses for a birth on 30 Oct 2541
SELECT day, strftime(TIMESTAMP '2000-01-01' + to_seconds(CAST(round(time_frac*86400) AS BIGINT)), '%H:%M') FROM solar_terms WHERE be_year = 2541 AND month = 10 AND kind = 'jie';

-- 3. Year offset for the day pillar (cal!B20:C99): position 61 in the 80-year cycle
SELECT value FROM lookup WHERE table_name = 'cal_B20_C99' AND key = 61;

-- 4. Stem names
SELECT idx, thai FROM stems ORDER BY idx;

-- 5. Which years have the earliest Lichun (February month-start term)?
SELECT be_year, day, strftime(TIMESTAMP '2000-01-01' + to_seconds(CAST(round(time_frac*86400) AS BIGINT)), '%H:%M') FROM solar_terms
WHERE kind = 'jie' AND month = 2 ORDER BY day, time_frac LIMIT 5;

-- 6. DuckDB extra: average Lichun time per decade (analytics it is good at)
SELECT (be_year // 10) * 10 AS decade,
       strftime(TIMESTAMP '2000-01-01' + to_seconds(CAST(round(avg(time_frac)*86400) AS BIGINT)), '%H:%M') AS avg_time,
       min(day) AS earliest_day, max(day) AS latest_day
FROM solar_terms WHERE kind = 'jie' AND month = 2
GROUP BY decade ORDER BY decade;

-- 7. DuckDB extra: read the SQLite version directly, no copy needed
-- INSTALL sqlite;
-- LOAD sqlite;
-- ATTACH 'bazi.db' AS lite (TYPE sqlite);
-- SELECT count(*) FROM lite.solar_terms;
