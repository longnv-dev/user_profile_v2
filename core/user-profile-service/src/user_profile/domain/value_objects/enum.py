from enum import Enum

class ProfileStatus(str, Enum):
    ACTIVATE = "activate"
    INACTIVATE = "inactivate"
    SUSPENDED = "supended"

class SkillType(str, Enum):
    LANGUAGE = 'language'
    DOMAIN = 'domain'
    TOOL = 'tool'
    MODALITY = 'modality'

class RatingChangeReason(str, Enum):
    QUALITY_ACCEPTED = "QUALITY_ACCEPTED"
    QUALITY_NEUTRAL = "QUALITY_NEUTRAL"
    QUALITY_PENALTY = "QUALITY_PENALTY"

class Proficiency(str, Enum):
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    EXPERT = "expert"