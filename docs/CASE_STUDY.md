# Case study: from customer needs to a verified batch framework

This document tells the **project story**. [DEVELOPMENT.md](../DEVELOPMENT.md) tells you **how to rebuild it**.

## 1. Problem

Engineering firms need to process **hundreds or thousands of DWGs** for delivery, standards
compliance, archiving, and reporting. Interactive CAD is too slow; classic COM/GUI automation pops
windows, breaks on headless servers, and is fragile across versions.

**Non-functional requirements** (treated as hard constraints):

1. Headless, silent execution (no CAD window).
2. One bad file must not stop the batch.
3. Traceable logs and reports per run.
4. Originals preserved; automatic backup.
5. Resume, concurrency, configurable parameters.
6. Modules usable alone or chained.

## 2. Technology choice (fixed)

| Option | Why not / why yes |
|--------|-------------------|
| Full AutoCAD + COM | No reliable headless COM in accoreconsole; rejected early. |
| Pure SCR | Too weak for layout iteration, attributes, compliance logic. |
| **accoreconsole + AutoLISP** | Supported headless path; full drawing API via DXF; SCR only bootstraps loads. |
| Python orchestrator | Walk trees, generate scripts, process pool, Excel, GUI with stdlib tkinter. |

This split became a **non-negotiable** architecture decision (see DEVELOPMENT §2).

## 3. Delivery phases (mapped to git history)

| Phase | Outcome |
|-------|---------|
| Skeleton | 10 modules, directory layout, Python orchestrator, LISP stubs wired through `acb:main`. |
| Real-machine hardening | AutoCAD **2027** accoreconsole: encoding, SECURELOAD, no COM, layout enumeration, `-PLOT` prompts. |
| GUI | tkinter; **per-run folder pickers** (not hard-coded paths). |
| English codebase + i18n | Comments/logs in English; GUI **en / zh / ja / ko**. |
| Spec consolidation | `DEVELOPMENT.md` as single rebuild spec; operator `HELP.md`. |
| Documentation pass | `docs/` tree, tests without CAD, CI, packaging notes (this effort). |

## 4. Critical discoveries (lessons for other CAD automation)

Each item was found by **running real accoreconsole**, not by reading docs alone.

### 4.1 SECURELOAD and “File load canceled”

**Symptom:** LISP never runs; console shows load canceled.  
**Cause:** Untrusted path + headless = auto-deny interactive trust.  
**Fix:** First line of every generated script: `(setvar "SECURELOAD" 0)`.  
**Lesson:** Headless changes security UX; bootstrap SCR must set policy explicitly.

### 4.2 UTF-16LE stdout

**Symptom:** `ACB-STATUS OK` never matches; all files “failed”.  
**Cause:** accoreconsole on Windows emits UTF-16LE bytes.  
**Fix:** Decode captured stdout/stderr as UTF-16LE when null-heavy (`acbatch/accore.py`).  
**Lesson:** Treat subprocess output as **bytes first**; never assume UTF-8 for CAD tools.

### 4.3 No COM / ActiveX

**Symptom:** `(vlax-get-acad-object)` is nil.  
**Fix:** Pure DXF: `entget`/`entmod`, layout dictionary `ACAD_LAYOUT`, `tblnext`.  
**Lesson:** AccoreConsole is not “AutoCAD minus the window”; object model is unavailable.

### 4.4 Hangs on trailing prompts

**Symptom:** Process never exits after script ends.  
**Fix:** `stdin=subprocess.DEVNULL` so EOF answers stray prompts.  
**Lesson:** Always close the input pipe for batch CAD children.

### 4.5 Version-specific command dialogs

**Symptom:** `-PLOT` or `SAVEAS` stalls or wrong output on another year release.  
**Fix:** m01 calibrated on **2027**; echo captured under `log/lisp/m01/`.  
**Lesson:** Encode dialog answer sequences per tested version; document drift in TROUBLESHOOTING.

### 4.6 Chinese domain data vs English code

Layer names, attribute tags, and Excel columns stay **Chinese** to match real drawings.
Operator strings and code comments are **English**; GUI uses a `TR` table for four languages.  
**Lesson:** Separate *i18n of UI* from *domain locale of CAD content*.

## 5. Verification status (honest scope)

**End-to-end on AutoCAD 2027 accoreconsole:** m01, m03, m04, m08, m10 (includes m09/m06 logic in pipeline).

**Same machinery, not fully field-tested on diverse drawings:** m02 (`SAVEAS` prompts), m05 (Excel +
attributes), m06/m07 on production xref/attribute schemas.

Acceptance criteria for any fork are listed in DEVELOPMENT §15.

## 6. What we would do differently next time

1. Extract `parse_acb_status` and `datum()` **unit tests on day one** (now in `tests/`).
2. Keep a **tiny golden DWG** licensed for CI-free manual regression (customer DWGs stay private).
3. Record **prompt transcripts** per AutoCAD year when calibrating m01/m02.
4. Publish **requirements summary** alongside code (see [requirements/SPEC_SUMMARY.md](requirements/SPEC_SUMMARY.md)).

## 7. Using this repo as a teaching example

Suggested reading order for a new team:

1. [requirements/SPEC_SUMMARY.md](requirements/SPEC_SUMMARY.md) — what “done” means.
2. [ARCHITECTURE.md](ARCHITECTURE.md) — boxes and arrows.
3. [DEVELOPMENT.md](../DEVELOPMENT.md) — implementable detail.
4. [CASE_STUDY.md](CASE_STUDY.md) (this file) — pitfalls.
5. [ADDING_A_MODULE.md](ADDING_A_MODULE.md) — practice extension.
6. [TESTING.md](TESTING.md) — prove changes safely.