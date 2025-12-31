from enum import Enum


class RatingChangeReason(str, Enum):
    QUALITY_ACCEPTED = "QUALITY_ACCEPTED"
    QUALITY_NEUTRAL = "QUALITY_NEUTRAL"
    QUALITY_PENALTY = "QUALITY_PENALTY"
