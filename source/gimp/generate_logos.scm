;; ============================================================================
;; Scaffold Global Health — Reproducible Logo Suite Generator (GIMP 2.10)
;; ============================================================================
;;
;; Generates a single unified editable GIMP master (logo.xcf) containing all 6
;; toggleable sub-versions with native editable text layers, plus transparent
;; PNG and multi-resolution ICO exports:
;;
;;   - logo.xcf                 (2400x1500, 300 DPI — master with 6 groups)
;;   - logo-horizontal.png      (2400x960,  300 DPI — #1 Horizontal Light)
;;   - brackets.png             (1024x1024, 300 DPI — #2 Brackets Mark)
;;   - favicon.png              (512x512,   72 DPI  — #3a Brackets Favicon PNG)
;;   - favicon.ico              (48/32/16,  RGBA    — #3b Brackets Favicon ICO)
;;   - logo-horizontal-dark.png (2400x960,  300 DPI — #4 Horizontal Dark)
;;   - logo-stacked.png         (1500x1500, 300 DPI — #5 Stacked Light)
;;   - logo-stacked-dark.png    (1500x1500, 300 DPI — #6 Stacked Dark)
;;
;; Required installed fonts (registered in GIMP):
;;   - "Ubuntu"
;;   - "Track"
;;   - "ViennaWorkshopW00-Regular"
;;
;; Direct GIMP console usage:
;;   gimp-console -i \
;;     -b '(begin (load "generate_logos.scm") (generate-logo-suite "./"))' \
;;     -b '(gimp-quit 0)'
;;
;; Or run the companion wrapper:
;;   ./generate_logos.sh [optional_output_dir]
;; ============================================================================

;; ----------------------------------------------------------------------------
;; Configuration / Brand Design Tokens
;; ----------------------------------------------------------------------------

;; Colors (R G B)
(define COL-RED   '(255 0 0))       ;; #FF0000 — brackets
(define COL-BLACK '(0 0 0))         ;; #000000 — SCAFFOLD (light mode)
(define COL-GREY  '(118 113 113))   ;; #767171 — GLOBAL HEALTH (light mode)
(define COL-WHITE '(255 255 255))   ;; #FFFFFF — dark-mode text & white preview BG
(define COL-DARK  '(17 17 17))      ;; #111111 — dark preview BG

;; GIMP registered font names
(define FONT-BRACKETS "Ubuntu")
(define FONT-TRACK    "Track")
(define FONT-VIENNA   "ViennaWorkshopW00-Regular")

;; Master .xcf canvas & print resolution
(define MASTER-W   2400)
(define MASTER-H   1500)
(define PRINT-DPI  300.0)

;; Horizontal logo typography (exact 19 : 22 : 12 ratio for Track / Vienna / Subtitle)
(define SZ-HORIZ-BRACKETS   576)
(define SZ-HORIZ-TRACK-LG   272)
(define SZ-HORIZ-VIENNA     315)
(define SZ-HORIZ-TRACK-SM   172)
(define HORIZ-GAP-A-F       16)
(define HORIZ-GAP-F-O       18)
(define HORIZ-GAP-L-D       20)
(define HORIZ-BR-GAP-RATIO  0.22)   ;; horizontal gap from ']' to SCAFFOLD (fraction of bracket height)
(define LINE-GAP-RATIO      0.35)   ;; vertical gap from SCAFFOLD to GLOBAL HEALTH (fraction of cap height)

;; Stacked logo typography (840px brackets align '[' over C and ']' over L in SCAFFOLD)
(define SZ-STACKED-BRACKETS 840)
(define SZ-STACKED-TRACK-LG 168)
(define SZ-STACKED-VIENNA   194)
(define SZ-STACKED-TRACK-SM 106)
(define STACKED-GAP-A-F     10)
(define STACKED-GAP-F-O     11)
(define STACKED-GAP-L-D     13)
(define STACKED-ICON-GAP    64)     ;; vertical gap from brackets bottom to SCAFFOLD top

;; Standalone brackets & favicon sizing
(define SZ-BRACKETS-MARK    720)
(define SZ-BRACKETS-FAVICON 760)
(define FAVICON-FILL-RATIO  0.86)   ;; brackets fill ~86% of square favicon height

;; Export canvas sizes (px)
(define OUT-HORIZ-W   2400)
(define OUT-HORIZ-H    960)
(define OUT-STACKED-W 1500)
(define OUT-STACKED-H 1500)
(define OUT-MARK-SZ   1024)
(define OUT-FAV-PNG    512)

;; ----------------------------------------------------------------------------
;; Utility Helpers
;; ----------------------------------------------------------------------------

(define (ensure-trailing-slash dir)
  (let ((len (string-length dir)))
    (if (and (> len 0) (char=? (string-ref dir (- len 1)) #\/))
        dir
        (string-append dir "/"))))

(define (get-layer-ink-bounds img layer)
  (gimp-image-select-item img CHANNEL-OP-REPLACE layer)
  (let ((b (gimp-selection-bounds img)))
    (gimp-selection-none img)
    (if (= (car b) 0)
        (begin
          (gimp-message (string-append "WARNING: empty selection for " (car (gimp-item-get-name layer))))
          (list 0 0 0 0))
        (list (cadr b) (caddr b) (cadddr b) (car (cddddr b))))))

(define (make-text-layer img parent name text font size-px color)
  (let ((layer (car (gimp-text-layer-new img text font size-px PIXELS))))
    (gimp-item-set-name layer name)
    (gimp-image-insert-layer img layer parent 0)
    (gimp-text-layer-set-color layer color)
    (gimp-text-layer-set-antialias layer TRUE)
    (gimp-text-layer-set-hint-style layer TEXT-HINT-STYLE-NONE)
    (gimp-text-layer-set-kerning layer TRUE)
    ;; Keep initial placement well inside positive canvas coordinates so selection bounds never clip
    (gimp-layer-set-offsets layer 100 100)
    layer))

(define (shift-layer layer dx dy)
  (let ((off (gimp-drawable-offsets layer)))
    (gimp-layer-set-offsets layer (+ (car off) dx) (+ (cadr off) dy))))

(define (place-layer-by-ink img layer target-ink-x target-ink-y)
  (let* ((b (get-layer-ink-bounds img layer))
         (dx (- target-ink-x (car b)))
         (dy (- target-ink-y (cadr b))))
    (shift-layer layer dx dy)))

(define (place-layer-by-ink-bottom img layer target-ink-x target-ink-bottom)
  (let* ((b (get-layer-ink-bounds img layer))
         (dx (- target-ink-x (car b)))
         (dy (- target-ink-bottom (cadddr b))))
    (shift-layer layer dx dy)))

(define (isolate-top-level-by-name img target-name)
  (let* ((layers (cadr (gimp-image-get-layers img)))
         (n (vector-length layers)))
    (let loop ((i 0))
      (when (< i n)
        (let* ((it (vector-ref layers i))
               (nm (car (gimp-item-get-name it))))
          (gimp-item-set-visible it (if (string=? nm target-name) TRUE FALSE)))
        (loop (+ i 1))))))

;; ----------------------------------------------------------------------------
;; Variant Group Builders
;; ----------------------------------------------------------------------------

;; Builds the 4 baseline-aligned editable text layers for "Scaffold" inside a sub-group.
;; Returns (list scaf-grp l-sca l-ff l-ol l-d x1 y1 x2 y2).
(define (build-scaffold-subgroup img parent-grp tag text-color anchor-x y-bot-flat
                                 sz-tr sz-vi g-af g-fo g-ld)
  (let* ((scaf-grp (car (gimp-layer-group-new img))))
    (gimp-item-set-name scaf-grp (string-append "Scaffold (" tag ")"))
    (gimp-image-insert-layer img scaf-grp parent-grp 0)
    (let* (
           (l-sca (make-text-layer img scaf-grp (string-append "Sca - " tag) "Sca" FONT-TRACK  sz-tr text-color))
           (l-ff  (make-text-layer img scaf-grp (string-append "ff - " tag)  "ff"  FONT-VIENNA sz-vi text-color))
           (l-ol  (make-text-layer img scaf-grp (string-append "ol - " tag)  "ol"  FONT-TRACK  sz-tr text-color))
           (l-d   (make-text-layer img scaf-grp (string-append "d - " tag)   "d"   FONT-VIENNA sz-vi text-color))
           (b-sca (get-layer-ink-bounds img l-sca))
           (b-ff  (get-layer-ink-bounds img l-ff))
           (b-ol  (get-layer-ink-bounds img l-ol))
           (sca-w (- (caddr b-sca) (car b-sca)))
           (ff-w  (- (caddr b-ff)  (car b-ff)))
           (ol-w  (- (caddr b-ol)  (car b-ol)))
           (x-sca anchor-x)
           (x-ff  (+ x-sca sca-w g-af))
           (x-ol  (+ x-ff  ff-w  g-fo))
           (x-d   (+ x-ol  ol-w  g-ld))
           ;; Track's curved glyphs ('S', 'c', 'o') have ~2px optical bottom overshoot below flat baseline
           (y-bot-track (+ y-bot-flat 2))
          )
      (place-layer-by-ink-bottom img l-sca x-sca y-bot-track)
      (place-layer-by-ink-bottom img l-ff  x-ff  y-bot-flat)
      (place-layer-by-ink-bottom img l-ol  x-ol  y-bot-track)
      (place-layer-by-ink-bottom img l-d   x-d   y-bot-flat)
      (let* ((pb-sca (get-layer-ink-bounds img l-sca))
             (pb-ff  (get-layer-ink-bounds img l-ff))
             (pb-ol  (get-layer-ink-bounds img l-ol))
             (pb-d   (get-layer-ink-bounds img l-d))
             (x1 (min (car pb-sca) (car pb-ff) (car pb-ol) (car pb-d)))
             (y1 (min (cadr pb-sca) (cadr pb-ff) (cadr pb-ol) (cadr pb-d)))
             (x2 (max (caddr pb-sca) (caddr pb-ff) (caddr pb-ol) (caddr pb-d)))
             (y2 (max (cadddr pb-sca) (cadddr pb-ff) (cadddr pb-ol) (cadddr pb-d))))
        (list scaf-grp l-sca l-ff l-ol l-d x1 y1 x2 y2)))))

;; Builds a Horizontal Light or Dark group, optically centering [ ] vertically against the text block.
(define (build-horizontal-group img group-name tag canvas-w canvas-h scaf-color gh-color)
  (let* ((grp (car (gimp-layer-group-new img))))
    (gimp-item-set-name grp group-name)
    (gimp-image-insert-layer img grp 0 0)
    (let* (
           (l-gh (make-text-layer img grp (string-append "Global Health (" tag ")") "Global Health" FONT-TRACK SZ-HORIZ-TRACK-SM gh-color))
           (l-br (make-text-layer img grp (string-append "Brackets [ ] (" tag ")")  "[ ]"           FONT-BRACKETS SZ-HORIZ-BRACKETS COL-RED))
           (b-br (get-layer-ink-bounds img l-br))
           (br-w (- (caddr b-br) (car b-br)))
           (br-h (- (cadddr b-br) (cadr b-br)))
           (br-x1 200)
           (br-gap (inexact->exact (round (* HORIZ-BR-GAP-RATIO br-h))))
           (txt-x1 (+ br-x1 br-w br-gap))
           (scaf-info (build-scaffold-subgroup img grp tag scaf-color txt-x1 550
                                               SZ-HORIZ-TRACK-LG SZ-HORIZ-VIENNA
                                               HORIZ-GAP-A-F HORIZ-GAP-F-O HORIZ-GAP-L-D))
           (l-sca   (list-ref scaf-info 1))
           (l-ff    (list-ref scaf-info 2))
           (l-ol    (list-ref scaf-info 3))
           (l-d     (list-ref scaf-info 4))
           (scaf-x1 (list-ref scaf-info 5))
           (scaf-y1 (list-ref scaf-info 6))
           (scaf-x2 (list-ref scaf-info 7))
           (scaf-y2 (list-ref scaf-info 8))
           (scaf-h  (- scaf-y2 scaf-y1))
           (line-gap (inexact->exact (round (* LINE-GAP-RATIO scaf-h))))
          )
      (gimp-image-reorder-item img l-br grp 0)
      (place-layer-by-ink img l-gh scaf-x1 (+ scaf-y2 line-gap))
      (let* (
             (pb-gh (get-layer-ink-bounds img l-gh))
             (txt-y1 scaf-y1)
             (txt-y2 (cadddr pb-gh))
             (txt-x2 (max scaf-x2 (caddr pb-gh)))
             (txt-mid-y (/ (+ txt-y1 txt-y2) 2.0))
             (br-y1 (inexact->exact (round (- txt-mid-y (/ br-h 2.0)))))
            )
        (place-layer-by-ink img l-br br-x1 br-y1)
        (let* (
               (pb-br  (get-layer-ink-bounds img l-br))
               (all-x1 (min (car pb-br) scaf-x1 (car pb-gh)))
               (all-y1 (min (cadr pb-br) txt-y1))
               (all-x2 (max (caddr pb-br) txt-x2))
               (all-y2 (max (cadddr pb-br) txt-y2))
               (dx (inexact->exact (round (- (/ canvas-w 2.0) (/ (+ all-x1 all-x2) 2.0)))))
               (dy (inexact->exact (round (- (/ canvas-h 2.0) (/ (+ all-y1 all-y2) 2.0)))))
              )
          (for-each (lambda (ly) (shift-layer ly dx dy)) (list l-br l-sca l-ff l-ol l-d l-gh))))
      grp)))

;; Builds a Stacked Light or Dark group with [ ] aligned over C and L in SCAFFOLD.
(define (build-stacked-group img group-name tag canvas-w canvas-h scaf-color gh-color)
  (let* ((grp (car (gimp-layer-group-new img))))
    (gimp-item-set-name grp group-name)
    (gimp-image-insert-layer img grp 0 0)
    (let* (
           (l-gh (make-text-layer img grp (string-append "Global Health (" tag ")") "Global Health" FONT-TRACK SZ-STACKED-TRACK-SM gh-color))
           (l-br (make-text-layer img grp (string-append "Brackets [ ] (" tag ")")  "[ ]"           FONT-BRACKETS SZ-STACKED-BRACKETS COL-RED))
           (b-br (get-layer-ink-bounds img l-br))
           (b-gh (get-layer-ink-bounds img l-gh))
           (br-w (- (caddr b-br) (car b-br)))
           (gh-w (- (caddr b-gh) (car b-gh)))
           (cx (/ canvas-w 2.0))
           (br-x1 (inexact->exact (round (- cx (/ br-w 2.0)))))
           (br-y1 120)
          )
      (place-layer-by-ink img l-br br-x1 br-y1)
      (let* (
             (pb-br (get-layer-ink-bounds img l-br))
             (br-y2 (cadddr pb-br))
             (scaf-info (build-scaffold-subgroup img grp tag scaf-color 400 (+ br-y2 260)
                                                 SZ-STACKED-TRACK-LG SZ-STACKED-VIENNA
                                                 STACKED-GAP-A-F STACKED-GAP-F-O STACKED-GAP-L-D))
             (l-sca   (list-ref scaf-info 1))
             (l-ff    (list-ref scaf-info 2))
             (l-ol    (list-ref scaf-info 3))
             (l-d     (list-ref scaf-info 4))
             (scaf-x1 (list-ref scaf-info 5))
             (scaf-y1 (list-ref scaf-info 6))
             (scaf-x2 (list-ref scaf-info 7))
             (scaf-y2 (list-ref scaf-info 8))
             (scaf-h  (- scaf-y2 scaf-y1))
             (scaf-dx (inexact->exact (round (- cx (/ (+ scaf-x1 scaf-x2) 2.0)))))
             (scaf-dy (- (+ br-y2 STACKED-ICON-GAP) scaf-y1))
            )
        (gimp-image-reorder-item img l-br grp 0)
        (for-each (lambda (ly) (shift-layer ly scaf-dx scaf-dy)) (list l-sca l-ff l-ol l-d))
        (let* (
               (new-scaf-x1 (+ scaf-x1 scaf-dx))
               (new-scaf-x2 (+ scaf-x2 scaf-dx))
               (new-scaf-y2 (+ scaf-y2 scaf-dy))
               (line-gap (inexact->exact (round (* LINE-GAP-RATIO scaf-h))))
               (gh-x1 (inexact->exact (round (- cx (/ gh-w 2.0)))))
               (gh-y1 (+ new-scaf-y2 line-gap))
              )
          (place-layer-by-ink img l-gh gh-x1 gh-y1)
          (let* (
                 (pb-gh  (get-layer-ink-bounds img l-gh))
                 (all-x1 (min (car pb-br) new-scaf-x1 (car pb-gh)))
                 (all-y1 (cadr pb-br))
                 (all-x2 (max (caddr pb-br) new-scaf-x2 (caddr pb-gh)))
                 (all-y2 (cadddr pb-gh))
                 (dx (inexact->exact (round (- (/ canvas-w 2.0) (/ (+ all-x1 all-x2) 2.0)))))
                 (dy (inexact->exact (round (- (/ canvas-h 2.0) (/ (+ all-y1 all-y2) 2.0)))))
                )
            (for-each (lambda (ly) (shift-layer ly dx dy)) (list l-br l-sca l-ff l-ol l-d l-gh)))))
      grp)))

;; Builds a standalone centered Brackets group (used for Brackets Mark & Brackets Favicon).
(define (build-brackets-group img group-name tag canvas-w canvas-h font-size)
  (let* ((grp (car (gimp-layer-group-new img))))
    (gimp-item-set-name grp group-name)
    (gimp-image-insert-layer img grp 0 0)
    (let* (
           (l-br (make-text-layer img grp (string-append "Brackets [ ] (" tag ")") "[ ]" FONT-BRACKETS font-size COL-RED))
           (b-br (get-layer-ink-bounds img l-br))
           (br-w (- (caddr b-br) (car b-br)))
           (br-h (- (cadddr b-br) (cadr b-br)))
           (tx (inexact->exact (round (- (/ canvas-w 2.0) (/ br-w 2.0)))))
           (ty (inexact->exact (round (- (/ canvas-h 2.0) (/ br-h 2.0)))))
          )
      (place-layer-by-ink img l-br tx ty)
      grp)))

;; ----------------------------------------------------------------------------
;; Exporters
;; ----------------------------------------------------------------------------

;; Exports one variant group to a transparent RGBA PNG centered on (out-w x out-h).
(define (export-group-png master-img group-name out-path out-w out-h dpi)
  (let ((dup (car (gimp-image-duplicate master-img))))
    (isolate-top-level-by-name dup group-name)
    (let* ((merged (car (gimp-image-merge-visible-layers dup CLIP-TO-IMAGE)))
           (b (get-layer-ink-bounds dup merged))
           (ix1 (car b)) (iy1 (cadr b)) (ix2 (caddr b)) (iy2 (cadddr b))
           (dx (inexact->exact (round (- (/ out-w 2.0) (/ (+ ix1 ix2) 2.0)))))
           (dy (inexact->exact (round (- (/ out-h 2.0) (/ (+ iy1 iy2) 2.0))))))
      (gimp-image-set-resolution dup dpi dpi)
      (gimp-image-resize dup out-w out-h 0 0)
      (shift-layer merged dx dy)
      (gimp-layer-resize-to-image-size merged)
      (file-png-save RUN-NONINTERACTIVE dup merged out-path out-path 0 9 1 1 1 1 1))
    (gimp-image-delete dup)
    (gimp-message (string-append "Exported " out-path))))

;; Exports favicon.png (512x512) and multi-resolution favicon.ico (48, 32, 16).
(define (export-favicon master-img group-name png-path ico-path)
  (let ((dup (car (gimp-image-duplicate master-img))))
    (isolate-top-level-by-name dup group-name)
    (let* ((merged (car (gimp-image-merge-visible-layers dup CLIP-TO-IMAGE)))
           (b (get-layer-ink-bounds dup merged))
           (ix1 (car b)) (iy1 (cadr b)) (ix2 (caddr b)) (iy2 (cadddr b))
           (ink-w (- ix2 ix1))
           (ink-h (- iy2 iy1))
           (sq (inexact->exact (round (/ (max ink-w ink-h) FAVICON-FILL-RATIO))))
           (off (gimp-drawable-offsets merged))
           (ox (car off)) (oy (cadr off))
           (dx (inexact->exact (round (- (/ sq 2.0) (/ (+ ix1 ix2) 2.0)))))
           (dy (inexact->exact (round (- (/ sq 2.0) (/ (+ iy1 iy2) 2.0)))))
           ;; Copy merged layer into a clean single-layer square image
           (sq-img (car (gimp-image-new sq sq RGB)))
           (sq-lyr (car (gimp-layer-new-from-drawable merged sq-img))))
      (gimp-image-set-resolution sq-img 72.0 72.0)
      (gimp-image-insert-layer sq-img sq-lyr 0 0)
      (gimp-layer-set-offsets sq-lyr (+ ox dx) (+ oy dy))
      (gimp-layer-resize-to-image-size sq-lyr)

      ;; 1. Export favicon.png (512x512)
      (let ((png-dup (car (gimp-image-duplicate sq-img))))
        (gimp-context-set-interpolation INTERPOLATION-NOHALO)
        (gimp-image-scale png-dup OUT-FAV-PNG OUT-FAV-PNG)
        (let ((lyr (vector-ref (cadr (gimp-image-get-layers png-dup)) 0)))
          (file-png-save RUN-NONINTERACTIVE png-dup lyr png-path png-path 0 9 1 1 1 1 1))
        (gimp-image-delete png-dup)
        (gimp-message (string-append "Exported " png-path)))

      ;; 2. Export multi-size favicon.ico (48x48, 32x32, 16x16)
      (let* ((ico-img (car (gimp-image-new 48 48 RGB))))
        (gimp-context-set-interpolation INTERPOLATION-NOHALO)
        (for-each
          (lambda (sz)
            (let ((tmp (car (gimp-image-duplicate sq-img))))
              (gimp-image-scale tmp sz sz)
              (let* ((src-lyr (vector-ref (cadr (gimp-image-get-layers tmp)) 0))
                     (copied (car (gimp-layer-new-from-drawable src-lyr ico-img))))
                (gimp-item-set-name copied (string-append "favicon-" (number->string sz) "x" (number->string sz)))
                (gimp-image-insert-layer ico-img copied 0 0)
                (gimp-layer-set-offsets copied 0 0))
              (gimp-image-delete tmp)))
          '(16 32 48))
        (let ((top-lyr (vector-ref (cadr (gimp-image-get-layers ico-img)) 0)))
          (file-ico-save RUN-NONINTERACTIVE ico-img top-lyr ico-path ico-path))
        (gimp-image-delete ico-img)
        (gimp-message (string-append "Exported " ico-path)))

      (gimp-image-delete sq-img))
    (gimp-image-delete dup)))

;; ----------------------------------------------------------------------------
;; Main Entry Point
;; ----------------------------------------------------------------------------

(define (generate-logo-suite out-dir)
  (let* (
         (dir (ensure-trailing-slash out-dir))
         (img (car (gimp-image-new MASTER-W MASTER-H RGB)))
         (bg-dark  (car (gimp-layer-new img MASTER-W MASTER-H RGBA-IMAGE "Preview BG - Dark"  100 LAYER-MODE-NORMAL)))
         (bg-white (car (gimp-layer-new img MASTER-W MASTER-H RGBA-IMAGE "Preview BG - White" 100 LAYER-MODE-NORMAL)))
        )
    (gimp-image-set-resolution img PRINT-DPI PRINT-DPI)

    ;; Hidden preview background layers at the bottom of the master stack
    (gimp-image-insert-layer img bg-dark 0 0)
    (gimp-context-set-background COL-DARK)
    (gimp-drawable-fill bg-dark FILL-BACKGROUND)
    (gimp-item-set-visible bg-dark FALSE)

    (gimp-image-insert-layer img bg-white 0 0)
    (gimp-context-set-background COL-WHITE)
    (gimp-drawable-fill bg-white FILL-BACKGROUND)
    (gimp-item-set-visible bg-white FALSE)

    ;; Build groups 6 -> 1 so top-to-bottom stack order in GIMP is 1, 2, 3, 4, 5, 6
    (let* (
           (g6 (build-stacked-group    img "6 - Stacked Dark"     "Stacked Dark"     MASTER-W MASTER-H COL-WHITE COL-WHITE))
           (g5 (build-stacked-group    img "5 - Stacked Light"    "Stacked Light"    MASTER-W MASTER-H COL-BLACK COL-GREY))
           (g4 (build-horizontal-group img "4 - Horizontal Dark"  "Horizontal Dark"  MASTER-W MASTER-H COL-WHITE COL-WHITE))
           (g3 (build-brackets-group   img "3 - Brackets Favicon" "Favicon"          MASTER-W MASTER-H SZ-BRACKETS-FAVICON))
           (g2 (build-brackets-group   img "2 - Brackets Mark"    "Mark"             MASTER-W MASTER-H SZ-BRACKETS-MARK))
           (g1 (build-horizontal-group img "1 - Horizontal Light" "Horizontal Light" MASTER-W MASTER-H COL-BLACK COL-GREY))
          )
      ;; Default master visibility: only "1 - Horizontal Light" visible
      (isolate-top-level-by-name img "1 - Horizontal Light")

      ;; Save master XCF
      (let ((xcf-path (string-append dir "logo.xcf")))
        (gimp-xcf-save 0 img g1 xcf-path xcf-path)
        (gimp-message (string-append "Saved master " xcf-path)))

      ;; Export all variants
      (export-group-png img "1 - Horizontal Light" (string-append dir "logo-horizontal.png")      OUT-HORIZ-W   OUT-HORIZ-H   PRINT-DPI)
      (export-group-png img "2 - Brackets Mark"    (string-append dir "brackets.png")             OUT-MARK-SZ   OUT-MARK-SZ   PRINT-DPI)
      (export-favicon   img "3 - Brackets Favicon" (string-append dir "favicon.png") (string-append dir "favicon.ico"))
      (export-group-png img "4 - Horizontal Dark"  (string-append dir "logo-horizontal-dark.png") OUT-HORIZ-W   OUT-HORIZ-H   PRINT-DPI)
      (export-group-png img "5 - Stacked Light"    (string-append dir "logo-stacked.png")         OUT-STACKED-W OUT-STACKED-H PRINT-DPI)
      (export-group-png img "6 - Stacked Dark"     (string-append dir "logo-stacked-dark.png")    OUT-STACKED-W OUT-STACKED-H PRINT-DPI)
    )

    (gimp-image-delete img)
    (gimp-message "Logo suite generation complete.")))
