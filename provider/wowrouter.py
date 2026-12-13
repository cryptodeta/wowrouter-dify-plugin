from collections.abc import Mapping

from dify_plugin import ModelProvider


class WowRouterProvider(ModelProvider):
    def validate_provider_credentials(self, credentials: Mapping) -> None:
        """Credentials are validated per model against the WowRouter API."""
