import collections

import requests

try:
    r = requests.get('http://localhost:8005/options', timeout=5)
    data = r.json()
    others = data['subjects'].get('Other', [])
    
    prefixes = collections.defaultdict(list)
    for course in others:
        parts = course.split('-')
        if len(parts) > 1:
            prefix = parts[0]
            prefixes[prefix].append(course)
        else:
            prefixes['NO-PREFIX'].append(course)
            
    print(f"Total in Other: {len(others)}")
    for p, courses in sorted(prefixes.items(), key=lambda x: len(x[1]), reverse=True):
        print(f"{p} ({len(courses)}): {', '.join(courses[:5])}...")
except Exception as e:
    print(f"Error: {e}")
