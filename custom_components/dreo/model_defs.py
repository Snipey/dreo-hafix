"""Fallback model definitions for Dreo devices.

These provide default capabilities when the Dreo cloud API does not
include the full config payload for a device model.
"""
from __future__ import annotations

import logging

from .const import DreoDeviceType, DreoEntityConfigSpec, DreoFeatureSpec

_LOGGER = logging.getLogger(__name__)

# Format: { model_number: { "fan_entity_config": { ... } } }
# model_number is matched case-insensitively via prefix (model ID without trailing suffix)
# Exact matches override prefix matches.

_TOWER_FAN_PRESET_MODES = ["Normal", "Natural", "Sleep", "Auto"]
_CIRCULATION_FAN_PRESET_MODES = ["Normal", "Natural", "Sleep", "Auto", "Turbo", "Custom"]
_CEILING_FAN_PRESET_MODES = ["Normal", "Natural", "Sleep", "Reverse"]
_HEC_PRESET_MODES = ["Normal", "Auto", "Sleep", "Natural"]
_HAC_PRESET_MODES = ["Sleep", "Eco"]

# Model number -> (device_type, speed_range, preset_modes)
_MODEL_SPECS: dict[str, tuple[str, tuple[int, int], list[str]]] = {
    # Tower Fans
    "DR-HTF001S": (DreoDeviceType.FAN, (1, 4), _TOWER_FAN_PRESET_MODES),
    "DR-HTF002S": (DreoDeviceType.FAN, (1, 6), _TOWER_FAN_PRESET_MODES),
    "DR-HTF004S": (DreoDeviceType.FAN, (1, 12), _TOWER_FAN_PRESET_MODES),
    "DBTF04S": (DreoDeviceType.FAN, (1, 12), _TOWER_FAN_PRESET_MODES),
    "DR-HTF005S": (DreoDeviceType.FAN, (1, 12), _TOWER_FAN_PRESET_MODES),
    "DR-HTF007S": (DreoDeviceType.FAN, (1, 8), _TOWER_FAN_PRESET_MODES),
    "DR-HTF008S": (DreoDeviceType.FAN, (1, 12), _TOWER_FAN_PRESET_MODES),
    "DBTF08S": (DreoDeviceType.FAN, (1, 12), _TOWER_FAN_PRESET_MODES),
    "DR-HTF009S": (DreoDeviceType.FAN, (1, 9), _TOWER_FAN_PRESET_MODES),
    "DR-HTF010S": (DreoDeviceType.FAN, (1, 12), _TOWER_FAN_PRESET_MODES),
    # Circulation Fans
    "DR-HAF001S": (DreoDeviceType.CIR_FAN, (1, 8), _CIRCULATION_FAN_PRESET_MODES),
    "DR-HAF003S": (DreoDeviceType.CIR_FAN, (1, 8), _CIRCULATION_FAN_PRESET_MODES),
    "DR-HAF004S": (DreoDeviceType.CIR_FAN, (1, 9), _CIRCULATION_FAN_PRESET_MODES),
    "DR-HPF001S": (DreoDeviceType.CIR_FAN, (1, 8), _CIRCULATION_FAN_PRESET_MODES),
    "DR-HPF002S": (DreoDeviceType.CIR_FAN, (1, 8), _CIRCULATION_FAN_PRESET_MODES),
    "DR-HPF004S": (DreoDeviceType.CIR_FAN, (1, 8), _CIRCULATION_FAN_PRESET_MODES),
    "DR-HPF005S": (DreoDeviceType.CIR_FAN, (1, 9), _CIRCULATION_FAN_PRESET_MODES),
    "DR-HPF007S": (DreoDeviceType.CIR_FAN, (1, 9), _CIRCULATION_FAN_PRESET_MODES),
    "DR-HPF008S": (DreoDeviceType.CIR_FAN, (1, 10), _CIRCULATION_FAN_PRESET_MODES),
    "DR-HPF010S": (DreoDeviceType.CIR_FAN, (1, 10), _CIRCULATION_FAN_PRESET_MODES),
    # Ceiling Fans
    "DR-HCF003S": (DreoDeviceType.CEILING_FAN, (1, 12), _CEILING_FAN_PRESET_MODES),
    # Air Conditioners
    "DR-HAC006S": (DreoDeviceType.HAC, (1, 4), _HAC_PRESET_MODES),
    # Humidifiers / Evaporative Coolers
    "DR-HEC002S": (DreoDeviceType.HEC, (1, 4), _HEC_PRESET_MODES),
}

_PREFIX_MAP: dict[str, tuple[str, tuple[int, int], list[str]]] = {
    "DR-HTF": (DreoDeviceType.FAN, (1, 6), _TOWER_FAN_PRESET_MODES),
    "DBTF": (DreoDeviceType.FAN, (1, 6), _TOWER_FAN_PRESET_MODES),
    "DR-HAF": (DreoDeviceType.CIR_FAN, (1, 8), _CIRCULATION_FAN_PRESET_MODES),
    "DR-HPF": (DreoDeviceType.CIR_FAN, (1, 8), _CIRCULATION_FAN_PRESET_MODES),
    "DR-HCF": (DreoDeviceType.CEILING_FAN, (1, 6), _CEILING_FAN_PRESET_MODES),
    "DR-HAC": (DreoDeviceType.HAC, (1, 4), _HAC_PRESET_MODES),
    "DR-HEC": (DreoDeviceType.HEC, (1, 4), _HEC_PRESET_MODES),
}


def get_fallback_fan_config(model: str, device_type: str) -> dict | None:
    """Return fallback fan_entity_config for a model if the API config is missing."""
    model_upper = model.upper().strip()

    spec = _MODEL_SPECS.get(model_upper)
    if spec is None:
        for prefix, prefix_spec in _PREFIX_MAP.items():
            if model_upper.startswith(prefix):
                spec = prefix_spec
                break

    if spec is None:
        return None

    _spec_type, speed_range, preset_modes = spec

    return {
        "speed_range": list(speed_range),
        "preset_modes": list(preset_modes),
    }


def ensure_fan_entity_config(model_config: dict, model: str, device_type: str) -> dict:
    """Ensure model_config has a fan_entity_config section.

    Returns model_config (mutated in place) with fan_entity_config
    filled in from fallback definitions if missing or empty.
    """
    fan_config = model_config.get(DreoEntityConfigSpec.FAN_ENTITY_CONF)
    if isinstance(fan_config, dict):
        has_speed = bool(fan_config.get(DreoFeatureSpec.SPEED_RANGE))
        has_presets = bool(fan_config.get(DreoFeatureSpec.PRESET_MODES))
        if has_speed and has_presets:
            return model_config

    fallback = get_fallback_fan_config(model, device_type)
    if fallback is None:
        return model_config

    _LOGGER.debug(
        "Applying fallback config for model %s: speed_range=%s preset_modes=%s",
        model,
        fallback["speed_range"],
        fallback["preset_modes"],
    )

    if not isinstance(model_config.get(DreoEntityConfigSpec.FAN_ENTITY_CONF), dict):
        model_config[DreoEntityConfigSpec.FAN_ENTITY_CONF] = {}

    existing = model_config[DreoEntityConfigSpec.FAN_ENTITY_CONF]
    if not existing.get(DreoFeatureSpec.SPEED_RANGE):
        existing[DreoFeatureSpec.SPEED_RANGE] = fallback["speed_range"]
    if not existing.get(DreoFeatureSpec.PRESET_MODES):
        existing[DreoFeatureSpec.PRESET_MODES] = fallback["preset_modes"]

    return model_config
