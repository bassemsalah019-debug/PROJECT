"""Pydantic DTOs for request/response payloads (the API contract).

Kept separate from SQLAlchemy models (added in M2): schemas describe the wire
format, models describe the database. Mapping between them lives in services/.
"""
