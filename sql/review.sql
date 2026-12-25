-- Expect zero rows
SELECT * FROM unreconciled;
SELECT * FROM handoffs;
SELECT first_owner, decision, COUNT(*) AS pending FROM queue
GROUP BY first_owner,decision ORDER BY pending DESC;
-- Compare conflicting versions with the independent assignment
SELECT r.*, d.asset AS approved FROM records r
JOIN exceptions e USING(source) LEFT JOIN dispatch d ON d.order_id=r.order_id
WHERE e.rule='Conflict' ORDER BY r.order_id, r.source;
-- Rebuild the field history for one source
SELECT a.*, r.decision FROM audit a JOIN records r USING(source)
WHERE a.source=(SELECT MIN(source) FROM audit);
