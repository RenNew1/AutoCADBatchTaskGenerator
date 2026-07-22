"""Registry of the ten feature modules.

Each module declares:
  id / name / description
  lisp        : LISP libraries to load (filenames under script/; acb-common is auto-prepended)
  entry       : LISP entry function name
  mode        : run mode, which decides which file accoreconsole opens and whether to save
      - "modify"   : copy source -> output copy, open the copy, modify in place and QSAVE (source untouched)
      - "convert"  : open source, SAVEAS to output (may change version/DXF), source untouched
      - "readonly" : open source read-only; artifacts (PDF/data) written to output, drawing not saved
  out_suffix  : output extension change (.dxf/.pdf/.xlsx); None keeps .dwg
  config_name : read config/<name>.json as module parameters (optional)
  finalize    : optional post-processing function (e.g. aggregating Excel), signature finalize(cfg, jobs, log_dir)

Parameters are serialized by scriptgen into the *acb-params* association list and passed to LISP.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Optional

from . import extract_excel, titleblock_data


@dataclass
class Module:
    id: str
    name: str
    description: str
    lisp: list[str]
    entry: str
    mode: str
    out_suffix: Optional[str] = None
    config_name: Optional[str] = None
    # Extra fixed parameters (merged with config)
    extra_params: dict[str, Any] = field(default_factory=dict)
    finalize: Optional[Callable[..., None]] = None
    # Inject per-drawing parameters at run time (e.g. matching titleblock data from Excel). Signature (cfg, mcfg, job) -> dict
    param_hook: Optional[Callable[..., dict]] = None


MODULES: dict[str, Module] = {
    "m01": Module(
        id="m01",
        name="Batch plotting / PDF export",
        description="Traverse all DWGs in the directory, activate each layout, apply CTB/STB plot "
                    "styles, switch between monochrome/color, name by titleblock fields, and "
                    "silently export PDFs in the background, preserving the original directory structure.",
        lisp=["m01-plot-pdf.lsp"],
        entry="acb:m01-run",
        mode="readonly",
        out_suffix=".pdf",
        config_name="plot_styles",
    ),
    "m02": Module(
        id="m02",
        name="Batch DWG version conversion",
        description="Batch save-as to older versions such as 2013/2018/2020, or convert between "
                    "DWG and DXF, with automatic backup, detecting and skipping corrupt drawings.",
        lisp=["m02-version-convert.lsp"],
        entry="acb:m02-run",
        mode="convert",
        config_name="version_convert",
    ),
    "m03": Module(
        id="m03",
        name="Batch drawing repair and cleanup",
        description="Batch AUDIT repair, full PURGE of redundant style resources, cleanup of proxy "
                    "graphics / orphaned block references / invalid entities, optional batch binding "
                    "of Xrefs, and reduction of file size.",
        lisp=["m03-repair-purge.lsp"],
        entry="acb:m03-run",
        mode="modify",
        config_name="repair",
    ),
    "m04": Module(
        id="m04",
        name="Layer standardization",
        description="Load the enterprise DWS layer standard, batch-map layer names/colors/lineweights/"
                    "linetypes, freeze/lock/turn off specified layers, clean up empty layers with no "
                    "objects, and output a diff comparison log.",
        lisp=["m04-layer-standardize.lsp"],
        entry="acb:m04-run",
        mode="modify",
        config_name="layer_standard",
    ),
    "m05": Module(
        id="m05",
        name="Batch titleblock attribute editing",
        description="Batch-edit title-bar/titleblock block attributes (project name/drawing number/"
                    "revision/designer/reviewer/date, etc.), with support for bulk backfill from Excel "
                    "and precise matching of attribute tags.",
        lisp=["m05-titleblock-attr.lsp"],
        entry="acb:m05-run",
        mode="modify",
        config_name="field_mapping",
        param_hook=titleblock_data.hook,
    ),
    "m06": Module(
        id="m06",
        name="Text find and replace",
        description="Globally traverse single-line/multi-line/attribute text, replace by exact + "
                    "regex/wildcard matching, unify text style/height/color, and fix garbled fonts.",
        lisp=["m06-text-replace.lsp"],
        entry="acb:m06-run",
        mode="modify",
        config_name="text_replace",
    ),
    "m07": Module(
        id="m07",
        name="External reference (Xref) handling",
        description="Batch reload/refresh/modify reference paths, batch bind/detach/unload references, "
                    "and repair broken links.",
        lisp=["m07-xref.lsp"],
        entry="acb:m07-run",
        mode="modify",
        config_name="xref",
    ),
    "m08": Module(
        id="m08",
        name="Drawing data extraction and export",
        description="Read-only extraction of title-frame attributes/drawing number/drawing name/"
                    "discipline entity parameters, count drawings and layouts, and automatically "
                    "generate a drawing index and bill of materials, aggregated and exported to Excel.",
        lisp=["m08-data-extract.lsp"],
        entry="acb:m08-run",
        mode="readonly",
        config_name="extract_fields",
        finalize=extract_excel.finalize,
    ),
    "m09": Module(
        id="m09",
        name="Layout and style cleanup",
        description="Batch-delete redundant layouts/unused views, clean up excess dimensions/linetypes/"
                    "plot styles, remove proxy and invalid entities, and unify global system variables "
                    "(LTScale/PSLTSCALE, etc.).",
        lisp=["m09-layout-style-cleanup.lsp"],
        entry="acb:m09-run",
        mode="modify",
        config_name="cleanup",
    ),
    "m10": Module(
        id="m10",
        name="Compliance checking and automated pipeline",
        description="Wraps a dynamic pipeline of cleanup -> repair -> layer standardization -> "
                    "compliance validation -> export, with each step toggleable, executed in one "
                    "batch run and producing a compliance check report.",
        lisp=[
            "m03-repair-purge.lsp",
            "m04-layer-standardize.lsp",
            "m06-text-replace.lsp",
            "m09-layout-style-cleanup.lsp",
            "m10-compliance-pipeline.lsp",
        ],
        entry="acb:m10-run",
        mode="modify",
        config_name="pipeline",
    ),
}


def get(module_id: str) -> Module:
    if module_id not in MODULES:
        raise KeyError(
            f"Unknown module '{module_id}'; available: {', '.join(MODULES)}"
        )
    return MODULES[module_id]


def list_modules() -> list[Module]:
    return [MODULES[k] for k in sorted(MODULES)]
