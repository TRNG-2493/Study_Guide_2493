"""Make the Week 10 ShopBot importable from the Week 11 examples."""

import pathlib
import sys

SHOPBOT_DIR = pathlib.Path(__file__).resolve().parents[1] / "week-10" / "shopbot"
sys.path.insert(0, str(SHOPBOT_DIR))
