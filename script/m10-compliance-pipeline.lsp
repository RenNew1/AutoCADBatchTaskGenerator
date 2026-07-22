;;; ==========================================================================
;;; m10-compliance-pipeline.lsp  —  Compliance check and automation pipeline
;;;
;;; Wraps a dynamic pipeline: cleanup(m09) -> repair(m03) -> layer standardization(m04)
;;; -> text(m06) -> compliance check -> export. Each step can be toggled via STEPS;
;;; runs the whole batch in one pass and generates a compliance report.
;;; Depends on m03/m04/m06/m09 (loaded together by the scheduler).
;;;
;;; Parameters (config/pipeline.json):
;;;   STEPS  step toggles {CLEANUP:T, REPAIR:T, LAYER:T, TEXT:nil, CHECK:T}
;;;          (all steps run when not configured); parameters needed by the other steps (MAP/RULES/VARS/AUDIT...) are also set in this file.
;;;   CHECK  compliance check items {REQUIRED_LAYERS:[..], INSUNITS:n, FORBID_LAYERS:[..]}
;;; ==========================================================================

(defun acb:m10-on (steps key)
  (if steps (acb:aget key steps) T))

(defun acb:m10-check ( / chk out f present required forbidden missing extra units okp)
  (setq chk (acb:param 'CHECK nil))
  (setq out (acb:param-str 'OUTPUT ""))
  (setq out (strcat (vl-filename-directory out) "/" (vl-filename-base out) ".compliance.txt"))
  (setq present (mapcar 'strcase (acb:layer-names)))
  (setq required (acb:aget 'REQUIRED_LAYERS chk))
  (setq forbidden (acb:aget 'FORBID_LAYERS chk))
  (setq units (acb:aget 'INSUNITS chk))
  (setq missing '() extra '() okp T)

  (foreach r required
    (if (not (member (strcase r) present))
      (progn (setq missing (cons r missing) okp nil))))
  (foreach fb forbidden
    (foreach ly present
      (if (wcmatch ly (strcase fb))
        (progn (setq extra (cons ly extra) okp nil)))))

  (setq f (open out "w"))
  (if f
    (progn
      (write-line (strcat "Drawing: " (getvar "DWGNAME")) f)
      (write-line (strcat "Compliance result: " (if okp "PASS" "FAIL")) f)
      (if (and units (/= (getvar "INSUNITS") units))
        (progn
          (write-line (strcat "Units mismatch: current " (itoa (getvar "INSUNITS"))
                              " expected " (itoa units)) f)
          (setq okp nil)))
      (if missing (write-line (strcat "Missing required layers: " (acb:m10-join missing)) f))
      (if extra   (write-line (strcat "Forbidden layers present: " (acb:m10-join extra)) f))
      (close f)
      (acb:log (strcat "Compliance report: " out "  result=" (if okp "PASS" "FAIL"))))
    (acb:log (strcat "Cannot write compliance report: " out)))
  (princ))

(defun acb:m10-join (lst / s)
  (setq s "")
  (foreach x lst (setq s (if (= s "") x (strcat s ", " x))))
  s)

(defun acb:m10-body ( / steps)
  (setq steps (acb:param 'STEPS nil))
  (if (acb:m10-on steps 'CLEANUP) (progn (acb:log "[Pipeline] Clean up layouts/styles") (acb:m09-body)))
  (if (acb:m10-on steps 'REPAIR)  (progn (acb:log "[Pipeline] Repair/cleanup") (acb:m03-body)))
  (if (acb:m10-on steps 'LAYER)   (progn (acb:log "[Pipeline] Layer standardization") (acb:m04-body)))
  (if (acb:m10-on steps 'TEXT)    (progn (acb:log "[Pipeline] Text unification") (acb:m06-body)))
  (if (acb:m10-on steps 'CHECK)   (progn (acb:log "[Pipeline] Compliance check") (acb:m10-check)))
  (princ))

(defun acb:m10-run () (acb:main 'acb:m10-body))
(princ)
