"""Errors raised by the vetdesk package."""


class ClinicError(Exception):
    """Base of every package error."""


class ValidationError(ClinicError):
    """Input that breaks a rule."""


class NotFound(ClinicError):
    """An unknown key."""
