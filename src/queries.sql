-- SQLite teaching model created in RAM by build.py. All money in cents.
CREATE TABLE calendar(day TEXT PRIMARY KEY);
CREATE TABLE encounter(
  id TEXT PRIMARY KEY, day TEXT REFERENCES calendar(day), person TEXT NOT NULL,
  org TEXT NOT NULL, county TEXT NOT NULL, kind TEXT NOT NULL,
  acute INTEGER CHECK (acute IN (0,1)), covid INTEGER CHECK (covid IN (0,1)),
  claim INTEGER NOT NULL, paid INTEGER NOT NULL
);
CREATE INDEX encounter_day ON encounter(day,acute);
CREATE VIEW day_card AS
SELECT c.day, count(e.id) total,
       coalesce(sum(acute),0) n,
       count(DISTINCT CASE WHEN acute=1 THEN person END) people,
       count(DISTINCT CASE WHEN acute=1 THEN org END) sites,
       sum(CASE WHEN kind='emergency' THEN 1 ELSE 0 END) er,
       sum(CASE WHEN kind='inpatient' THEN 1 ELSE 0 END) ip,
       sum(CASE WHEN kind='urgentcare' THEN 1 ELSE 0 END) uc,
       coalesce(sum(covid),0) cov, coalesce(sum(acute*covid),0) both,
       coalesce(sum(acute*claim),0) claim, coalesce(sum(acute*paid),0) paid
FROM calendar c LEFT JOIN encounter e ON c.day=e.day GROUP BY c.day;
-- REPORT QUERIES
-- Bind values. Day strings use local ISO dates.
SELECT * FROM day_card WHERE day=:day;
SELECT count(*) observed_days, sum(n) admissions_scope_d5,
       sum(CASE WHEN n>:k THEN 1 ELSE 0 END) over_days,
       sum(CASE WHEN n>:k THEN n-:k ELSE 0 END) excess
FROM day_card WHERE day BETWEEN :start AND :end;
SELECT org, count(*) AS visits, sum(claim) AS claim_cents,
       sum(paid)*1.0/nullif(sum(claim),0) AS coverage_ratio
FROM encounter WHERE day=:day AND acute=1
GROUP BY org ORDER BY visits DESC, org LIMIT :top_n;
