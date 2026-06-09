"""Resolve a configuration profile from layered, most-specific-wins overrides.

Layer order (least -> most specific): system defaults, firm policy, project,
user, per-query override. Merging the layers and validating the result is what
lets a firm-level default change later by editing one record.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any, cast

from sisto.contracts.config import ConfigProfile


def _deep_merge(base: dict[str, Any], override: Mapping[str, Any]) -> dict[str, Any]:
    """Recursively merge ``override`` onto ``base`` (override wins)."""
    result: dict[str, Any] = dict(base)
    for key, value in override.items():
        existing = result.get(key)
        if isinstance(existing, dict) and isinstance(value, Mapping):
            result[key] = _deep_merge(
                cast("dict[str, Any]", existing), cast("Mapping[str, Any]", value)
            )
        else:
            result[key] = value
    return result


def resolve_profile(layers: Sequence[Mapping[str, Any]]) -> ConfigProfile:
    """Merge config layers (least to most specific) into a validated profile.

    Args:
        layers: Ordered partial-config mappings; later layers override earlier.

    Returns:
        A validated :class:`ConfigProfile`.
    """
    merged: dict[str, Any] = {}
    for layer in layers:
        merged = _deep_merge(merged, layer)
    return ConfigProfile.model_validate(merged)
