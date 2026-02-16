import sys
import os
from unittest.mock import MagicMock

# Force SQLite for all tests
# os.environ["DATABASE_URL"] = "sqlite:///./test_global.db"

# Mock sentence_transformers to avoid slow torch loading
sys.modules["sentence_transformers"] = MagicMock()
