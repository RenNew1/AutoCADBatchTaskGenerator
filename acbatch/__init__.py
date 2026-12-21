"""AutoCAD Batch Task Generator.

An unattended batch-processing framework built on AccoreConsole + AutoLISP + SCR.
All batch tasks run silently in the background and never pop up a CAD window.

The top-level orchestrator (this Python package) is responsible for:
  traversing DWG files -> backup -> generating run scripts -> invoking
  accoreconsole.exe -> collecting logs -> resuming from checkpoints ->
  summarizing reports.

See acbatch.modules for the list of modules.
"""

# Single source of truth for the release version.
# When bumping: update this value, then the installer strings
# (installer/build_installer.ps1 $Version, installer/AutoCADBatchTaskGenerator.iss
# MyAppVersion) and CHANGELOG.md in the same commit; CI checks they stay in sync.
__version__ = "0.1.0"
