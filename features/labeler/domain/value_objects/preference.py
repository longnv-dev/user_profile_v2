# features/labeler/domain/value_objects/preference.py

from pydantic import BaseModel


class Preference(BaseModel):
    ui_theme: str
    notification_email: bool
    notification_push: bool
    batch_alert_frequency: str
