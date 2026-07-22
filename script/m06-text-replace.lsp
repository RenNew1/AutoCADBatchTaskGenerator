;;; ==========================================================================
;;; m06-text-replace.lsp  —  Text find/replace and style unification
;;;
;;; Globally iterates single-line (TEXT) / multi-line (MTEXT) / attribute (ATTRIB)
;;; text and finds/replaces per rules; can unify text style/height/color (used to
;;; fix garbled text and normalize formatting). Can be limited to model/paper space.
;;;
;;; Parameters (config/text_replace.json):
;;;   RULES  list of replacement rules, each {FIND:.., REPLACE:.., MATCH:"substr"|"exact"|"wild"}
;;;   STYLE  unified text style name (may be empty)
;;;   HEIGHT unified text height (may be empty, >0)
;;;   COLOR  unified color ACI (may be empty)
;;;   SPACE  space to act on "all"|"model"|"paper" (default all)
;;; ==========================================================================

(defun acb:m06-in-scope (elist scope / sp)
  (setq sp (cdr (assoc 410 elist)))            ; "Model" or layout name
  (cond ((= scope "model") (= sp "Model"))
        ((= scope "paper") (/= sp "Model"))
        (T T)))

;; Apply all rules to a single string, return the new string (may be unchanged)
(defun acb:m06-apply (str rules / f r match)
  (foreach rule rules
    (setq f (acb:aget 'FIND rule)
          r (acb:aget 'REPLACE rule)
          match (strcase (cond ((acb:aget 'MATCH rule)) (T "substr"))))
    (cond
      ((= match "EXACT")  (if (= str f) (setq str r)))
      ((= match "WILD")   (if (wcmatch str f) (setq str r)))
      (T                  (setq str (acb:str-replace str f r)))))
  str)

;; Unify style(7)/height(40)/color(62) -- pure DXF entmod, no COM needed
(defun acb:m06-unify (ename style height color)
  (if (and style (/= style ""))
    (vl-catch-all-apply 'acb:ent-set (list ename 7 style)))
  (if (and height (numberp height) (> height 0))
    (vl-catch-all-apply 'acb:ent-set (list ename 40 height)))
  (if (and color (numberp color) (> color 0))    ; 0 = do not modify color
    (vl-catch-all-apply 'acb:ent-set (list ename 62 color))))

;; ename may be TEXT/MTEXT or ATTRIB -- text content is always in group code 1
(defun acb:m06-handle (ename rules style height color / old new)
  (setq old (acb:ent-str ename 1))
  (if (= (type old) 'STR)
    (progn
      (setq new (acb:m06-apply old rules))
      (if (/= new old)
        (progn
          (vl-catch-all-apply 'acb:ent-set (list ename 1 new))
          (setq *acb-m06-cnt* (1+ *acb-m06-cnt*))))))
  (acb:m06-unify ename style height color))

(defun acb:m06-body ( / rules style height color scope ss ename elist atts pair)
  (setq rules  (acb:param 'RULES nil)
        style  (acb:param-str 'STYLE "")
        height (acb:param 'HEIGHT nil)
        color  (acb:param 'COLOR nil)
        scope  (strcase (acb:param-str 'SPACE "all"))
        *acb-m06-cnt* 0)
  (setq scope (cond ((= scope "MODEL") "model") ((= scope "PAPER") "paper") (T "all")))

  ;; TEXT + MTEXT
  (setq ss (ssget "_X" '((-4 . "<OR") (0 . "TEXT") (0 . "MTEXT") (-4 . "OR>"))))
  (foreach ename (acb:ss->list ss)
    (setq elist (entget ename))
    (if (acb:m06-in-scope elist scope)
      (acb:m06-handle ename rules style height color)))

  ;; Attribute text (iterate attributed blocks)
  (setq ss (ssget "_X" '((0 . "INSERT") (66 . 1))))
  (foreach ename (acb:ss->list ss)
    (setq elist (entget ename))
    (if (acb:m06-in-scope elist scope)
      (progn
        (setq atts (acb:block-attributes ename))
        (foreach pair atts
          (acb:m06-handle (cdr pair) rules style height color)))))

  (acb:log (strcat "Replaced text at " (itoa *acb-m06-cnt*) " location(s)"))
  (princ))

(defun acb:m06-run () (acb:main 'acb:m06-body))
(princ)
