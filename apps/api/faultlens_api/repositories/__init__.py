"""Repository layer: the only place that talks to the database.

Repositories expose intention-revealing methods (e.g. `create_job`,
`get_inspection`) over SQLAlchemy sessions, so services and routers never write
raw queries. Populated in M2.
"""
