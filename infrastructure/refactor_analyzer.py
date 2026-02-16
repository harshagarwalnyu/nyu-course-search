import os
import re
import ast
import sys
from pathlib import Path
from typing import Set, List, Dict, Tuple

# Configuration
# Assuming we run from the project root
ROOT_DIR = Path.cwd()
FRONTEND_ROOT = ROOT_DIR / "frontend"
BACKEND_ROOT = ROOT_DIR / "backend"

REPORT_PATH = ROOT_DIR / "analysis_report.txt"

def get_files(root: Path, extensions: Set[str]) -> Set[Path]:
    files = set()
    if not root.exists():
        return set()
    for ext in extensions:
        files.update(root.rglob(f"*{ext}"))
    return {f.resolve() for f in files if "node_modules" not in str(f) and ".venv" not in str(f) and "__pycache__" not in str(f) and "site-packages" not in str(f)}

# --- Frontend Analysis ---
def analyze_frontend(root: Path) -> Tuple[Set[Path], Set[Path]]:
    extensions = {".ts", ".tsx", ".js", ".jsx"}
    all_files = get_files(root, extensions)
    
    # Entry points (roots)
    visited = set()
    # Define entry points relative to root
    possible_entries = [
        "src/main.tsx",
        "vite.config.ts",
        "index.html",
        "postcss.config.js",
        "tailwind.config.js",
        ".eslintrc.cjs",
    ]
    
    queue = []
    for entry in possible_entries:
        f = root / entry
        if f.exists():
            # If it's in our scan list (ts/js), add to queue
            # If it's html, we parse it for scripts
            if f.suffix in extensions:
                res = f.resolve()
                if res in all_files:
                    visited.add(res)
                    queue.append(res)
            elif f.suffix == ".html":
                # Parse HTML for src="..."
                try:
                    content = f.read_text(encoding="utf-8", errors="ignore")
                    # src="/src/main.tsx" or src="./src/main.tsx"
                    # matches src="(.+?)"
                    src_matches = re.findall(r'src=["\'](.+?)["\']', content)
                    for src in src_matches:
                        # resolve relative to html file or root
                        if src.startswith("/"):
                            cand = (root / src.lstrip("/")).resolve()
                        else:
                            cand = (f.parent / src).resolve()
                        
                        if cand in all_files:
                            if cand not in visited:
                                visited.add(cand)
                                queue.append(cand)
                except Exception:
                    pass

    # Regex for imports
    import_pattern = re.compile(r"""(?:import|require)\s*(?:\(|.+?from)?\s*['"]([^'"]+)['"]""")
    
    while queue:
        current_file = queue.pop(0)
        
        try:
            content = current_file.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue

        matches = import_pattern.findall(content)
        
        dir_path = current_file.parent
        
        for import_path in matches:
            # Skip non-relative/non-absolute refs (libraries)
            if not import_path.startswith(".") and not import_path.startswith("/"):
                # Check if it's an alias? simplified: assume no aliases for now unless we see them
                continue
                
            if import_path.startswith("."):
                resolved = (dir_path / import_path).resolve()
            elif import_path.startswith("/"):
                 resolved = (root / "src" / import_path.lstrip("/")).resolve()
            else:
                continue
            
            candidates = [resolved]
            for ext in extensions:
                candidates.append(resolved.with_suffix(ext))
                candidates.append(resolved / f"index{ext}")
            
            for cand in candidates:
                if cand in all_files and cand not in visited:
                    visited.add(cand)
                    queue.append(cand)
                    break
                elif cand in visited:
                    break
    
    dead_files = all_files - visited
    return visited, dead_files

