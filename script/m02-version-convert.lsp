;;; ==========================================================================
;;; m02-version-convert.lsp  —  Batch DWG version conversion
;;;
;;; Uses SAVEAS as the underlying command to save drawings as a target lower DWG
;;; version, or convert between DWG and DXF. The source file is untouched (saved
;;; to output), preserving all entities/attributes/reference info without data loss.
;;;
;;; Parameters (config/version_convert.json):
;;;   TARGET_VERSION  target version keyword: 2000/2004/2007/2010/2013/2018 (default 2018)
;;;   TO_DXF          T=convert to DXF / nil=convert to DWG
;;;   DXF_PRECISION   DXF decimal precision (default 16)
;;;
;;; Note: the SAVEAS format keyword/response sequence varies slightly by version;
;;;       if it errors out, fine-tune based on the /log echo.
;;; ==========================================================================

(defun acb:m02-body ( / ver todxf out prec)
  (setq ver   (acb:param-str 'TARGET_VERSION "2018"))
  (setq todxf (acb:param 'TO_DXF nil))
  (setq prec  (acb:param-str 'DXF_PRECISION "16"))
  (setq out   (acb:param-str 'OUTPUT ""))
  (setvar "FILEDIA" 0)

  (if todxf
    (progn
      (setq out (strcat (vl-filename-directory out) "/" (vl-filename-base out) ".dxf"))
      (acb:log (strcat "Convert to DXF (" ver ") -> " out))
      ;; SAVEAS -> DXF -> version -> precision -> file name
      (command "_.SAVEAS" "_DXF" ver prec out))
    (progn
      (acb:log (strcat "Convert to DWG " ver " -> " out))
      ;; SAVEAS -> version keyword -> file name
      (command "_.SAVEAS" ver out)))

  (if (findfile out)
    (acb:log (strcat "Save-as succeeded: " out))
    (acb:die "Output file not found after save-as"))
  (princ))

(defun acb:m02-run () (acb:main 'acb:m02-body))
(princ)
