"""Endpoints to read and update the app settings."""

from fastapi import APIRouter

from backend.dependencies import SessionDep, SettingsDep
from backend.models import Settings, SettingsUpdate

router = APIRouter(prefix="/settings", tags=["settings"])


@router.get("")
def read_settings(settings: SettingsDep) -> Settings:
    """Get the app settings (SettingsDep creates them with the defaults the first time)."""
    return settings


@router.patch("")
def update_settings(settings: SettingsDep, data: SettingsUpdate, session: SessionDep) -> Settings:
    """Change only the fields sent in the body; the rest keep their value."""
    # exclude_none: a null is ignored (columns like language can't be None). Send "" to clear persona or model
    changes = data.model_dump(exclude_unset=True, exclude_none=True)
    settings.sqlmodel_update(changes)
    session.add(settings)
    session.commit()
    session.refresh(settings)
    return settings
