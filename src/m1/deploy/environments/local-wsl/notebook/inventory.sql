-- 交接清单只输出数量和摘要。保留所有对象的实际主键、版本与内容，不依赖估计行数。
BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY;
SET LOCAL TIME ZONE 'UTC';
SELECT jsonb_build_object(
  'schema', (SELECT version_num FROM public.alembic_version),
  'books', (SELECT count(*) FROM product.textbook),
  'roots', (SELECT count(DISTINCT content#>>'{source,question_node_id}')
            FROM domain.object_version WHERE content#>>'{source,kind}'='textbook'),
  'active', (SELECT count(*) FROM runtime.executions WHERE state NOT IN
              ('completed','cancelled','failed')),
  'references', (SELECT count(*) FROM domain.anchor_reference),
  'decisions', (SELECT count(*) FROM product.anchor_batch,
                LATERAL jsonb_array_elements(results) r WHERE r->>'role'<>'independent'),
  'spaces', (SELECT count(*) FROM product.learning_space),
  'items', (SELECT count(*) FROM domain.bank_entry),
  'versions', (SELECT count(*) FROM domain.object_version JOIN domain.bank_entry
               ON object_id=item_id),
  'files', (SELECT count(*) FROM runtime.file_objects),
  'approved', (SELECT count(*) FROM domain.bank_entry WHERE status='approved')
);
-- 同一快照逐表摘要。登录和会话状态不作为业务源，写入的事实另计。
SELECT format(
  'SELECT %L, count(*), encode(sha256(convert_to(coalesce(string_agg(h, '''' ORDER BY h), ''''), ''UTF8'')), ''hex'')
   FROM (SELECT encode(sha256(convert_to(to_jsonb(t)::text,''UTF8'')),''hex'') h FROM %I.%I t) q',
   schemaname||'.'||tablename,schemaname,tablename)
FROM pg_tables WHERE schemaname IN ('domain','product','runtime','ai','interaction','evaluation')
  AND tablename NOT IN ('auth_sessions','login_attempts','retrieval_entries','retrieval_updates')
ORDER BY schemaname,tablename
\gexec
ROLLBACK;
