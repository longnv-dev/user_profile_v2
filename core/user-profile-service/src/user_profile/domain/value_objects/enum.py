from enum import Enum

class ProfileStatus(str, Enum):
    UNKNOWN = "UNKNOWN"
    ACTIVATE = "ACTIVATE"
    INACTIVATE = "INACTIVATE"
    SUSPENDED = "SUSPENDED"

class SkillType(str, Enum):
    LANGUAGE = 'LANGUAGE'
    DOMAIN = 'DOMAIN'
    TOOL = 'TOOL'
    MODALITY = 'MODALITY'
    NONE = 'NONE'

class RatingChangeReason(str, Enum):
    QUALITY_ACCEPTED = "QUALITY_ACCEPTED"
    QUALITY_NEUTRAL = "QUALITY_NEUTRAL"
    QUALITY_PENALTY = "QUALITY_PENALTY"

class Proficiency(str, Enum):
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    EXPERT = "expert"


class Language(str, Enum):
    ENGLISH = "English"
    MANDARIN_CHINESE = "Mandarin Chinese"
    HINDI = "Hindi"
    SPANISH = "Spanish"
    FRENCH = "French"
    ARABIC = "Arabic"
    BENGALI = "Bengali"
    RUSSIAN = "Russian"
    PORTUGUESE = "Portuguese"
    URDU = "Urdu"
    INDONESIAN = "Indonesian"
    GERMAN = "German"
    JAPANESE = "Japanese"
    SWAHILI = "Swahili"
    MARATHI = "Marathi"
    TELUGU = "Telugu"
    TURKISH = "Turkish"
    TAMIL = "Tamil"
    VIETNAMESE = "Vietnamese"
    KOREAN = "Korean"
    ITALIAN = "Italian"
    THAI = "Thai"
    GUJARATI = "Gujarati"
    PERSIAN = "Persian"
    POLISH = "Polish"
    UKRAINIAN = "Ukrainian"
    DUTCH = "Dutch"
    GREEK = "Greek"
    CZECH = "Czech"
    HUNGARIAN = "Hungarian"
