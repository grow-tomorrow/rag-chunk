"""Registry for AST extractors."""

from typing import Dict, List, Type

from ragchunk.extract.ast.base import ASTArtifactExtractor


class ASTExtractorRegistry:
    """Registry for AST artifact extractors."""

    def __init__(self):
        """Initialize registry."""
        self._extractors: Dict[str, Type[ASTArtifactExtractor]] = {}
        self._instances: Dict[str, ASTArtifactExtractor] = {}

    def register(self, name: str, extractor_class: Type[ASTArtifactExtractor]) -> None:
        """
        Register an AST extractor.

        Args:
            name: Extractor name
            extractor_class: Extractor class
        """
        self._extractors[name] = extractor_class

    def get(self, name: str) -> ASTArtifactExtractor:
        """
        Get extractor instance by name.

        Args:
            name: Extractor name

        Returns:
            Extractor instance

        Raises:
            ValueError: If extractor not found
        """
        if name not in self._extractors:
            raise ValueError(f"AST extractor '{name}' not found in registry")

        # Lazy instantiation
        if name not in self._instances:
            self._instances[name] = self._extractors[name]()

        return self._instances[name]

    def list(self) -> List[str]:
        """
        List all registered extractor names.

        Returns:
            List of extractor names
        """
        return list(self._extractors.keys())

    def get_for_file(self, file_path: str, content: str) -> List[ASTArtifactExtractor]:
        """
        Get all extractors that support a file.

        Args:
            file_path: File path
            content: File content

        Returns:
            List of extractor instances that support the file
        """
        # Ensure default extractors are registered (lazy registration)
        _register_default_extractors()
        
        extractors = []
        for name in self._extractors:
            extractor = self.get(name)
            if extractor.supports_file(file_path, content):
                extractors.append(extractor)
        return extractors


# Global registry
ast_extractor_registry = ASTExtractorRegistry()


