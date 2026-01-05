from enum import Enum

class ProfileStatus(str, Enum):
    ACTIVATE = "activate"
    INACTIVATE = "inactivate"
    SUSPENDED = "supended"