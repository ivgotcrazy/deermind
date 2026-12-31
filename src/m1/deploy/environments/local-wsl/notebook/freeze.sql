-- 仅针对本批的隔离副本。业务账号只读清单，不能自行推进维护状态。
BEGIN;
SELECT current_database() = 'deermind_nb_01'
   AND :'manifest' ~ '^[0-9a-f]{64}$'
   AND (SELECT count(*) FROM product.anchor_batch) = 1
   AND (SELECT count(*) FROM product.material_edition WHERE status='published') = 2
   AND (SELECT count(*) FROM domain.anchor_reference) = 39
   AND (SELECT count(*) FROM domain.bank_entry) = 87
   AND (SELECT count(*) FROM product.learning_space) = 5
   AND NOT EXISTS (SELECT 1 FROM runtime.executions
                   WHERE state NOT IN ('completed','cancelled','failed'))
   AS safe \gset
\if :safe
CREATE SCHEMA notebook_rebuild;
REVOKE ALL ON SCHEMA notebook_rebuild FROM PUBLIC;
SET LOCAL search_path TO notebook_rebuild,pg_catalog;
CREATE TABLE run(
  batch_id uuid PRIMARY KEY,
  manifest text NOT NULL,
  phase text NOT NULL CHECK (phase IN ('staged','verified','cleaned'))
);
INSERT INTO run VALUES (:'batch'::uuid, :'manifest', 'staged');
CREATE TABLE old_items AS SELECT item_id FROM domain.bank_entry;
ALTER TABLE old_items ADD PRIMARY KEY(item_id);
CREATE TABLE old_roots AS
  SELECT object_id AS item_id,(content#>>'{source,question_node_id}')::uuid AS question_node_id
  FROM domain.object_version WHERE version=1 AND content#>>'{source,kind}'='textbook';
ALTER TABLE old_roots ADD PRIMARY KEY(question_node_id);
CREATE TABLE old_spaces AS
  SELECT space_id,student_id,textbook_id,target_id FROM product.learning_space;
ALTER TABLE old_spaces ADD PRIMARY KEY(space_id);
CREATE TABLE old_executions AS SELECT execution_id FROM runtime.executions;
CREATE TABLE old_anchor_history AS SELECT id FROM product.anchor_history;
CREATE TABLE old_batch AS SELECT edition_id,generation,results FROM product.anchor_batch;
CREATE TABLE old_references AS TABLE domain.anchor_reference;
CREATE TABLE old_sdk AS SELECT file_id FROM runtime.file_objects WHERE category='sdk_payload';
GRANT USAGE ON SCHEMA notebook_rebuild TO :"app";
GRANT SELECT ON ALL TABLES IN SCHEMA notebook_rebuild TO :"app";
COMMIT;
\else
ROLLBACK;
\echo Invalid staging target or unexpected source counts
DO $$ BEGIN RAISE EXCEPTION 'unsafe maintenance target'; END $$;
\endif
