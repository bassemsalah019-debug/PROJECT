"""Service layer: business logic and orchestration.

Services coordinate repositories, the job queue, and storage. Routers call
services; services never import FastAPI. This keeps the domain logic testable in
isolation and framework-agnostic.
"""
