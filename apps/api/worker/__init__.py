"""FaultLens GPU worker.

Runs NATIVELY (not in Docker) in the repo's proven PyTorch/CUDA environment so
it has direct, driver-safe GPU access. It consumes inference jobs from Redis and
executes them by calling the project's existing ML core
(`src.preprocessing.predict_faults`) verbatim — no inference logic is
reimplemented here.
"""
