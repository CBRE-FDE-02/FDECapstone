"""Domain exceptions for RE-IQ application failures."""


class REIQError(Exception):
    """Base class for expected RE-IQ errors."""


class ConfigurationError(REIQError):
    """Raised when required environment configuration is missing or malformed."""


class InvalidRequestError(REIQError):
    """Raised when maintenance request text is empty, oversized, or invalid."""


class LLMServiceError(REIQError):
    """Raised when an OpenAI API call fails after the configured retries."""


class LLMRefusalError(REIQError):
    """Raised when the model refuses or returns no parsed response."""
