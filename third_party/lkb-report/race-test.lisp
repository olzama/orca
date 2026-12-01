(lkb::read-script-file-aux "ERG_DIR/lkb/script")
;; with the fix: (load "patch-1-dec-2026.lsp")
(setf lkb::*show-parse-p* nil)
;; what the parse-summary window does after each parse: build the full tree of every reading, in another thread,
;; while the main thread goes on to the next sentence
(let ((errors 0) (threads nil))
  (dotimes (i 30)
    (lkb::do-parse-tty "Where can i find your palmtops?")
    (let ((edges (copy-list lkb::*parse-record*)))
      (push (sb-thread:make-thread
             (lambda ()
               (handler-case (dolist (e edges) (lkb::make-new-parse-tree e))
                 (error (c) (incf errors) (format t "~%=== THREAD ERROR: ~a~%" c))))) threads)))
  (mapc #'sb-thread:join-thread threads)
  (format t "~%=== DONE: ~a thread errors in 30 rounds~%" errors))
