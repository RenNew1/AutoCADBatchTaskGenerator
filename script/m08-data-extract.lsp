;;; ==========================================================================
;;; m08-data-extract.lsp  —  Drawing data extraction/export (read-only)
;;;
;;; Read-only traversal: extracts title block attributes/drawing no/drawing name
;;; and other drawing-level info, counts layouts and each entity type, and exports
;;; per-row detail from detail blocks (bill of materials/doors&windows/equipment
;;; tables). Never modifies the original drawing.
;;; Each drawing outputs one <drawing>.acbdata (tab-separated), aggregated into
;;; Excel by Python.
;;;
;;; Parameters (config/extract_fields.json):
;;;   META_TAGS      list of drawing-level attribute tags (e.g. ["DrawingNo" "DrawingName" "Scale"])
;;;   COUNT_ENTITIES entity types to count (e.g. ["INSERT" "LINE" "LWPOLYLINE"])
;;;   DETAIL_BLOCK   detail block name wildcard (e.g. "*door*"); empty means no detail export
;;;   DETAIL_TAGS    list of attribute tags to record from detail blocks
;;; ==========================================================================

(defun acb:m08-clean (s)
  (if (= (type s) 'STR)
    (progn
      (setq s (acb:str-replace s "\t" " "))
      (setq s (acb:str-replace s "\n" " "))
      (setq s (acb:str-replace s "\r" " "))
      s)
    (vl-princ-to-string s)))

;; Find the first value of a given attribute tag across the whole drawing
(defun acb:m08-find-tag (tag / ss res ename atts hit v)
  (setq res "" ss (ssget "_X" '((0 . "INSERT") (66 . 1))))
  (foreach ename (acb:ss->list ss)
    (if (= res "")
      (progn
        (setq atts (acb:block-attributes ename))
        (if (setq hit (assoc (strcase tag) atts))
          (progn
            (setq v (acb:att-value (cdr hit)))
            (if v (setq res v)))))))
  res)

(defun acb:m08-count (etype / ss)
  (setq ss (ssget "_X" (list (cons 0 etype))))
  (if ss (sslength ss) 0))

(defun acb:m08-body ( / metatags counts dblock dtags out f meta line
                       tag et tg ename bname atts row hit)
  (setq metatags (acb:param 'META_TAGS nil)
        counts   (acb:param 'COUNT_ENTITIES nil)
        dblock   (acb:param-str 'DETAIL_BLOCK "")
        dtags    (acb:param 'DETAIL_TAGS nil)
        out      (acb:param-str 'OUTPUT ""))
  (setq out (strcat (vl-filename-directory out) "/" (vl-filename-base out) ".acbdata"))

  (setq f (open out "w"))
  (if (null f) (acb:die (strcat "Cannot write data file: " out)))

  ;; --- #META line ---
  (setq meta (strcat "#META\tFile=" (acb:m08-clean (vl-filename-base (getvar "DWGNAME")))
                     "\tLayouts=" (itoa (length (acb:layout-names)))))
  (foreach tag metatags
    (setq meta (strcat meta "\t" (acb:m08-clean tag) "=" (acb:m08-clean (acb:m08-find-tag tag)))))
  (foreach et counts
    (setq meta (strcat meta "\t" (acb:m08-clean et) "_count=" (itoa (acb:m08-count et)))))
  (write-line meta f)

  ;; --- Detail: #HEAD + #ROW ---
  (if (and (/= dblock "") dtags)
    (progn
      (setq line "#HEAD")
      (foreach tg dtags (setq line (strcat line "\t" (acb:m08-clean tg))))
      (write-line line f)
      (foreach ename (acb:ss->list (ssget "_X" '((0 . "INSERT") (66 . 1))))
        (setq bname (acb:block-name ename))
        (if (and bname (wcmatch (strcase bname) (strcase dblock)))
          (progn
            (setq atts (acb:block-attributes ename) row "#ROW")
            (foreach tg dtags
              (setq hit (assoc (strcase tg) atts))
              (setq row (strcat row "\t"
                                (if hit (acb:m08-clean (acb:att-value (cdr hit))) ""))))
            (write-line row f))))))

  (close f)
  (acb:log (strcat "Data exported: " out))
  (princ))

(defun acb:m08-run () (acb:main 'acb:m08-body))
(princ)
