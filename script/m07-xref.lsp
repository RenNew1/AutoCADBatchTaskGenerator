;;; ==========================================================================
;;; m07-xref.lsp  —  External reference (Xref) batch processing
;;;
;;; Batch reload/refresh, change reference paths, bind/detach/unload references,
;;; and repair broken links. Preserves all reference underlays, only fixing anomalies.
;;;
;;; Parameters (config/xref.json):
;;;   ACTION       reload | bind | detach | unload | path (default reload)
;;;   NAME_FILTER  reference name wildcard (default "*")
;;;   PATH_MAP     relocation table (used when ACTION=path), each element {NAME:wildcard, NEWPATH:new path}
;;; ==========================================================================

(defun acb:xref-list ( / e result flags)
  (setq result '() e (tblnext "BLOCK" T))
  (while e
    (setq flags (cdr (assoc 70 e)))
    (if (and flags (= 4 (logand 4 flags)))          ; bit 4 = external reference block
      (setq result (cons (cons (cdr (assoc 2 e)) (cdr (assoc 1 e))) result)))
    (setq e (tblnext "BLOCK")))
  (reverse result))

(defun acb:m07-do (action name)
  (cond
    ((= action "RELOAD") (vl-catch-all-apply '(lambda () (command "_.-XREF" "_Reload" name))))
    ((= action "UNLOAD") (vl-catch-all-apply '(lambda () (command "_.-XREF" "_Unload" name))))
    ((= action "DETACH") (vl-catch-all-apply '(lambda () (command "_.-XREF" "_Detach" name))))
    ((= action "BIND")   (vl-catch-all-apply '(lambda () (command "_.-XREF" "_Bind" name))))))

(defun acb:m07-body ( / action filt xrefs pathmap cnt)
  (setq action  (strcase (acb:param-str 'ACTION "reload"))
        filt    (acb:param-str 'NAME_FILTER "*")
        pathmap (acb:param 'PATH_MAP nil)
        xrefs   (acb:xref-list)
        cnt 0)
  (if (null xrefs)
    (progn (acb:log "This drawing has no external references, skipping") (princ))
    (progn
      (if (= action "PATH")
        (foreach x xrefs
          (foreach pm pathmap
            (if (wcmatch (strcase (car x)) (strcase (acb:aget 'NAME pm)))
              (progn
                (acb:log (strcat "Relocate reference " (car x) " -> " (acb:aget 'NEWPATH pm)))
                (vl-catch-all-apply
                  '(lambda () (command "_.-XREF" "_Path" (car x) (acb:aget 'NEWPATH pm))))
                (setq cnt (1+ cnt))))))
        (progn
          (if (not (member action '("RELOAD" "UNLOAD" "DETACH" "BIND")))
            (acb:die (strcat "Unknown ACTION: " action)))
          (foreach x xrefs
            (if (wcmatch (strcase (car x)) (strcase filt))
              (progn
                (acb:log (strcat action " reference " (car x)))
                (acb:m07-do action (car x))
                (setq cnt (1+ cnt)))))))
      (acb:log (strcat "Processed " (itoa cnt) " reference(s)"))))
  (princ))

(defun acb:m07-run () (acb:main 'acb:m07-body))
(princ)
