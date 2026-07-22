;;; ==========================================================================
;;; m04-layer-standardize.lsp  —  Layer standardization
;;;
;;; Batch-maps layer names/colors/lineweights/linetypes according to the
;;; enterprise layer standard (config/layer_standard.json), freezes/locks/turns
;;; off specified layers, and purges empty layers with no objects. Preserves all
;;; layer entities without loss.
;;;
;;; Parameters:
;;;   MAP           mapping table, each element {FROM:wildcard, TO:new name, COLOR:ACI, LINEWEIGHT:mm*100, LINETYPE:name}
;;;   FREEZE        list of layer wildcards to freeze
;;;   LOCK          list of layer wildcards to lock
;;;   OFF           list of layer wildcards to turn off
;;;   LINFILE       linetype definition file (default "acad.lin")
;;;   PURGE_EMPTY   T=purge empty layers (default T)
;;; ==========================================================================

(defun acb:layer-names ( / e names)
  (setq names '() e (tblnext "LAYER" T))
  (while e
    (setq names (cons (cdr (assoc 2 e)) names))
    (setq e (tblnext "LAYER")))
  (reverse names))

(defun acb:m04-apply-props (ly color lw lt linfile)
  (if color
    (vl-catch-all-apply
      '(lambda () (command "_.-LAYER" "_Color"
                           (if (numberp color) (itoa color) color) ly ""))))
  (if lw
    (vl-catch-all-apply
      '(lambda () (command "_.-LAYER" "_LWeight"
                           (if (numberp lw) (rtos lw 2 2) lw) ly ""))))
  (if lt
    (progn
      (vl-catch-all-apply
        '(lambda () (command "_.-LINETYPE" "_Load" lt linfile "")))
      (vl-catch-all-apply
        '(lambda () (command "_.-LAYER" "_LType" lt ly ""))))))

(defun acb:m04-body ( / maps freeze lock off linfile before after to target)
  (setq maps    (acb:param 'MAP nil))
  (setq freeze  (acb:param 'FREEZE nil))
  (setq lock    (acb:param 'LOCK nil))
  (setq off     (acb:param 'OFF nil))
  (setq linfile (acb:param-str 'LINFILE "acad.lin"))
  (setq before  (length (acb:layer-names)))

  ;; Before turning off, switch the current layer to 0 to avoid the "cannot turn off current layer" block
  (vl-catch-all-apply '(lambda () (setvar "CLAYER" "0")))

  ;; Mapping: rename + properties
  (foreach m maps
    (foreach ly (acb:layer-names)
      (if (wcmatch (strcase ly) (strcase (acb:aget 'FROM m)))
        (progn
          (setq to (acb:aget 'TO m) target ly)
          (if (and to (/= (strcase ly) (strcase to)))
            (progn
              (setq target to)
              (acb:log (strcat "Rename layer " ly " -> " to))
              (vl-catch-all-apply
                '(lambda () (command "_.-LAYER" "_Rename" ly to "")))))
          (acb:m04-apply-props target
                               (acb:aget 'COLOR m)
                               (acb:aget 'LINEWEIGHT m)
                               (acb:aget 'LINETYPE m)
                               linfile)))))

  ;; Freeze / lock / turn off (wildcards)
  (foreach pat freeze
    (foreach ly (acb:layer-names)
      (if (wcmatch (strcase ly) (strcase pat))
        (vl-catch-all-apply '(lambda () (command "_.-LAYER" "_Freeze" ly ""))))))
  (foreach pat lock
    (foreach ly (acb:layer-names)
      (if (wcmatch (strcase ly) (strcase pat))
        (vl-catch-all-apply '(lambda () (command "_.-LAYER" "_Lock" ly ""))))))
  (foreach pat off
    (foreach ly (acb:layer-names)
      (if (wcmatch (strcase ly) (strcase pat))
        (vl-catch-all-apply '(lambda () (command "_.-LAYER" "_Off" ly "_Yes" ""))))))

  ;; Purge empty layers
  (if (acb:param 'PURGE_EMPTY T)
    (vl-catch-all-apply '(lambda () (command "_.-PURGE" "_Layers" "*" "_No"))))

  (setq after (length (acb:layer-names)))
  (acb:log (strcat "Layer count " (itoa before) " -> " (itoa after)))
  (princ))

(defun acb:m04-run () (acb:main 'acb:m04-body))
(princ)
