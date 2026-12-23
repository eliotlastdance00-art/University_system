-- ============================================================================
-- 002_seed_reference_data.sql
-- Reference rows the application cannot start without. Values copied from the
-- live database on 2026-12-23.
--
-- roles:      the code orders roles by `level` (1 = highest authority).
-- time_slots: 80-minute class periods ("para"). Breaks: 10, 30, 10 minutes.
--             Slots 1-3 are the regular teaching day (ends 13:40);
--             slot 4 is used for extra / make-up classes.
-- ============================================================================

INSERT INTO roles (id, name, level) VALUES
    (1, 'admin',           1),
    (2, 'rector',          2),
    (3, 'prorektor',       3),
    (4, 'dean',            4),
    (5, 'department_head', 5),
    (6, 'teacher',         6),
    (7, 'student',         7);

INSERT INTO time_slots (id, slot_number, label, start_time, end_time) VALUES
    (1, 1, '1. Para', '09:00:00', '10:20:00'),
    (2, 2, '2. Para', '10:30:00', '11:50:00'),
    (3, 3, '3. Para', '12:20:00', '13:40:00'),
    (4, 4, '4. Para', '13:50:00', '15:10:00');
