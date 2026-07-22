"""AutoCAD Batch Task Generator.

An unattended batch-processing framework built on AccoreConsole + AutoLISP + SCR.
All batch tasks run silently in the background and never pop up a CAD window.

The top-level orchestrator (this Python package) is responsible for:
  traversing DWG files -> backup -> generating run scripts -> invoking
  accoreconsole.exe -> collecting logs -> resuming from checkpoints ->
  summarizing reports.

See acbatch.modules for the list of modules.
"""

__version__ = "0.1.0"
