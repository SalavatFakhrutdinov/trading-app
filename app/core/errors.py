"""Custom exception hierarchy for the trading system."""

from __future__ import annotations


class AppError(Exception):
    """Base exception for all application-specific errors."""


class ConfigurationError(AppError):
    """Raised when configuration loading or validation fails."""


class DomainValidationError(AppError):
    """Raised when canonical domain models fail validation."""


class ExternalServiceError(AppError):
    """Raised for failures originating from external dependencies."""


class EventBusError(AppError):
    """Raised for publish/subscribe lifecycle errors."""


class LifecycleError(AppError):
    """Raised when application component lifecycle management fails."""
