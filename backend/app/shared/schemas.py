from pydantic import BaseModel, ConfigDict


class APISchema(BaseModel):
    """Base for every request/response schema. `from_attributes` lets a schema read a model."""

    model_config = ConfigDict(from_attributes=True)