# --- Backend Analysis ---
def analyze_backend(root: Path) -> Tuple[Set[Path], Set[Path]]:
    extensions = {".py"}
    all_files = get_files(root, extensions)
    
    visited = set()
    # Simple heuristic: any file in root dir is a potential entry script
    # Plus tests
    root_files = [f for f in all_files if f.parent == root]
    test_files = [f for f in all_files if "test" in f.name or "tests" in f.parts]
    
    entry_points = set(root_files + test_files)
    
    queue = list(entry_points)
    visited = set(entry_points)

    while queue:
        current_file = queue.pop(0)
        
        try:
            content = current_file.read_text(encoding="utf-8", errors="ignore")
            tree = ast.parse(content)
        except Exception:
            continue

        for node in ast.walk(tree):
            candidates = []
            if isinstance(node, ast.Import):
                for alias in node.names:
                    parts = alias.name.replace(".", "/")
                    candidates.append(root / f"{parts}.py")
                    candidates.append(root / parts / "__init__.py")
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    parts = node.module.replace(".", "/")
                    if node.level > 0:
                        base = current_file.parent
                        for _ in range(node.level - 1):
                            base = base.parent
                        candidates.append(base / f"{parts}.py")
                        candidates.append(base / parts / "__init__.py")
                    else:
                        candidates.append(root / f"{parts}.py")
                        candidates.append(root / parts / "__init__.py")
                else:
                    base = current_file.parent
                    for _ in range(node.level - 1):
                        base = base.parent
                    candidates.append(base / "__init__.py")
            
            for cand in candidates:
                cand_res = cand.resolve()
                if cand_res in all_files and cand_res not in visited:
                    visited.add(cand_res)
                    queue.append(cand_res)
                
    dead_files = all_files - visited
    return visited, dead_files

# --- Hollow Directory Analysis ---
def analyze_hollow_dirs(root: Path) -> List[Path]:
    hollow = []
    for dirpath, dirnames, filenames in os.walk(root, topdown=False):
        dp = Path(dirpath)
        if any(x in str(dp) for x in ["node_modules", ".venv", "__pycache__", ".git", "dist", "build"]):
            continue
            
        valid_files = [f for f in filenames if f not in {".DS_Store", ".gitkeep", "conftest.py", "__init__.py"}]
        # Treat directories with only __init__.py as empty/hollow? Maybe too aggressive.
        # Let's stick to literal count
        
        raw_files = [f for f in filenames if f not in {".DS_Store"}]
        raw_dirs = [d for d in dirnames if d not in {"__pycache__"}]
        
        total_items = len(raw_files) + len(raw_dirs)
        
        if total_items <= 1 and dp != root:
            hollow.append(dp)
            
    return hollow

def main():
    with open(REPORT_PATH, "w", encoding="utf-8") as log:
        def write(msg):
            print(msg)
            log.write(msg + "\n")
            
        write("--- Course-Search Refactoring Report ---")
        write(f"Root: {ROOT_DIR}")
        
        # Frontend
        write("\n[FRONTEND ANALYSIS]")
        try:
            f_visited, f_dead = analyze_frontend(FRONTEND_ROOT)
            write(f"Total Files: {len(f_visited) + len(f_dead)}")
            write(f"Dead Files: {len(f_dead)}")
            for f in sorted(f_dead):
                rel = f.relative_to(ROOT_DIR)
                write(f"DEAD: {rel}")
        except Exception as e:
            write(f"Error: {e}")
            import traceback
            traceback.print_exc(file=log)

        # Backend
        write("\n[BACKEND ANALYSIS]")
        try:
            b_visited, b_dead = analyze_backend(BACKEND_ROOT)
            write(f"Total Files: {len(b_visited) + len(b_dead)}")
            write(f"Dead Files: {len(b_dead)}")
            for f in sorted(b_dead):
                rel = f.relative_to(ROOT_DIR)
                write(f"DEAD: {rel}")
        except Exception as e:
            write(f"Error: {e}")
            import traceback
            traceback.print_exc(file=log)
            
        # Hollow Dirs
        write("\n[HOLLOW DIRECTORIES]")
        try:
            h_nodes = analyze_hollow_dirs(FRONTEND_ROOT) + analyze_hollow_dirs(BACKEND_ROOT)
            for d in sorted(h_nodes):
                rel = d.relative_to(ROOT_DIR)
                write(f"HOLLOW: {rel}")
        except Exception as e:
            write(f"Error: {e}")

if __name__ == "__main__":
    main()
