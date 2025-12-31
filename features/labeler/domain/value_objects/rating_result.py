from pydantic import BaseModel


class RatingResult(BaseModel):
    new_rating: int
    delta: int
    reason: str
