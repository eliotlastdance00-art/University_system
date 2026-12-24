-- ============================================================================
-- 003_user_roles_unique.sql
-- One row per (user, role). UserService.assign_role checks for an existing row
-- and then inserts, so without this key two concurrent requests could both
-- insert the same pair and every JOIN on user_roles would return the user twice.
--
-- Live data on 2026-12-23: 5001 rows, 5001 distinct pairs, so no row changes.
-- If duplicates exist, the ALTER fails with error 1062 and alters nothing:
-- remove the extra rows first.
--
-- Deploy the application code of this change before running this migration:
-- the new code maps the 1062 error to 409, the old code would answer 500.
--
-- MySQL DDL commits on its own and MySQL 8.0 has no ADD INDEX IF NOT EXISTS.
-- The key is added only when it is missing, so a rerun after an interrupted
-- run (key created, version not yet recorded) succeeds.
-- ============================================================================

SET @uq_exists = (
    SELECT COUNT(*)
    FROM information_schema.statistics
    WHERE table_schema = DATABASE()
      AND table_name = 'user_roles'
      AND index_name = 'uq_user_roles_user_role'
);

SET @ddl = IF(
    @uq_exists = 0,
    'ALTER TABLE user_roles ADD UNIQUE KEY uq_user_roles_user_role (user_id, role_id)',
    'DO 0'
);

PREPARE stmt FROM @ddl;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;
