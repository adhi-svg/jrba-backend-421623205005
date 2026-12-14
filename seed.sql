-- AI-assisted (Copilot), checked by me.
DELETE FROM loans;
DELETE FROM members;
DELETE FROM books;

INSERT INTO books (id, title, author, category, copies) VALUES
 (1, 'Ponniyin Selvan', 'Kalki Krishnamurthy', 'Tamil', 3),
 (2, 'Thirukkural', 'Thiruvalluvar', 'Tamil', 5),
 (3, 'Sivagamiyin Sabatham', 'Kalki Krishnamurthy', 'Tamil', 2),
 (4, 'Wings of Fire', 'A. P. J. Abdul Kalam', 'Biography', 4),
 (5, 'The Story of My Experiments with Truth', 'M. K. Gandhi', 'Biography', 2),
 (6, 'Malgudi Days', 'R. K. Narayan', 'Fiction', 3),
 (7, 'The Guide', 'R. K. Narayan', 'Fiction', 1),
 (8, 'A Brief History of Time', 'Stephen Hawking', 'Science', 2),
 (9, 'The Selfish Gene', 'Richard Dawkins', 'Science', 1),
 (10, 'Cosmos', 'Carl Sagan', 'Science', 1);
INSERT INTO members (id, name, phone, joined_on) VALUES
 (1, 'Arun Kumar', '9876500001', '2026-01-10'),
 (2, 'Divya R', '9876500002', '2026-02-14'),
 (3, 'Farhan S', '9876500003', '2026-03-01'),
 (4, 'Lakshmi P', '9876500004', '2026-06-20'),
 (5, 'Vignesh M', '9876500005', '2026-09-05');
INSERT INTO loans (id, book_id, member_id, borrowed_on, due_on, returned_on, fine) VALUES
 (1, 1, 1, '2026-10-01', '2026-10-15', '2026-10-14', 0),
 (2, 4, 1, '2026-11-01', '2026-11-15', NULL, 0),
 (3, 6, 2, '2026-10-20', '2026-11-03', '2026-11-08', 10),
 (4, 1, 2, '2026-11-10', '2026-11-24', NULL, 0),
 (5, 7, 3, '2026-11-05', '2026-11-19', NULL, 0),
 (6, 2, 3, '2026-09-15', '2026-09-29', '2026-10-05', 12),
 (7, 8, 4, '2026-11-20', '2026-12-04', '2026-12-01', 0),
 (8, 1, 5, '2026-11-25', '2026-12-09', NULL, 0);
