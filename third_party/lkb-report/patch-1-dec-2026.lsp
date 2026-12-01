;;; 1-Dec-2026
;;; move with-parser-lock from display-parse-tree down to make-new-parse-tree - latter
;;; is correct place since it's often called from a new thread

(in-package :lkb)

(defun display-parse-tree (edge display-in-chart-p
                           &key input symbol title counter)
  #-:lui (declare (ignore input))
  (when (and edge display-in-chart-p)
    (display-edge-in-chart edge))
  (let ((symbol (or symbol (and edge (make-new-parse-tree edge))))
        (edge (or edge (and symbol (get symbol 'edge-record))))
        (title (or title 
                   (and edge (format nil "Edge ~A ~A"
                               (edge-id edge)
                               (if (g-edge-p edge) "G" "P"))))))
    (when symbol
      #+:lui
      (if (lui-status-p :tree)
          (lui-show-parses (list edge) input)
          (draw-new-parse-tree symbol title nil counter))
      #-:lui
      (draw-new-parse-tree symbol title nil counter))))

(defun make-new-parse-tree (edge &optional (level 1) labelp)
  (with-parser-lock ()
    (let ((s (car (make-new-parse-tree-1 edge level))))
      (with-unification-context ()
        (copy-full-fs (rebuild-full-fs s)))
      (when labelp (label-parse-tree s))
      s)))
