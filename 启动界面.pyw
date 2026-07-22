"""Double-click to launch the GUI (runs via pythonw, no console window).

If double-clicking does nothing, make sure Python is installed and .pyw is
associated with pythonw.exe; or run from a terminal:  python -m acbatch gui
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from acbatch.gui import main

if __name__ == "__main__":
    main()
