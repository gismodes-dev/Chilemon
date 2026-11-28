"""
companion/windows_volume.py -- optional Windows endpoint volume control.

The dashboard's volume sliders should not require opening Windows Sound
settings. On Windows this module sets the capture and render endpoint levels
through pycaw; on any other platform, or when pycaw is not installed, it is a
safe no-op and the companion falls back to software gain on PCM samples.

Import and use must never break companion startup.
"""

from __future__ import annotations

import logging
import sys
from typing import Any

logger = logging.getLogger("companion.windows_volume")


def _controls() -> tuple[Any, Any] | None:
    """Resolve the microphone and speaker endpoint controls, if available."""
    if sys.platform != "win32":
        return None

    try:
        # Imported lazily: pycaw/comtypes are optional companion dependencies.
        from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume

        mic_device = AudioUtilities.GetMicrophone()
        speaker_device = AudioUtilities.GetSpeakers()
        if mic_device is None or speaker_device is None:
            logger.info("No Windows microphone or speaker endpoint found")
            return None
        return (
            mic_device.QueryInterface(IAudioEndpointVolume),
            speaker_device.QueryInterface(IAudioEndpointVolume),
        )
    except Exception as exc:
        logger.info("Windows endpoint volume unavailable: %s", exc)
        return None


def set_levels(mic: float, speaker: float) -> bool:
    """Set endpoint levels in the 0.0..1.0 range.

    Returns True only when both endpoints were changed. A False result tells
    the caller to keep the full software gain instead of treating 1.0 as the
    OS level.
    """
    controls = _controls()
    if controls is None:
        return False

    mic_control, speaker_control = controls
    try:
        mic_level = max(0.0, min(1.0, float(mic)))
        speaker_level = max(0.0, min(1.0, float(speaker)))
        mic_control.SetMasterVolumeLevelScalar(mic_level, None)
        speaker_control.SetMasterVolumeLevelScalar(speaker_level, None)
        return True
    except Exception as exc:
        logger.warning("Could not set Windows endpoint volume: %s", exc)
        return False
