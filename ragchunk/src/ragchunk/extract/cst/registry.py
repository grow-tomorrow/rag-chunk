"""Registry for CST extractors."""

from typing import Dict, List, Type

from ragchunk.extractors.cst.base import CSTArtifactExtractor


class CSTExtractorRegistry:
    """Registry for CST artifact extractors."""

    def __init__(self):
        """Initialize registry."""
        self._extractors: Dict[str, Type[CSTArtifactExtractor]] = {}
        self._instances: Dict[str, CSTArtifactExtractor] = {}

    def register(self, name: str, extractor_class: Type[CSTArtifactExtractor]) -> None:
        """Register a CST extractor."""
        self._extractors[name] = extractor_class

    def get(self, name: str) -> CSTArtifactExtractor:
        """Get extractor instance by name."""
        if name not in self._extractors:
            raise ValueError(f"CST extractor '{name}' not found in registry")

        # Lazy instantiation
        if name not in self._instances:
            self._instances[name] = self._extractors[name]()

        return self._instances[name]

    def list(self) -> List[str]:
        """List all registered extractor names."""
        return list(self._extractors.keys())

    def get_for_file(self, file_path: str, content: str) -> List[CSTArtifactExtractor]:
        """Get all extractors that support a file."""
        _register_default_cst_extractors()
        
        extractors = []
        for name in self._extractors:
            extractor = self.get(name)
            if extractor.supports_file(file_path, content):
                extractors.append(extractor)
        return extractors


# Global registry
cst_extractor_registry = CSTExtractorRegistry()


