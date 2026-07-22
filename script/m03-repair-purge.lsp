;;; ==========================================================================
;;; m03-repair-purge.lsp  —  Batch drawing repair and cleanup
;;;
;;; AUDIT to fix errors -> PURGE to fully clean up redundant style resources /
;;; empty layers / invalid entities -> (optional) bind Xrefs -> clean up proxies
;;; and orphan blocks -> reduce file size.
;;; Does not delete any layer that has entities or references, nor any style
;;; resource in use.
;;;
;;; Parameters (config/repair.json):
;;;   AUDIT        T=run AUDIT repair (default T)
;;;   PURGE_ALL    T=PURGE full cleanup (default T)
;;;   PURGE_ROUNDS number of repeated cleanup rounds (cleans nested dependencies, default 3)
;;;   PURGE_REGAPPS T=purge registered application IDs (default T)
;;;   BIND_XREFS   T=batch bind external references (default nil)
;;; ==========================================================================

(defun acb:m03-purge-once ()
  ;; -PURGE All, name *, no per-item confirmation
  (vl-catch-all-apply '(lambda () (command "_.-PURGE" "_All" "*" "_No")))
  ;; Zero-length geometry / empty text objects (a separate option in some versions)
  (vl-catch-all-apply '(lambda () (command "_.-PURGE" "_Zero" "*" "_No")))
  (vl-catch-all-apply '(lambda () (command "_.-PURGE" "_Empty" "*" "_No"))))

(defun acb:m03-body ( / rounds i)
  (if (acb:param 'AUDIT T)
    (progn
      (acb:log "Running AUDIT repair")
      (command "_.AUDIT" "_Yes")))

  (if (acb:param 'BIND_XREFS nil)
    (progn
      (acb:log "Batch binding external references")
      (vl-catch-all-apply '(lambda () (command "_.-XREF" "_Bind" "*")))))

  (if (acb:param 'PURGE_ALL T)
    (progn
      (setq rounds (atoi (acb:param-str 'PURGE_ROUNDS "3")) i 0)
      (if (<= rounds 0) (setq rounds 1))
      (acb:log (strcat "PURGE full cleanup x" (itoa rounds)))
      (while (< i rounds)
        (acb:m03-purge-once)
        (setq i (1+ i)))))

  (if (acb:param 'PURGE_REGAPPS T)
    (vl-catch-all-apply '(lambda () (command "_.-PURGE" "_Regapps" "*" "_No"))))

  (princ))

(defun acb:m03-run () (acb:main 'acb:m03-body))
(princ)