def _register_default_extractors():
    """Register default AST extractors."""
    try:
        from ragchunk.extract.ast.extractors.express import ExpressRouteExtractor
        from ragchunk.extract.ast.extractors.react import ReactExtractor
        from ragchunk.extract.ast.extractors.schema import SchemaExtractor

        if "express" not in ast_extractor_registry._extractors:
            ast_extractor_registry.register("express", ExpressRouteExtractor)
        if "react" not in ast_extractor_registry._extractors:
            ast_extractor_registry.register("react", ReactExtractor)
        if "schema" not in ast_extractor_registry._extractors:
            ast_extractor_registry.register("schema", SchemaExtractor)
    except ImportError:
        pass

    # Python extractors
    try:
        from ragchunk.extract.ast.extractors.flask import FlaskExtractor
        if "flask" not in ast_extractor_registry._extractors:
            ast_extractor_registry.register("flask", FlaskExtractor)
    except ImportError:
        pass

    try:
        from ragchunk.extract.ast.extractors.fastapi import FastAPIExtractor
        if "fastapi" not in ast_extractor_registry._extractors:
            ast_extractor_registry.register("fastapi", FastAPIExtractor)
    except ImportError:
        pass

    try:
        from ragchunk.extract.ast.extractors.django import DjangoExtractor
        if "django" not in ast_extractor_registry._extractors:
            ast_extractor_registry.register("django", DjangoExtractor)
    except ImportError:
        pass

    try:
        from ragchunk.extract.ast.extractors.pydantic import PydanticExtractor
        if "pydantic" not in ast_extractor_registry._extractors:
            ast_extractor_registry.register("pydantic", PydanticExtractor)
    except ImportError:
        pass

    # PHP extractors
    try:
        from ragchunk.extract.ast.extractors.laravel import LaravelExtractor
        if "laravel" not in ast_extractor_registry._extractors:
            ast_extractor_registry.register("laravel", LaravelExtractor)
    except ImportError:
        pass

    try:
        from ragchunk.extract.ast.extractors.symfony import SymfonyExtractor
        if "symfony" not in ast_extractor_registry._extractors:
            ast_extractor_registry.register("symfony", SymfonyExtractor)
    except ImportError:
        pass

    try:
        from ragchunk.extract.ast.extractors.wordpress import WordPressExtractor
        if "wordpress" not in ast_extractor_registry._extractors:
            ast_extractor_registry.register("wordpress", WordPressExtractor)
    except ImportError:
        pass

    # .NET extractors
    try:
        from ragchunk.extract.ast.extractors.aspnet_mvc import ASPNetMVCExtractor
        if "aspnet_mvc" not in ast_extractor_registry._extractors:
            ast_extractor_registry.register("aspnet_mvc", ASPNetMVCExtractor)
    except ImportError:
        pass

    try:
        from ragchunk.extract.ast.extractors.aspnet_webapi import ASPNetWebAPIExtractor
        if "aspnet_webapi" not in ast_extractor_registry._extractors:
            ast_extractor_registry.register("aspnet_webapi", ASPNetWebAPIExtractor)
    except ImportError:
        pass

    try:
        from ragchunk.extract.ast.extractors.efcore import EFCoreExtractor
        if "efcore" not in ast_extractor_registry._extractors:
            ast_extractor_registry.register("efcore", EFCoreExtractor)
    except ImportError:
        pass

    # Java extractors
    try:
        from ragchunk.extract.ast.extractors.spring_boot import SpringBootExtractor
        if "spring_boot" not in ast_extractor_registry._extractors:
            ast_extractor_registry.register("spring_boot", SpringBootExtractor)
    except ImportError:
        pass

    try:
        from ragchunk.extract.ast.extractors.spring_mvc import SpringMVCExtractor
        if "spring_mvc" not in ast_extractor_registry._extractors:
            ast_extractor_registry.register("spring_mvc", SpringMVCExtractor)
    except ImportError:
        pass

    try:
        from ragchunk.extract.ast.extractors.spring_jpa import SpringJPAExtractor
        if "spring_jpa" not in ast_extractor_registry._extractors:
            ast_extractor_registry.register("spring_jpa", SpringJPAExtractor)
    except ImportError:
        pass

    # SQL extractors
    try:
        from ragchunk.extract.ast.extractors.sql_ddl import SQLDDLExtractor
        if "sql_ddl" not in ast_extractor_registry._extractors:
            ast_extractor_registry.register("sql_ddl", SQLDDLExtractor)
    except ImportError:
        pass

    try:
        from ragchunk.extract.ast.extractors.sql_procedures import SQLProceduresExtractor
        if "sql_procedures" not in ast_extractor_registry._extractors:
            ast_extractor_registry.register("sql_procedures", SQLProceduresExtractor)
    except ImportError:
        pass

    # Jupyter extractor
    try:
        from ragchunk.extract.ast.extractors.jupyter import JupyterExtractor
        if "jupyter" not in ast_extractor_registry._extractors:
            ast_extractor_registry.register("jupyter", JupyterExtractor)
    except ImportError:
        pass

    # API schema extractors
    try:
        from ragchunk.extract.ast.extractors.openapi import OpenAPIExtractor
        if "openapi" not in ast_extractor_registry._extractors:
            ast_extractor_registry.register("openapi", OpenAPIExtractor)
    except ImportError:
        pass

    try:
        from ragchunk.extract.ast.extractors.graphql_sdl import GraphQLSDLExtractor
        if "graphql_sdl" not in ast_extractor_registry._extractors:
            ast_extractor_registry.register("graphql_sdl", GraphQLSDLExtractor)
    except ImportError:
        pass

    # JS/TS extractors
    try:
        from ragchunk.extract.ast.extractors.nextjs import NextJSExtractor
        if "nextjs" not in ast_extractor_registry._extractors:
            ast_extractor_registry.register("nextjs", NextJSExtractor)
    except ImportError:
        pass

    try:
        from ragchunk.extract.ast.extractors.nestjs import NestJSExtractor
        if "nestjs" not in ast_extractor_registry._extractors:
            ast_extractor_registry.register("nestjs", NestJSExtractor)
    except ImportError:
        pass

    try:
        from ragchunk.extract.ast.extractors.vue import VueExtractor
        if "vue" not in ast_extractor_registry._extractors:
            ast_extractor_registry.register("vue", VueExtractor)
    except ImportError:
        pass

    try:
        from ragchunk.extract.ast.extractors.svelte import SvelteExtractor
        if "svelte" not in ast_extractor_registry._extractors:
            ast_extractor_registry.register("svelte", SvelteExtractor)
    except ImportError:
        pass

    try:
        from ragchunk.extract.ast.extractors.angular import AngularExtractor
        if "angular" not in ast_extractor_registry._extractors:
            ast_extractor_registry.register("angular", AngularExtractor)
    except ImportError:
        pass


# Auto-register on import (lazy - only when registry is first accessed)
# This prevents circular imports

