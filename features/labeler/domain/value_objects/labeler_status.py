from enum import Enum

class LabelerStatus(str, Enum):
    ACTIVATE = "activate"
    INACTIVATE = "inactivate"
    SUSPENDED = "supended"