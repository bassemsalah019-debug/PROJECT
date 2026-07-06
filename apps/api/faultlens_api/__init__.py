"""FaultLens API — async inference service for 3D seismic fault detection.

This package is a thin, production-grade web layer over the project's proven ML
core (`src/`). It never reimplements inference; the GPU worker imports
`src.preprocessing.predict_faults` and calls it unmodified.
"""

__version__ = "0.1.0"
