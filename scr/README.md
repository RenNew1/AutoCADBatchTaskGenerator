# /scr — Low-level SCR command templates

This directory holds **base SCR command templates** that serve as low-level helper command references.

The per-file `.scr` scripts actually executed at runtime are generated automatically by the orchestrator (`acbatch.scriptgen`) and written to `log/.run/<module>/`. Their structure is:

```scr
(setvar "CMDECHO" 0)
(setvar "FILEDIA" 0)
(setq *acb-logfile* "…/log/lisp/mNN/xxx.log")
(load "…/script/acb-common.lsp")
(load "…/script/mNN-xxx.lsp")
(setq *acb-params* '((SOURCE . "…") (OUTPUT . "…") …))
(acb:mNN-run)
```

The templates in this directory are only for manual troubleshooting, standalone debugging, or reuse in pure-SCR scenarios. Lightweight standardization tasks (single-step commands) can use these SCR files directly, without LISP.
