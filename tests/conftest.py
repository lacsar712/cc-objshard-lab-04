# -*- coding: utf-8 -*-
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
os.environ.setdefault("OBJSHARD_DATA", tempfile.mkdtemp(prefix="objshard-test-"))
os.environ.setdefault("LAB_FRONTEND", str(ROOT / "frontend"))