def _register_default_cst_extractors():
    """Register default CST extractors (v2)."""
    
    # V3 Extractors (Ported)
    try:
        from ragchunk.extractors.cst.fastapi_v3 import FastAPIV3Extractor
        if "fastapi_v3" not in cst_extractor_registry._extractors:
            cst_extractor_registry.register("fastapi_v3", FastAPIV3Extractor)
    except ImportError:
        pass

    try:
        from ragchunk.extractors.cst.vue_v3 import VueV3Extractor
        if "vue_v3" not in cst_extractor_registry._extractors:
            cst_extractor_registry.register("vue_v3", VueV3Extractor)
    except ImportError:
        pass

    try:
        from ragchunk.extractors.cst.nestjs_v3 import NestJSV3Extractor
        if "nestjs_v3" not in cst_extractor_registry._extractors:
            cst_extractor_registry.register("nestjs_v3", NestJSV3Extractor)
    except ImportError:
        pass

    # Python - Django v3
    try:
        from ragchunk.extractors.cst.django_v3 import DjangoV3Extractor
        if "django_v3" not in cst_extractor_registry._extractors:
            cst_extractor_registry.register("django_v3", DjangoV3Extractor)
    except ImportError:
        pass

    # Python - Flask v3
    try:
        from ragchunk.extractors.cst.flask_v3 import FlaskV3Extractor
        if "flask_v3" not in cst_extractor_registry._extractors:
            cst_extractor_registry.register("flask_v3", FlaskV3Extractor)
    except ImportError:
        pass

    # Python - Pydantic v3
    try:
        from ragchunk.extractors.cst.pydantic_v3 import PydanticV3Extractor
        if "pydantic_v3" not in cst_extractor_registry._extractors:
            cst_extractor_registry.register("pydantic_v3", PydanticV3Extractor)
    except ImportError:
        pass

    try:
        from ragchunk.extractors.flask_v2 import FlaskV2Extractor
        if "flask_v2" not in cst_extractor_registry._extractors:
            cst_extractor_registry.register("flask_v2", FlaskV2Extractor)
    except ImportError:
        try:
            from ragchunk.extract.cst.flask_v2 import FlaskV2Extractor
            if "flask_v2" not in cst_extractor_registry._extractors:
                cst_extractor_registry.register("flask_v2", FlaskV2Extractor)
        except ImportError:
            pass

    try:
        from ragchunk.extractors.pydantic_v2 import PydanticV2Extractor
        if "pydantic_v2" not in cst_extractor_registry._extractors:
            cst_extractor_registry.register("pydantic_v2", PydanticV2Extractor)
    except ImportError:
        try:
            from ragchunk.extract.cst.pydantic_v2 import PydanticV2Extractor
            if "pydantic_v2" not in cst_extractor_registry._extractors:
                cst_extractor_registry.register("pydantic_v2", PydanticV2Extractor)
        except ImportError:
            pass

    # PHP - Laravel v3
    try:
        from ragchunk.extractors.cst.laravel_v3 import LaravelV3Extractor
        if "laravel_v3" not in cst_extractor_registry._extractors:
            cst_extractor_registry.register("laravel_v3", LaravelV3Extractor)
    except ImportError:
        pass

    # PHP - Symfony v3
    try:
        from ragchunk.extractors.cst.symfony_v3 import SymfonyV3Extractor
        if "symfony_v3" not in cst_extractor_registry._extractors:
            cst_extractor_registry.register("symfony_v3", SymfonyV3Extractor)
    except ImportError:
        pass

    # PHP - WordPress v3
    try:
        from ragchunk.extractors.cst.wordpress_v3 import WordPressV3Extractor
        if "wordpress_v3" not in cst_extractor_registry._extractors:
            cst_extractor_registry.register("wordpress_v3", WordPressV3Extractor)
    except ImportError:
        pass

    # PHP
    try:
        from ragchunk.extractors.laravel_v2 import LaravelV2Extractor
        if "laravel_v2" not in cst_extractor_registry._extractors:
            cst_extractor_registry.register("laravel_v2", LaravelV2Extractor)
    except ImportError:
        try:
            from ragchunk.extract.cst.laravel_v2 import LaravelV2Extractor
            if "laravel_v2" not in cst_extractor_registry._extractors:
                cst_extractor_registry.register("laravel_v2", LaravelV2Extractor)
        except ImportError:
            pass

    try:
        from ragchunk.extractors.symfony_v2 import SymfonyV2Extractor
        if "symfony_v2" not in cst_extractor_registry._extractors:
            cst_extractor_registry.register("symfony_v2", SymfonyV2Extractor)
    except ImportError:
        try:
            from ragchunk.extract.cst.symfony_v2 import SymfonyV2Extractor
            if "symfony_v2" not in cst_extractor_registry._extractors:
                cst_extractor_registry.register("symfony_v2", SymfonyV2Extractor)
        except ImportError:
            pass

    try:
        from ragchunk.extractors.wordpress_v2 import WordPressV2Extractor
        if "wordpress_v2" not in cst_extractor_registry._extractors:
            cst_extractor_registry.register("wordpress_v2", WordPressV2Extractor)
    except ImportError:
        try:
            from ragchunk.extract.cst.wordpress_v2 import WordPressV2Extractor
            if "wordpress_v2" not in cst_extractor_registry._extractors:
                cst_extractor_registry.register("wordpress_v2", WordPressV2Extractor)
        except ImportError:
            pass

    # .NET - ASP.NET MVC v3
    try:
        from ragchunk.extractors.cst.aspnet_mvc_v3 import ASPNetMVCV3Extractor
        if "aspnet_mvc_v3" not in cst_extractor_registry._extractors:
            cst_extractor_registry.register("aspnet_mvc_v3", ASPNetMVCV3Extractor)
    except ImportError:
        pass

    # .NET - ASP.NET WebAPI v3
    try:
        from ragchunk.extractors.cst.aspnet_webapi_v3 import ASPNetWebAPIV3Extractor
        if "aspnet_webapi_v3" not in cst_extractor_registry._extractors:
            cst_extractor_registry.register("aspnet_webapi_v3", ASPNetWebAPIV3Extractor)
    except ImportError:
        pass

    # .NET - EF Core v3
    try:
        from ragchunk.extractors.cst.efcore_v3 import EFCoreV3Extractor
        if "efcore_v3" not in cst_extractor_registry._extractors:
            cst_extractor_registry.register("efcore_v3", EFCoreV3Extractor)
    except ImportError:
        pass

    # .NET - Legacy v2 (kept for backward compatibility)
    try:
        from ragchunk.extractors.aspnet_mvc_v2 import ASPNetMVCV2Extractor
        if "aspnet_mvc_v2" not in cst_extractor_registry._extractors:
            cst_extractor_registry.register("aspnet_mvc_v2", ASPNetMVCV2Extractor)
    except ImportError:
        try:
            from ragchunk.extract.cst.aspnet_mvc_v2 import ASPNetMVCV2Extractor
            if "aspnet_mvc_v2" not in cst_extractor_registry._extractors:
                cst_extractor_registry.register("aspnet_mvc_v2", ASPNetMVCV2Extractor)
        except ImportError:
            pass

    try:
        from ragchunk.extractors.aspnet_webapi_v2 import ASPNetWebAPIV2Extractor
        if "aspnet_webapi_v2" not in cst_extractor_registry._extractors:
            cst_extractor_registry.register("aspnet_webapi_v2", ASPNetWebAPIV2Extractor)
    except ImportError:
        try:
            from ragchunk.extract.cst.aspnet_webapi_v2 import ASPNetWebAPIV2Extractor
            if "aspnet_webapi_v2" not in cst_extractor_registry._extractors:
                cst_extractor_registry.register("aspnet_webapi_v2", ASPNetWebAPIV2Extractor)
        except ImportError:
            pass

    try:
        from ragchunk.extractors.efcore_v2 import EFCoreV2Extractor
        if "efcore_v2" not in cst_extractor_registry._extractors:
            cst_extractor_registry.register("efcore_v2", EFCoreV2Extractor)
    except ImportError:
        try:
            from ragchunk.extract.cst.efcore_v2 import EFCoreV2Extractor
            if "efcore_v2" not in cst_extractor_registry._extractors:
                cst_extractor_registry.register("efcore_v2", EFCoreV2Extractor)
        except ImportError:
            pass

    # Java - Spring Boot v3
    try:
        from ragchunk.extractors.cst.spring_boot_v3 import SpringBootV3Extractor
        if "spring_boot_v3" not in cst_extractor_registry._extractors:
            cst_extractor_registry.register("spring_boot_v3", SpringBootV3Extractor)
    except ImportError:
        pass

    # Java - Spring MVC v3
    try:
        from ragchunk.extractors.cst.spring_mvc_v3 import SpringMVCV3Extractor
        if "spring_mvc_v3" not in cst_extractor_registry._extractors:
            cst_extractor_registry.register("spring_mvc_v3", SpringMVCV3Extractor)
    except ImportError:
        pass

    # Java - Spring JPA v3
    try:
        from ragchunk.extractors.cst.spring_jpa_v3 import SpringJPAV3Extractor
        if "spring_jpa_v3" not in cst_extractor_registry._extractors:
            cst_extractor_registry.register("spring_jpa_v3", SpringJPAV3Extractor)
    except ImportError:
        pass

    # Java - Legacy v2 (kept for backward compatibility)
    try:
        from ragchunk.extractors.spring_boot_v2 import SpringBootV2Extractor
        if "spring_boot_v2" not in cst_extractor_registry._extractors:
            cst_extractor_registry.register("spring_boot_v2", SpringBootV2Extractor)
    except ImportError:
        try:
            from ragchunk.extract.cst.spring_boot_v2 import SpringBootV2Extractor
            if "spring_boot_v2" not in cst_extractor_registry._extractors:
                cst_extractor_registry.register("spring_boot_v2", SpringBootV2Extractor)
        except ImportError:
            pass

    try:
        from ragchunk.extractors.spring_mvc_v2 import SpringMVCV2Extractor
        if "spring_mvc_v2" not in cst_extractor_registry._extractors:
            cst_extractor_registry.register("spring_mvc_v2", SpringMVCV2Extractor)
    except ImportError:
        try:
            from ragchunk.extract.cst.spring_mvc_v2 import SpringMVCV2Extractor
            if "spring_mvc_v2" not in cst_extractor_registry._extractors:
                cst_extractor_registry.register("spring_mvc_v2", SpringMVCV2Extractor)
        except ImportError:
            pass

    try:
        from ragchunk.extractors.spring_jpa_v2 import SpringJPAV2Extractor
        if "spring_jpa_v2" not in cst_extractor_registry._extractors:
            cst_extractor_registry.register("spring_jpa_v2", SpringJPAV2Extractor)
    except ImportError:
        try:
            from ragchunk.extract.cst.spring_jpa_v2 import SpringJPAV2Extractor
            if "spring_jpa_v2" not in cst_extractor_registry._extractors:
                cst_extractor_registry.register("spring_jpa_v2", SpringJPAV2Extractor)
        except ImportError:
            pass

    # SQL - SQL DDL v3
    try:
        from ragchunk.extractors.cst.sql_ddl_v3 import SQLDDLV3Extractor
        if "sql_ddl_v3" not in cst_extractor_registry._extractors:
            cst_extractor_registry.register("sql_ddl_v3", SQLDDLV3Extractor)
    except ImportError:
        pass

    # SQL - SQL Procedures v3
    try:
        from ragchunk.extractors.cst.sql_procedures_v3 import SQLProceduresV3Extractor
        if "sql_procedures_v3" not in cst_extractor_registry._extractors:
            cst_extractor_registry.register("sql_procedures_v3", SQLProceduresV3Extractor)
    except ImportError:
        pass

    # Jupyter - v3
    try:
        from ragchunk.extractors.cst.jupyter_v3 import JupyterV3Extractor
        if "jupyter_v3" not in cst_extractor_registry._extractors:
            cst_extractor_registry.register("jupyter_v3", JupyterV3Extractor)
    except ImportError:
        pass

    # API Schemas - OpenAPI v3
    try:
        from ragchunk.extractors.cst.openapi_v3 import OpenAPIV3Extractor
        if "openapi_v3" not in cst_extractor_registry._extractors:
            cst_extractor_registry.register("openapi_v3", OpenAPIV3Extractor)
    except ImportError:
        pass

    # API Schemas - GraphQL SDL v3
    try:
        from ragchunk.extractors.cst.graphql_sdl_v3 import GraphQLSDLV3Extractor
        if "graphql_sdl_v3" not in cst_extractor_registry._extractors:
            cst_extractor_registry.register("graphql_sdl_v3", GraphQLSDLV3Extractor)
    except ImportError:
        pass

    # SQL - Legacy v2 (kept for backward compatibility)
    try:
        from ragchunk.extractors.sql_ddl_v2 import SQLDDLV2Extractor
        if "sql_ddl_v2" not in cst_extractor_registry._extractors:
            cst_extractor_registry.register("sql_ddl_v2", SQLDDLV2Extractor)
    except ImportError:
        try:
            from ragchunk.extract.cst.sql_ddl_v2 import SQLDDLV2Extractor
            if "sql_ddl_v2" not in cst_extractor_registry._extractors:
                cst_extractor_registry.register("sql_ddl_v2", SQLDDLV2Extractor)
        except ImportError:
            pass

    try:
        from ragchunk.extractors.sql_procedures_v2 import SQLProceduresV2Extractor
        if "sql_procedures_v2" not in cst_extractor_registry._extractors:
            cst_extractor_registry.register("sql_procedures_v2", SQLProceduresV2Extractor)
    except ImportError:
        try:
            from ragchunk.extract.cst.sql_procedures_v2 import SQLProceduresV2Extractor
            if "sql_procedures_v2" not in cst_extractor_registry._extractors:
                cst_extractor_registry.register("sql_procedures_v2", SQLProceduresV2Extractor)
        except ImportError:
            pass

    # Jupyter - Legacy v2
    try:
        from ragchunk.extractors.jupyter_v2 import JupyterV2Extractor
        if "jupyter_v2" not in cst_extractor_registry._extractors:
            cst_extractor_registry.register("jupyter_v2", JupyterV2Extractor)
    except ImportError:
        try:
            from ragchunk.extract.cst.jupyter_v2 import JupyterV2Extractor
            if "jupyter_v2" not in cst_extractor_registry._extractors:
                cst_extractor_registry.register("jupyter_v2", JupyterV2Extractor)
        except ImportError:
            pass

    # API Schemas - Legacy v2
    try:
        from ragchunk.extractors.openapi_v2 import OpenAPIV2Extractor
        if "openapi_v2" not in cst_extractor_registry._extractors:
            cst_extractor_registry.register("openapi_v2", OpenAPIV2Extractor)
    except ImportError:
        try:
            from ragchunk.extract.cst.openapi_v2 import OpenAPIV2Extractor
            if "openapi_v2" not in cst_extractor_registry._extractors:
                cst_extractor_registry.register("openapi_v2", OpenAPIV2Extractor)
        except ImportError:
            pass

    try:
        from ragchunk.extractors.graphql_sdl_v2 import GraphQLSDLV2Extractor
        if "graphql_sdl_v2" not in cst_extractor_registry._extractors:
            cst_extractor_registry.register("graphql_sdl_v2", GraphQLSDLV2Extractor)
    except ImportError:
        try:
            from ragchunk.extract.cst.graphql_sdl_v2 import GraphQLSDLV2Extractor
            if "graphql_sdl_v2" not in cst_extractor_registry._extractors:
                cst_extractor_registry.register("graphql_sdl_v2", GraphQLSDLV2Extractor)
        except ImportError:
            pass

    # JS/TS - Express v3
    try:
        from ragchunk.extractors.cst.express_v3 import ExpressV3Extractor
        if "express_v3" not in cst_extractor_registry._extractors:
            cst_extractor_registry.register("express_v3", ExpressV3Extractor)
    except ImportError:
        pass

    try:
        from ragchunk.extractors.express_v2 import ExpressV2Extractor
        if "express_v2" not in cst_extractor_registry._extractors:
            cst_extractor_registry.register("express_v2", ExpressV2Extractor)
    except ImportError:
        try:
            from ragchunk.extract.cst.express_v2 import ExpressV2Extractor
            if "express_v2" not in cst_extractor_registry._extractors:
                cst_extractor_registry.register("express_v2", ExpressV2Extractor)
        except ImportError:
            pass

    # JS/TS - React v3
    try:
        from ragchunk.extractors.cst.react_v3 import ReactV3Extractor
        if "react_v3" not in cst_extractor_registry._extractors:
            cst_extractor_registry.register("react_v3", ReactV3Extractor)
    except ImportError:
        pass

    # JS/TS - NextJS v3
    try:
        from ragchunk.extractors.cst.nextjs_v3 import NextJSV3Extractor
        if "nextjs_v3" not in cst_extractor_registry._extractors:
            cst_extractor_registry.register("nextjs_v3", NextJSV3Extractor)
    except ImportError:
        pass

    try:
        from ragchunk.extractors.react_v2 import ReactV2Extractor
        if "react_v2" not in cst_extractor_registry._extractors:
            cst_extractor_registry.register("react_v2", ReactV2Extractor)
    except ImportError:
        try:
            from ragchunk.extract.cst.react_v2 import ReactV2Extractor
            if "react_v2" not in cst_extractor_registry._extractors:
                cst_extractor_registry.register("react_v2", ReactV2Extractor)
        except ImportError:
            pass

    # JS/TS - Schema v3
    try:
        from ragchunk.extractors.cst.schema_v3 import SchemaV3Extractor
        if "schema_v3" not in cst_extractor_registry._extractors:
            cst_extractor_registry.register("schema_v3", SchemaV3Extractor)
    except ImportError:
        pass

    try:
        from ragchunk.extractors.schema_v2 import SchemaV2Extractor
        if "schema_v2" not in cst_extractor_registry._extractors:
            cst_extractor_registry.register("schema_v2", SchemaV2Extractor)
    except ImportError:
        try:
            from ragchunk.extract.cst.schema_v2 import SchemaV2Extractor
            if "schema_v2" not in cst_extractor_registry._extractors:
                cst_extractor_registry.register("schema_v2", SchemaV2Extractor)
        except ImportError:
            pass

    try:
        from ragchunk.extractors.nextjs_v2 import NextJSV2Extractor
        if "nextjs_v2" not in cst_extractor_registry._extractors:
            cst_extractor_registry.register("nextjs_v2", NextJSV2Extractor)
    except ImportError:
        try:
            from ragchunk.extract.cst.nextjs_v2 import NextJSV2Extractor
            if "nextjs_v2" not in cst_extractor_registry._extractors:
                cst_extractor_registry.register("nextjs_v2", NextJSV2Extractor)
        except ImportError:
            pass

    # JS/TS - Angular v3
    try:
        from ragchunk.extractors.cst.angular_v3 import AngularV3Extractor
        if "angular_v3" not in cst_extractor_registry._extractors:
            cst_extractor_registry.register("angular_v3", AngularV3Extractor)
    except ImportError:
        pass

    # JS/TS - Svelte v3
    try:
        from ragchunk.extractors.cst.svelte_v3 import SvelteV3Extractor
        if "svelte_v3" not in cst_extractor_registry._extractors:
            cst_extractor_registry.register("svelte_v3", SvelteV3Extractor)
    except ImportError:
        pass

    try:
        from ragchunk.extractors.svelte_v2 import SvelteV2Extractor
        if "svelte_v2" not in cst_extractor_registry._extractors:
            cst_extractor_registry.register("svelte_v2", SvelteV2Extractor)
    except ImportError:
        try:
            from ragchunk.extract.cst.svelte_v2 import SvelteV2Extractor
            if "svelte_v2" not in cst_extractor_registry._extractors:
                cst_extractor_registry.register("svelte_v2", SvelteV2Extractor)
        except ImportError:
            pass

    try:
        from ragchunk.extractors.angular_v2 import AngularV2Extractor
        if "angular_v2" not in cst_extractor_registry._extractors:
            cst_extractor_registry.register("angular_v2", AngularV2Extractor)
    except ImportError:
        try:
            from ragchunk.extract.cst.angular_v2 import AngularV2Extractor
            if "angular_v2" not in cst_extractor_registry._extractors:
                cst_extractor_registry.register("angular_v2", AngularV2Extractor)
        except ImportError:
            pass

