import json
from pathlib import Path
from datetime import datetime


OUTPUT_DIR = Path("output")


def create_run_directory(domain: str) -> Path:
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    run_dir = OUTPUT_DIR / f"{timestamp}_{domain.replace('.', '_')}"
    run_dir.mkdir(parents=True, exist_ok=True)
    return run_dir


def save_json(data, filepath: Path):
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        