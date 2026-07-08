import sqlite3


def get_unique_school_codes():
    try:
        conn = sqlite3.connect('test_api.db')
        cursor = conn.cursor()
        cursor.execute("SELECT DISTINCT id FROM courses")
        ids = [row[0] for row in cursor.fetchall()]
        school_codes = set()
        for course_id in ids:
            if '-' in course_id:
                # The ID format is typically PREFIX-SCHOOL_CODE NUMBER
                # Example: CSCI-UA 101
                parts = course_id.split('-')
                if len(parts) > 1:
                    suffix_part = parts[1].split(' ')[0]
                    school_codes.add(suffix_part)
        
        print("Unique School Codes:")
        for code in sorted(list(school_codes)):
            print(code)
            
    except Exception as e:
        print(f"Error: {e}")
    finally:
        if 'conn' in locals():
            conn.close()

if __name__ == "__main__":
    get_unique_school_codes()
