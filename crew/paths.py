"""Where the code and the private data are. Set ROTTIE_DATA to the private data folder (default: <repo>/run)."""
import os
import sys
from pathlib import Path

CREW = Path(__file__).resolve().parent
REPO = CREW.parent
DATA = Path(os.environ.get("ROTTIE_DATA") or REPO / "run").resolve()
WORK = DATA / "expand" / "crew"  # slots/, out/, review/, pools.json
IMAGE_POOL = DATA / "image_pool"
for folder in (REPO, CREW / "manga", CREW):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))
