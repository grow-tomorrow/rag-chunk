"""Registry for pluggable components."""

from typing import Any, Dict, Type, TypeVar

T = TypeVar("T")


class Registry:
    """Simple registry for component registration."""

    def __init__(self):
        self._components: Dict[str, Type[Any]] = {}

    def register(self, name: str, component: Type[T]) -> None:
        """Register a component by name."""
        self._components[name] = component

    def get(self, name: str) -> Type[Any]:
        """Get a component by name."""
        if name not in self._components:
            raise ValueError(f"Component '{name}' not found in registry")
        return self._components[name]

    def list(self) -> list[str]:
        """List all registered component names."""
        return list(self._components.keys())


# Global registries
extractor_registry = Registry()
chunker_registry = Registry()
embed_provider_registry = Registry()
pooling_registry = Registry()

