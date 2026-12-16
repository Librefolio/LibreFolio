"""Field guards shared by the exact records' ``__post_init__``."""

from __future__ import annotations

from typing import Callable

from backend.app.services.pac_allocator.numeric import ExactRatio


def _require_text(value: str, field: str) -> None:
    if not value:
        raise ValueError(f"{field} must not be empty")


def _require_currency(value: str, field: str = "currency") -> None:
    if len(value) != 3 or value != value.upper() or not value.isalpha():
        raise ValueError(f"{field} must be an uppercase ISO-like three-letter code")


def _require_canonical_tuple[T](values: tuple[T, ...], key: Callable[[T], object], field: str) -> None:
    keys = tuple(key(value) for value in values)
    if keys != tuple(sorted(keys)):
        raise ValueError(f"{field} must use canonical sorted order")
    if len(keys) != len(set(keys)):
        raise ValueError(f"{field} must not contain duplicate keys")


def _require_unique_values(values: tuple[object, ...], field: str) -> None:
    if len(values) != len(set(values)):
        raise ValueError(f"{field} must not contain duplicate values")


def _require_nonnegative(value: ExactRatio, field: str) -> None:
    # Not ``numeric._require_nonnegative`` (D0-bis H2-16, kept apart on purpose): a model validator must raise
    # ValueError for Pydantic to report the field; the calculation's twin raises InvalidEconomicInputError.
    if value < ExactRatio(0):
        raise ValueError(f"{field} must be nonnegative")


def _require_positive(value: ExactRatio, field: str) -> None:
    if value <= ExactRatio(0):
        raise ValueError(f"{field} must be positive")


def _require_unit_interval(value: ExactRatio, field: str) -> None:
    if not ExactRatio(0) <= value <= ExactRatio(1):
        raise ValueError(f"{field} must lie in the closed unit interval")
