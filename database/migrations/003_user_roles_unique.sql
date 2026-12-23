-- ============================================================================
-- 003_user_roles_unique.sql
-- One row per (user, role). UserService.assign_role checks for an existing row
-- and then inserts, so without this key two concurrent requests could both
-- insert the same pair and every JOIN on user_roles would return the user twice.
--
-- Live data on 2026-12-23: 5001 rows, 5001 distinct pairs, so no row changes.
-- If duplicates exist, this statement fails with error 1062 and alters nothing:
-- remove the extra rows first.
-- ============================================================================

ALTER TABLE user_roles
    ADD UNIQUE KEY uq_user_roles_user_role (user_id, role_id);
