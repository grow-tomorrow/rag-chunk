"""Base authentication provider interface."""

from abc import ABC, abstractmethod


class AuthProvider(ABC):
    """Base class for authentication providers."""

    @abstractmethod
    def get_token(self) -> str:
        """
        Get authentication token.

        Returns:
            Authentication token string
        """
        pass

