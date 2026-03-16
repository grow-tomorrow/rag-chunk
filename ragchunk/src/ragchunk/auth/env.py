"""Environment-based authentication provider."""

import os

from ragchunk.auth.base import AuthProvider


class EnvAuthProvider(AuthProvider):
    """Auth provider that reads tokens from environment variables."""

    def __init__(self, env_var: str = "RAGCHUNK_TOKEN"):
        """
        Initialize environment auth provider.

        Args:
            env_var: Environment variable name
        """
        self.env_var = env_var

    def get_token(self) -> str:
        """Get token from environment variable."""
        token = os.getenv(self.env_var)
        if not token:
            raise ValueError(f"Environment variable {self.env_var} not set")
        return token

