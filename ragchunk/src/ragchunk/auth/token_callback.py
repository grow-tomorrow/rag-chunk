"""Token callback authentication provider."""

from typing import Callable, Optional

from ragchunk.auth.base import AuthProvider


class TokenCallbackAuthProvider(AuthProvider):
    """Auth provider that uses a callback function to get tokens."""

    def __init__(self, callback: Callable[[], str]):
        """
        Initialize callback auth provider.

        Args:
            callback: Function that returns a token
        """
        self.callback = callback

    def get_token(self) -> str:
        """Get token from callback."""
        return self.callback()

