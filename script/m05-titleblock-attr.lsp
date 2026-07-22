;;; ==========================================================================
;;; m05-titleblock-attr.lsp  —  Batch title block attribute editing
;;;
;;; Precisely matches title block attribute tags (project name/drawing no/revision/
;;; designer/reviewer/date, etc.) and batch-fills them. The data rows matched
;;; against Excel by Python are injected via FIELDS (see titleblock_data.py).
;;; Only changes the matched attributes; leaves the rest of the drawing untouched.
;;;
;;; Parameters:
;;;   FIELDS          fields to fill: ((tag value) ...)  string pairs
;;;   BLOCK_FILTER    title block name wildcard (default "*", i.e. all attributed blocks)
;;;   BLANK_OVERWRITE T=overwrite even with blank values / nil=skip blank values (default nil)
;;; ==========================================================================

(defun acb:m05-fieldval (tag fields / res)
  (setq res nil)
  (foreach p fields
    (if (and (null res) (= (strcase (car p)) (strcase tag)))
      (setq res (cadr p))))
  res)

(defun acb:m05-body ( / fields blkflt blank ss count ename bname atts pair att tag val)
  (setq fields (acb:param 'FIELDS nil))
  (setq blkflt (acb:param-str 'BLOCK_FILTER "*"))
  (setq blank  (acb:param 'BLANK_OVERWRITE nil))
  (setq count 0)
  (if (null fields) (acb:die "No fields to fill (FIELDS is empty)"))

  (setq ss (ssget "_X" '((0 . "INSERT") (66 . 1))))
  (foreach ename (acb:ss->list ss)
    (setq bname (acb:block-name ename))
    (if (and bname (wcmatch (strcase bname) (strcase blkflt)))
      (progn
        (setq atts (acb:block-attributes ename))
        (foreach pair atts
          (setq tag (car pair) att (cdr pair))
          (setq val (acb:m05-fieldval tag fields))
          (if (and val (or blank (/= val "")))
            (progn
              (vl-catch-all-apply 'acb:att-put (list att val))
              (setq count (1+ count))))))))
  (acb:log (strcat "Filled title block attributes at " (itoa count) " location(s)"))
  (if (= count 0) (acb:log "Warning: no target attributes matched"))
  (princ))

(defun acb:m05-run () (acb:main 'acb:m05-body))
(princ)
