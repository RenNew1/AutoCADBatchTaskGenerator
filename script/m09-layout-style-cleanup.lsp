;;; ==========================================================================
;;; m09-layout-style-cleanup.lsp  —  Layout and style cleanup
;;;
;;; Batch-deletes redundant/empty layouts, cleans up excess dimension/linetype/plot
;;; styles, unifies global system variables (LTScale/PSLTSCALE, etc.), and slims
;;; down the drawing structure. Preserves in-use styles and valid layout views.
;;;
;;; Parameters (config/cleanup.json):
;;;   DELETE_LAYOUTS       list of layout name wildcards to delete
;;;   DELETE_EMPTY_LAYOUTS T=delete layouts with no entities (default nil)
;;;   PURGE_STYLES         T=purge unused dimension/text/linetype/plot/multiline styles (default T)
;;;   VARS                 system variables to unify {LTSCALE:1.0, PSLTSCALE:1, MSLTSCALE:1, ...}
;;; ==========================================================================

(defun acb:m09-layout-empty (name / ss)
  (setq ss (ssget "_X" (list (cons 410 name))))
  (null ss))

(defun acb:m09-body ( / dellist delempty vars cnt)
  (setq dellist  (acb:param 'DELETE_LAYOUTS nil)
        delempty (acb:param 'DELETE_EMPTY_LAYOUTS nil)
        vars     (acb:param 'VARS nil)
        cnt 0)

  ;; Switch to Model to avoid the block from deleting the current layout
  (vl-catch-all-apply '(lambda () (setvar "CTAB" "Model")))

  ;; Delete layouts by wildcard
  (foreach lay (acb:layout-names)
    (foreach pat dellist
      (if (wcmatch (strcase lay) (strcase pat))
        (progn
          (acb:log (strcat "Delete layout " lay))
          (vl-catch-all-apply '(lambda () (command "_.-LAYOUT" "_Delete" lay)))
          (setq cnt (1+ cnt))))))

  ;; Delete empty layouts
  (if delempty
    (foreach lay (acb:layout-names)
      (if (acb:m09-layout-empty lay)
        (progn
          (acb:log (strcat "Delete empty layout " lay))
          (vl-catch-all-apply '(lambda () (command "_.-LAYOUT" "_Delete" lay)))
          (setq cnt (1+ cnt))))))

  ;; Purge style resources
  (if (acb:param 'PURGE_STYLES T)
    (progn
      (foreach opt '("_Dimstyles" "_STyles" "_LType" "_Plotstyles" "_Mlinestyles" "_Blocks")
        (vl-catch-all-apply
          (list 'lambda '() (list 'command "_.-PURGE" opt "*" "_No"))))
      (vl-catch-all-apply '(lambda () (command "_.-PURGE" "_All" "*" "_No")))))

  ;; Unify system variables
  (foreach pair vars
    (vl-catch-all-apply
      (list 'lambda '() (list 'setvar (vl-symbol-name (car pair)) (cdr pair))))
    (acb:log (strcat "Set variable " (vl-symbol-name (car pair)) "=" (vl-princ-to-string (cdr pair)))))

  (acb:log (strcat "Deleted " (itoa cnt) " layout(s)"))
  (princ))

(defun acb:m09-run () (acb:main 'acb:m09-body))
(princ)
