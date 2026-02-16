import sqlite3

conn = sqlite3.connect("local.db")
cursor = conn.cursor()

# Get courses schema
cursor.execute('SELECT sql FROM sqlite_master WHERE type="table" AND name="courses"')
print("=== COURSES TABLE ===")
print(cursor.fetchone()[0])
print()

# Get sections schema
cursor.execute('SELECT sql FROM sqlite_master WHERE type="table" AND name="sections"')
print("=== SECTIONS TABLE ===")
print(cursor.fetchone()[0])
print()

# Get sample CS-UY courses
cursor.execute('SELECT id, title FROM courses WHERE id LIKE "CS-UY%" LIMIT 5')
print("=== SAMPLE CS-UY COURSES ===")
for row in cursor.fetchall():
    print(f"{row[0]}: {row[1]}")
print()

# Get sections for CS-UY 4523
cursor.execute("""
    SELECT section_code, semester, instructor, timing, location, status 
    FROM sections 
    WHERE course_id = "CS-UY 4523" 
    LIMIT 5
""")
print("=== CS-UY 4523 SECTIONS ===")
for row in cursor.fetchall():
    print(f"Section: {row[0]}, Semester: {row[1]}, Instructor: {row[2]}")

conn.close()
