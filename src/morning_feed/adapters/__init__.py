"""Source adapters. One method per adapter, no runtime fallback.

If a source breaks, it breaks honestly and the run continues. Quietly
substituting a different retrieval method is how you end up ingesting
yesterday's cache and calling it today's news.
"""

from __future__ import annotations

from .base import ADAPTERS, FetchContext, get_adapter

__all__ = ["ADAPTERS", "FetchContext", "get_adapter"]
