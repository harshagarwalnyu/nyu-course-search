import requests
import sys

try:
    r = requests.get('http://localhost:8005/options', timeout=5)
    data = r.json()
    others = data['subjects'].get('Other', [])
    
    print(f"Total in Other: {len(others)}")
    if len(others) > 0:
        print("Remaining Others:", others)
    else:
        print("SUCCESS: Other category is empty!")
        
    # Also check for duplicate 'Other' in groups
    groups = data['all_subject_groups']
    other_count = groups.count('Other')
    print(f"'Other' count in groups: {other_count}")
    if other_count > 1:
        print("FAIL: Duplicate 'Other' group detected.")
    
except Exception as e:
    print(f"Error: {e}")
