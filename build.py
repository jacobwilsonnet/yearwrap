#!/usr/bin/env python3
"""Packs yearwrap into one file, dist/yearwrap.pyz, that runs with any Python 3.9+."""

import shutil
import tempfile
import zipapp
from pathlib import Path

root = Path(__file__).resolve().parent
target = root / "dist" / "yearwrap.pyz"
target.parent.mkdir(exist_ok=True)
with tempfile.TemporaryDirectory() as folder:
    shutil.copytree(root / "yearwrap", Path(folder) / "yearwrap", ignore=shutil.ignore_patterns("__pycache__"))
    (Path(folder) / "__main__.py").write_text(
        "import sys\nfrom yearwrap.cli import main\nsys.exit(main())\n")
    zipapp.create_archive(folder, target, interpreter="/usr/bin/env python3", compressed=True)
print("Built %s (%d KB)" % (target.relative_to(root), target.stat().st_size // 1024))
