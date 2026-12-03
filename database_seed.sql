-- Run after `python manage.py migrate`
INSERT INTO app_role (name) VALUES ('student'), ('faculty'), ('admin');

-- Password hash for "Password123!" using Django's PBKDF2
INSERT INTO auth_user
  (password, is_superuser, username, first_name, last_name, email, is_staff, is_active, date_joined, role_id)
VALUES
  ('pbkdf2_sha256$600000$YOUR_HASH_HERE$...', 0, 'alice', 'Alice', 'Smith',
   'alice@example.com', 0, 1, NOW(), 1);

INSERT INTO app_facility (name, facility_type, capacity, location, is_active)
VALUES ('Physics Lab A', 'lab', 30, 'Building 4', 1),
       ('Lecture Hall 101', 'room', 120, 'Main Hall', 1);