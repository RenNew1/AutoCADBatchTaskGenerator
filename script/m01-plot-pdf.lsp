;;; ==========================================================================
;;; m01-plot-pdf.lsp  —  Batch plot / PDF export
;;;
;;; Iterates all paper-space layouts of a drawing, applies the preset plot style
;;; (CTB/STB), supports monochrome/color switching, and exports PDF silently in
;;; the background; read-only, does not modify the original drawing; preserves the
;;; original directory hierarchy (mirrored by the scheduler).
;;;
;;; Parameters (config/plot_styles.json):
;;;   DEVICE      plot device/PC3, default "DWG To PDF.pc3"
;;;   CTB_COLOR   color plot style table (e.g. "acad.ctb")
;;;   CTB_MONO    monochrome plot style table (e.g. "monochrome.ctb")
;;;   MONO        T=monochrome / nil=color
;;;   PAPER       paper size name (empty=use the layout page setup)
;;;   FIT         T=fit to paper-space extents / nil=use layout scale
;;;   NAME_TAG    title block attribute tag used for naming (e.g. "DrawingNo"); if found, its value names the PDF
;;;   SKIP_MODEL  T=skip model space (default T; this module only handles layouts)
;;;
;;; Note: the prompt sequence of the -PLOT command varies slightly between AutoCAD
;;;       versions; if a version errors out, fine-tune the response sequence based
;;;       on the command echo recorded in /log.
;;; ==========================================================================

(defun acb:m01-plotname (layout / tag val)
  ;; Prefer naming by the title block attribute, otherwise use "drawing-name-layout"
  (setq tag (acb:param 'NAME_TAG nil))
  (setq val nil)
  (if tag (setq val (acb:m01-find-tag (strcase tag))))
  (if (and val (/= val ""))
    val
    (strcat (vl-filename-base (getvar "DWGNAME")) "-" layout)))

;; Find the value of a given attribute tag in the current space (takes the first hit)
(defun acb:m01-find-tag (tag / ss found ename atts hit)
  (setq ss (ssget "_X" (list '(0 . "INSERT") '(66 . 1) (cons 410 (getvar "CTAB")))))
  (setq found nil)
  (foreach ename (acb:ss->list ss)
    (if (null found)
      (progn
        (setq atts (acb:block-attributes ename))
        (if (setq hit (assoc tag atts))
          (setq found (acb:att-value (cdr hit)))))))
  found)

(defun acb:m01-plot-layout (layout / ctb dev pdf outdir mono fit orient area)
  (setq dev  (acb:param-str 'DEVICE "DWG To PDF.pc3"))
  (setq mono (acb:param 'MONO nil))
  (setq ctb  (if mono (acb:param-str 'CTB_MONO "monochrome.ctb")
                      (acb:param-str 'CTB_COLOR "acad.ctb")))
  (setq fit    (acb:param 'FIT T))
  (setq orient (acb:param-str 'ORIENT "_Landscape"))   ; _Landscape / _Portrait
  (setq area   (acb:param-str 'PLOT_AREA "_Extents"))  ; _Extents / _Layout / _Display
  ;; Output directory = parent directory of OUTPUT
  (setq outdir (vl-filename-directory (acb:param-str 'OUTPUT "")))
  (setq pdf (strcat outdir "/" (acb:m01-sanitize (acb:m01-plotname layout)) ".pdf"))
  (acb:log (strcat "Plotting layout " layout " -> " pdf "  style=" ctb))
  ;; Detailed -PLOT configuration response sequence (calibrated against AutoCAD 2027; no shaded-plot prompt)
  (command "_.-PLOT"
           "_Yes"                   ; detailed plot configuration?
           layout                   ; layout name
           dev                      ; output device
           (acb:param-str 'PAPER "") ; paper size (empty=default)
           "_Millimeters"           ; paper units
           orient                   ; orientation
           "_No"                    ; plot upside down?
           area                     ; plot area
           (if fit "_Fit" "1=1")    ; scale
           "_Center"                ; offset (centered)
           "_Yes"                   ; use plot styles?
           ctb                      ; plot style table
           "_Yes"                   ; plot lineweights?
           "_No"                    ; scale lineweights?
           "_No"                    ; plot paper space last?
           "_No"                    ; hide paper space objects?
           pdf                      ; output file name
           "_No"                    ; save to page setup?
           "_Yes"                   ; proceed with plot?
  )
  ;; Verify the PDF was generated (empty/missing file counts as an error)
  (if (and (findfile pdf) (> (acb:m01-filesize pdf) 0))
    (acb:log (strcat "  Success: " pdf))
    (acb:die (strcat "PDF not generated or empty: " pdf))))

(defun acb:m01-filesize (f / h sz)
  (if (setq h (open f "r"))
    (progn (setq sz (vl-file-size f)) (close h) sz)
    0))

(defun acb:m01-sanitize (s)
  ;; Remove illegal file-name characters
  (foreach ch '("\\" "/" ":" "*" "?" "\"" "<" ">" "|")
    (setq s (acb:str-replace s ch "_")))
  s)

(defun acb:m01-body ( / layouts)
  (setvar "FILEDIA" 0)
  (setvar-safe "BACKGROUNDPLOT" 0)
  (setq layouts (acb:layout-names))
  (if (null layouts)
    (acb:log "No layouts, skipping (only paper-space layouts are handled)")
    (foreach lay layouts
      (setvar "CTAB" lay)
      (acb:m01-plot-layout lay)))
  (princ))

;; Safely set a system variable (ignored if the variable does not exist)
(defun setvar-safe (var val)
  (vl-catch-all-apply '(lambda () (setvar var val))))

(defun acb:m01-run () (acb:main 'acb:m01-body))
(princ)
