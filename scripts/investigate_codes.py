import sqlite3
import os

def check_unknown_codes():
    # Connect to the actual postgres DB would be ideal but I can't easily from here without installing psycopg2.
    # However, the user is running the app with docker. 
    # I can try to connect to the sqlite db if it has data, but the user is using postgres in docker.
    # The previous `test_api.db` was just for testing.
    # I should try to infer from the codes provided by the user: ML, NA, ND, NE, NL, NS, NY
    
    # Let's search the codebase first to see if these are mentioned in any seed files or scrapers.
    pass

if __name__ == "__main__":
    pass
