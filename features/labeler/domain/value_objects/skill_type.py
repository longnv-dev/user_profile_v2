# features/labeler/domain/value_objects/preference.py
from enum import Enum

class SkillType(str, Enum):
    LANGUAGE = 'language'
    DOMAIN = 'domain'
    TOOL = 'tool'
    MODALITY = 'modality'