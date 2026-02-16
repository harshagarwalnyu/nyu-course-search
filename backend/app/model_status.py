"""Model status tracking for progressive loading system."""

import os
from typing import Literal

# Global state for model tracking
current_model: Literal["lightweight", "full"] = "lightweight"
qwen3_available: bool = False
qwen3_broken: bool = False  # Track if load failure occurred


def check_qwen3_available() -> bool:
    """Check if Qwen3-Embedding-8B model is downloaded and available."""
    if qwen3_broken:
        return False

    base_path = "/models/models--Qwen--Qwen3-Embedding-8B"
    if not (os.path.exists(base_path) and os.path.isdir(base_path)):
        return False

    # Check for snapshots (HuggingFace cache structure)
    # The actual files are usually inside snapshots/<commit_hash>/
    snapshots_path = os.path.join(base_path, "snapshots")
    if not os.path.exists(snapshots_path):
        # Fallback: maybe it's a direct download (not likely with cache system but possible)
        return os.path.exists(os.path.join(base_path, "config.json"))

    # Check if there is at least one snapshot with a config.json
    try:
        snapshots = os.listdir(snapshots_path)
        for snapshot in snapshots:
            snap_dir = os.path.join(snapshots_path, snapshot)
            if os.path.exists(os.path.join(snap_dir, "config.json")):
                return True
    except OSError:
        return False

    return False


def set_model_broken(is_broken: bool):
    """Mark the model as broken (e.g. failed to load)."""
    global qwen3_broken
    qwen3_broken = is_broken


def get_model_status() -> dict:
    """Get current model status for API responses."""
    global current_model, qwen3_available

    qwen3_available = check_qwen3_available()

    return {
        "current_model": current_model,
        "qwen3_available": qwen3_available,
        "qwen3_ready": qwen3_available and current_model == "lightweight",
        "model_info": {
            "lightweight": {"name": "all-MiniLM-L6-v2", "size": "~90MB", "quality": "good"},
            "full": {"name": "Qwen3-Embedding-8B", "size": "~8GB", "quality": "state-of-the-art"},
        },
    }


def mark_model_upgraded():
    """Mark that the full model is now in use (called after restart)."""
    global current_model
    current_model = "full"
