"""PyInstaller entry: GUI without console."""

import sys

from acbatch.gui import main

if __name__ == "__main__":
    sys.exit(main() or 0)
