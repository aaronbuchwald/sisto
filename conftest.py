"""Root conftest: anchors pytest at the repo root so tests can import ``evals``.

The ``sisto`` package is installed (src-layout), but ``evals`` is a source-local
package; this file puts the repo root on ``sys.path`` during collection.
"""
