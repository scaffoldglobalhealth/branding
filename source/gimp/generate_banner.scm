;; ============================================================================
;; Scaffold Global Health — Reproducible Banner Generator (GIMP 2.10)
;; ============================================================================
;;
;; Assembles pre-generated 3600x1200 vector SVG layers (from
;; generate_banner_layers.py) into an editable GIMP master (banner.xcf) with
;; clean toggleable layer groups, imported vector paths, and an optional
;; hidden Scaffold Global Health center logo (native editable text layers),
;; then exports four 300 DPI production PNGs:
;;
;;   - banner.xcf             (3600x1200, 300 DPI — editable master)
;;   - banner-light.png       (3600x1200, 300 DPI — #E8E7E7 light-gray bg)
;;   - banner-white.png       (3600x1200, 300 DPI — #FFFFFF white bg)
;;   - banner-dark.png        (3600x1200, 300 DPI — #111111 dark bg)
;;   - banner-transparent.png (3600x1200, 300 DPI — transparent RGBA)
;;
;; Run via the companion wrapper:
;;   ./generate_banner.sh [optional_output_dir]
;; ============================================================================

;; ----------------------------------------------------------------------------
;; Design Tokens
;; ----------------------------------------------------------------------------

(define BANNER-W   3600)
(define BANNER-H   1200)
(define PRINT-DPI  300.0)

;; Backgrounds (R G B)
(define COL-BG-LIGHT '(232 231 231))  ;; #E8E7E7 — subtle light gray (reference)
(define COL-BG-WHITE '(255 255 255))  ;; #FFFFFF — pure white
(define COL-BG-DARK  '(17 17 17))     ;; #111111 — dark theme

;; Brand logo colors (matching generate_logos.scm)
(define COL-RED   '(255 0 0))         ;; #FF0000 — brackets
(define COL-BLACK '(0 0 0))           ;; #000000 — SCAFFOLD (light mode)
(define COL-GREY  '(118 113 113))     ;; #767171 — GLOBAL HEALTH (light mode)
(define COL-WHITE '(255 255 255))     ;; #FFFFFF — dark mode text

;; GIMP registered font names (matching generate_logos.scm)
(define FONT-BRACKETS "Ubuntu")
(define FONT-TRACK    "Track")
(define FONT-VIENNA   "ViennaWorkshopW00-Regular")

;; Optional center logo typography (0.38x of horizontal logo; 19:22:12 ratio)
(define SZ-LOGO-BRACKETS  219)
(define SZ-LOGO-TRACK-LG  103)
(define SZ-LOGO-VIENNA    120)
(define SZ-LOGO-TRACK-SM   65)
(define LOGO-GAP-A-F        6)
(define LOGO-GAP-F-O        7)
(define LOGO-GAP-L-D        8)
(define LOGO-BR-GAP-RATIO 0.22)
(define LOGO-LINE-RATIO   0.35)

;; Layer opacities (0.0 - 100.0)
(define OPAC-LEFT-FRONT-NODES 100.0)
(define OPAC-LEFT-FRONT-EDGES 100.0)
(define OPAC-LEFT-BACK-NODES   34.0)
(define OPAC-LEFT-BACK-EDGES   34.0)
(define OPAC-LEFT-RIM          55.0)
(define OPAC-RIGHT-DOTS       100.0)
(define OPAC-RIGHT-GRATICULE   48.0)
(define OPAC-RIGHT-RIM         65.0)
(define OPAC-DARK-EXPORT       52.0)  ;; calibrated dark-mode contrast over #111111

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

(define (make-solid-layer img parent name color visible)
  (let ((layer (car (gimp-layer-new img BANNER-W BANNER-H RGBA-IMAGE name 100.0 LAYER-MODE-NORMAL))))
    (gimp-image-insert-layer img layer parent 0)
    (gimp-context-set-background color)
    (gimp-drawable-fill layer FILL-BACKGROUND)
    (gimp-item-set-visible layer visible)
    layer))

;; Rasterize a 3600x1200 SVG cleanly via file-svg-load and insert into parent group.
(define (import-svg-layer img parent svg-path layer-name opacity)
  (let* ((svg-img (car (file-svg-load RUN-NONINTERACTIVE svg-path svg-path PRINT-DPI BANNER-W BANNER-H 0)))
         (src-lyr (vector-ref (cadr (gimp-image-get-layers svg-img)) 0))
         (dst-lyr (car (gimp-layer-new-from-drawable src-lyr img))))
    (gimp-item-set-name dst-lyr layer-name)
    (gimp-image-insert-layer img dst-lyr parent 0)
    (gimp-layer-set-offsets dst-lyr 0 0)
    (gimp-layer-resize-to-image-size dst-lyr)
    (gimp-layer-set-opacity dst-lyr opacity)
    (gimp-image-delete svg-img)
    dst-lyr))

;; Import an SVG as a named GIMP Path (Vectors object) in the master XCF.
(define (import-svg-vector-path img svg-path vec-name)
  (let* ((res (gimp-vectors-import-from-file img svg-path TRUE FALSE))
         (num (car res))
         (vecs (cadr res)))
    (when (> num 0)
      (gimp-item-set-name (vector-ref vecs 0) vec-name))))

;; Find an item anywhere in the image layer hierarchy by exact name.
(define (find-item-by-name-in-vec vec target-name)
  (let ((n (vector-length vec)))
    (let loop ((i 0))
      (if (>= i n)
          #f
          (let* ((it (vector-ref vec i))
                 (nm (car (gimp-item-get-name it))))
            (if (string=? nm target-name)
                it
                (let ((found (if (= (car (gimp-item-is-group it)) TRUE)
                                 (find-item-by-name-in-vec (cadr (gimp-item-get-children it)) target-name)
                                 #f)))
                  (if found found (loop (+ i 1))))))))))

(define (find-layer-by-name img target-name)
  (find-item-by-name-in-vec (cadr (gimp-image-get-layers img)) target-name))

;; ----------------------------------------------------------------------------
;; Optional Center Logo Builder (Editable GIMP Text Layers)
;; ----------------------------------------------------------------------------

(define (build-center-logo-variant img parent-grp group-name tag scaf-color gh-color visible)
  (let* ((grp (car (gimp-layer-group-new img))))
    (gimp-item-set-name grp group-name)
    (gimp-image-insert-layer img grp parent-grp 0)
    (let* (
           (l-gh (make-text-layer img grp (string-append "Global Health (" tag ")") "Global Health" FONT-TRACK    SZ-LOGO-TRACK-SM gh-color))
           (l-br (make-text-layer img grp (string-append "Brackets [ ] (" tag ")")  "[ ]"           FONT-BRACKETS SZ-LOGO-BRACKETS COL-RED))
           (b-br (get-layer-ink-bounds img l-br))
           (br-w (- (caddr b-br) (car b-br)))
           (br-h (- (cadddr b-br) (cadr b-br)))
           (br-x1 300)
           (br-gap (inexact->exact (round (* LOGO-BR-GAP-RATIO br-h))))
           (txt-x1 (+ br-x1 br-w br-gap))
           (scaf-grp (car (gimp-layer-group-new img)))
          )
      (gimp-item-set-name scaf-grp (string-append "Scaffold (" tag ")"))
      (gimp-image-insert-layer img scaf-grp grp 0)
      (let* (
             (l-sca (make-text-layer img scaf-grp (string-append "Sca - " tag) "Sca" FONT-TRACK  SZ-LOGO-TRACK-LG scaf-color))
             (l-ff  (make-text-layer img scaf-grp (string-append "ff - " tag)  "ff"  FONT-VIENNA SZ-LOGO-VIENNA   scaf-color))
             (l-ol  (make-text-layer img scaf-grp (string-append "ol - " tag)  "ol"  FONT-TRACK  SZ-LOGO-TRACK-LG scaf-color))
             (l-d   (make-text-layer img scaf-grp (string-append "d - " tag)   "d"   FONT-VIENNA SZ-LOGO-VIENNA   scaf-color))
             (b-sca (get-layer-ink-bounds img l-sca))
             (b-ff  (get-layer-ink-bounds img l-ff))
             (b-ol  (get-layer-ink-bounds img l-ol))
             (sca-w (- (caddr b-sca) (car b-sca)))
             (ff-w  (- (caddr b-ff)  (car b-ff)))
             (ol-w  (- (caddr b-ol)  (car b-ol)))
             (x-sca txt-x1)
             (x-ff  (+ x-sca sca-w LOGO-GAP-A-F))
             (x-ol  (+ x-ff  ff-w  LOGO-GAP-F-O))
             (x-d   (+ x-ol  ol-w  LOGO-GAP-L-D))
             (y-bot-flat 450)
             (y-bot-track (+ y-bot-flat 1))
            )
        (place-layer-by-ink-bottom img l-sca x-sca y-bot-track)
        (place-layer-by-ink-bottom img l-ff  x-ff  y-bot-flat)
        (place-layer-by-ink-bottom img l-ol  x-ol  y-bot-track)
        (place-layer-by-ink-bottom img l-d   x-d   y-bot-flat)
        (let* (
               (pb-sca  (get-layer-ink-bounds img l-sca))
               (pb-ff   (get-layer-ink-bounds img l-ff))
               (pb-ol   (get-layer-ink-bounds img l-ol))
               (pb-d    (get-layer-ink-bounds img l-d))
               (scaf-x1 (min (car pb-sca) (car pb-ff) (car pb-ol) (car pb-d)))
               (scaf-y1 (min (cadr pb-sca) (cadr pb-ff) (cadr pb-ol) (cadr pb-d)))
               (scaf-x2 (max (caddr pb-sca) (caddr pb-ff) (caddr pb-ol) (caddr pb-d)))
               (scaf-y2 (max (cadddr pb-sca) (cadddr pb-ff) (cadddr pb-ol) (cadddr pb-d)))
               (scaf-h  (- scaf-y2 scaf-y1))
               (line-gap (inexact->exact (round (* LOGO-LINE-RATIO scaf-h))))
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
                   (dx (inexact->exact (round (- (/ BANNER-W 2.0) (/ (+ all-x1 all-x2) 2.0)))))
                   (dy (inexact->exact (round (- (/ BANNER-H 2.0) (/ (+ all-y1 all-y2) 2.0)))))
                  )
              (for-each (lambda (ly) (shift-layer ly dx dy)) (list l-br l-sca l-ff l-ol l-d l-gh)))))))
    (gimp-item-set-visible grp visible)
    grp))

;; ----------------------------------------------------------------------------
;; Exporter Helper
;; ----------------------------------------------------------------------------

(define (export-banner-variant master-img out-path bg-name globes-opacity)
  (let ((dup (car (gimp-image-duplicate master-img))))
    (let ((grp-bgs    (find-layer-by-name dup "Backgrounds"))
          (bg-light   (find-layer-by-name dup "BG - Light Gray (#E8E7E7)"))
          (bg-white   (find-layer-by-name dup "BG - White (#FFFFFF)"))
          (bg-dark    (find-layer-by-name dup "BG - Dark (#111111)"))
          (grp-globes (find-layer-by-name dup "Globes Artwork"))
          (grp-logo   (find-layer-by-name dup "Optional Center Logo (Hidden)")))
      (gimp-item-set-visible grp-logo FALSE)
      (gimp-item-set-visible grp-globes TRUE)
      (gimp-layer-set-opacity grp-globes globes-opacity)

      (if (string=? bg-name "TRANSPARENT")
          (gimp-item-set-visible grp-bgs FALSE)
          (begin
            (gimp-item-set-visible grp-bgs TRUE)
            (gimp-item-set-visible bg-light (if (string=? bg-name "LIGHT") TRUE FALSE))
            (gimp-item-set-visible bg-white (if (string=? bg-name "WHITE") TRUE FALSE))
            (gimp-item-set-visible bg-dark  (if (string=? bg-name "DARK")  TRUE FALSE))))

      (let ((merged (car (gimp-image-merge-visible-layers dup CLIP-TO-IMAGE))))
        (gimp-layer-resize-to-image-size merged)
        (gimp-image-set-resolution dup PRINT-DPI PRINT-DPI)
        (file-png-save RUN-NONINTERACTIVE dup merged out-path out-path 0 9 1 1 1 1 1)))
    (gimp-image-delete dup)
    (gimp-message (string-append "Exported " out-path))))

;; ----------------------------------------------------------------------------
;; Main Entry Point
;; ----------------------------------------------------------------------------

(define (generate-banner svg-dir out-dir)
  (let* (
         (sdir (ensure-trailing-slash svg-dir))
         (odir (ensure-trailing-slash out-dir))
         (img  (car (gimp-image-new BANNER-W BANNER-H RGB)))
        )
    (gimp-image-set-resolution img PRINT-DPI PRINT-DPI)

    ;; 1. Backgrounds group (bottom of layer stack)
    (let ((grp-bgs (car (gimp-layer-group-new img))))
      (gimp-item-set-name grp-bgs "Backgrounds")
      (gimp-image-insert-layer img grp-bgs 0 0)
      ;; Insert bottom -> top so Light Gray sits at top of Backgrounds
      (make-solid-layer img grp-bgs "BG - Dark (#111111)"       COL-BG-DARK  FALSE)
      (make-solid-layer img grp-bgs "BG - White (#FFFFFF)"      COL-BG-WHITE FALSE)
      (make-solid-layer img grp-bgs "BG - Light Gray (#E8E7E7)" COL-BG-LIGHT TRUE))

    ;; 2. Globes Artwork group (middle of stack)
    (let* ((grp-globes (car (gimp-layer-group-new img)))
           (grp-right  (car (gimp-layer-group-new img)))
           (grp-left   (car (gimp-layer-group-new img))))
      (gimp-item-set-name grp-globes "Globes Artwork")
      (gimp-image-insert-layer img grp-globes 0 0)

      ;; Right Globe - Dotted Land
      (gimp-item-set-name grp-right "Right Globe - Dotted Land")
      (gimp-image-insert-layer img grp-right grp-globes 0)
      ;; Bottom -> top: Rim, Graticule, Land Dots on top
      (import-svg-layer img grp-right (string-append sdir "right_rim.svg")       "Right - Outer Rim" OPAC-RIGHT-RIM)
      (import-svg-layer img grp-right (string-append sdir "right_graticule.svg") "Right - Graticule" OPAC-RIGHT-GRATICULE)
      (import-svg-layer img grp-right (string-append sdir "right_dots.svg")      "Right - Land Dots" OPAC-RIGHT-DOTS)

      ;; Left Globe - Network
      (gimp-item-set-name grp-left "Left Globe - Network")
      (gimp-image-insert-layer img grp-left grp-globes 0)
      ;; Bottom -> top: Rim, Back Edges, Back Nodes, Front Edges, Front Nodes
      (import-svg-layer img grp-left (string-append sdir "left_rim.svg")         "Left - Outer Rim"   OPAC-LEFT-RIM)
      (import-svg-layer img grp-left (string-append sdir "left_back_edges.svg")  "Left - Back Edges"  OPAC-LEFT-BACK-EDGES)
      (import-svg-layer img grp-left (string-append sdir "left_back_nodes.svg")  "Left - Back Nodes"  OPAC-LEFT-BACK-NODES)
      (import-svg-layer img grp-left (string-append sdir "left_front_edges.svg") "Left - Front Edges" OPAC-LEFT-FRONT-EDGES)
      (import-svg-layer img grp-left (string-append sdir "left_front_nodes.svg") "Left - Front Nodes" OPAC-LEFT-FRONT-NODES))

    ;; 3. Optional Center Logo group (top of stack, hidden by default)
    (let ((grp-logo (car (gimp-layer-group-new img))))
      (gimp-item-set-name grp-logo "Optional Center Logo (Hidden)")
      (gimp-image-insert-layer img grp-logo 0 0)
      (build-center-logo-variant img grp-logo "Center Logo - Dark"  "Dark"  COL-WHITE COL-WHITE FALSE)
      (build-center-logo-variant img grp-logo "Center Logo - Light" "Light" COL-BLACK COL-GREY  TRUE)
      (gimp-item-set-visible grp-logo FALSE))

    ;; 4. Embed clean structural vector paths into GIMP's Paths dock
    (import-svg-vector-path img (string-append sdir "right_rim.svg")        "Right Globe - Outer Rim")
    (import-svg-vector-path img (string-append sdir "right_graticule.svg")  "Right Globe - Graticule")
    (import-svg-vector-path img (string-append sdir "left_rim.svg")         "Left Globe - Outer Rim")
    (import-svg-vector-path img (string-append sdir "left_back_edges.svg")  "Left Globe - Back Edges")
    (import-svg-vector-path img (string-append sdir "left_front_edges.svg") "Left Globe - Front Edges")

    ;; 5. Save master XCF
    (let ((xcf-path (string-append odir "banner.xcf"))
          (top-item (vector-ref (cadr (gimp-image-get-layers img)) 0)))
      (gimp-xcf-save 0 img top-item xcf-path xcf-path)
      (gimp-message (string-append "Saved master " xcf-path)))

    ;; 6. Export all 4 banner PNG variants
    (export-banner-variant img (string-append odir "banner-light.png")       "LIGHT"       100.0)
    (export-banner-variant img (string-append odir "banner-white.png")       "WHITE"       100.0)
    (export-banner-variant img (string-append odir "banner-dark.png")        "DARK"        OPAC-DARK-EXPORT)
    (export-banner-variant img (string-append odir "banner-transparent.png") "TRANSPARENT" 100.0)

    (gimp-image-delete img)
    (gimp-message "Banner generation complete.")))
