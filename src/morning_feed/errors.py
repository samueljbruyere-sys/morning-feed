"""Exception types. Small, on purpose."""


class MorningFeedError(Exception):
    """Base class for everything this package raises on purpose."""


class ConfigError(MorningFeedError):
    """The YAML files are wrong, and we would rather say so than guess."""


class FetchError(MorningFeedError):
    """A source could not be fetched. The run continues; this one just fails."""
