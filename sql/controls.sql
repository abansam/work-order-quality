CREATE UNIQUE INDEX source_key ON records(source);
CREATE UNIQUE INDEX original_key ON originals(source);
CREATE UNIQUE INDEX event_key ON exceptions(source,rule);
CREATE UNIQUE INDEX asset_key ON assets(asset);
CREATE UNIQUE INDEX dispatch_key ON dispatch(order_id);
CREATE UNIQUE INDEX released_order ON records(order_id) WHERE decision='Release';
CREATE VIEW released AS SELECT * FROM records WHERE decision='Release';
CREATE VIEW queue AS
WITH ranked AS (
 SELECT e.*, ROW_NUMBER() OVER (
 PARTITION BY source ORDER BY CASE severity WHEN 'Hold' THEN 1 ELSE 2 END, rule
 ) AS priority FROM exceptions e WHERE decision IN ('Hold','Review')
)
SELECT r.*, q.owner AS first_owner, q.rule AS first_check, q.action
FROM records r JOIN ranked q USING(source) WHERE priority=1;

CREATE VIEW handoffs AS
WITH intake AS (
 SELECT substr(r.source,1,instr(r.source,':')-1) AS channel, r.*,
 EXISTS(SELECT 1 FROM exceptions e WHERE e.source=r.source AND rule='Late') AS late
 FROM records r WHERE decision <> 'Suppress'
)
SELECT channel, COUNT(*) AS submissions, SUM(late) AS delayed,
 ROUND(100.0*SUM(late)/COUNT(*),2) AS late_pct,
 SUM(decision='Release') AS released
FROM intake GROUP BY channel;

CREATE VIEW unsafe_release AS
SELECT r.source FROM released r
LEFT JOIN assets a USING(asset)
LEFT JOIN dispatch d USING(order_id)
LEFT JOIN exceptions e USING(source)
WHERE a.site IS NULL OR a.site<>r.site OR d.asset IS NULL OR d.asset<>r.asset
 OR e.rule IS NOT NULL OR CAST(r.crew_hours AS REAL)<=0 OR r.completed>r.submitted;

CREATE VIEW unreconciled AS
SELECT o.source FROM originals o LEFT JOIN records r USING(source)
WHERE r.source IS NULL OR (r.decision IN ('Review','Hold') AND
 NOT EXISTS (SELECT 1 FROM queue q WHERE q.source=o.source))
UNION ALL SELECT source FROM unsafe_release;
