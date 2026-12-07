"""Lets Python find the starter's shared/ folder (llm.py, fake_llm.py).

Provided: day1.py and conftest.py import it. It looks upwards from this folder
for shared/fake_llm.py, so it works wherever you copied the starter.
"""
import pathlib
import sys

_here = pathlib.Path(__file__).resolve().parent
for _folder in [_here, *_here.parents]:
    if (_folder / "shared" / "fake_llm.py").exists():
        if str(_folder) not in sys.path:
            sys.path.insert(0, str(_folder))
        break
else:
    raise RuntimeError("Can't find the starter's shared/ folder: keep this day's folder inside the starter.")
