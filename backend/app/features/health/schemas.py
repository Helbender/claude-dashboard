from typing import Literal

from app.shared.schemas import APISchema


class Health(APISchema):
    status: Literal["ok"]
