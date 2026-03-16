# Suggested Extractors

This document tracks semantic extractors that should be added to ragchunk for comprehensive AST-based extraction across languages and frameworks.

---

## Current Status

### ✅ Implemented

| Language | Framework/Pattern | Extractor | Artifact Types |
|----------|-------------------|-----------|----------------|
| JavaScript/TypeScript | Express.js | `express.py` | `express_route` |
| JavaScript/TypeScript | React | `react.py` | `react_component`, `react_hook` |
| JavaScript/TypeScript | Zod/Joi/TypeBox | `schema.py` | `zod_schema`, `joi_schema`, `typebox_schema` |
| **Python** | Flask | `flask.py` | `flask_route`, `flask_blueprint` |
| **Python** | FastAPI | `fastapi.py` | `fastapi_route`, `fastapi_dependency` |
| **Python** | Django | `django.py` | `django_view`, `django_url`, `django_model` |
| **Python** | Pydantic | `pydantic.py` | `pydantic_model`, `pydantic_validator` |
| **PHP** | Laravel | `laravel.py` | `laravel_route`, `laravel_controller`, `laravel_model` |
| **PHP** | Symfony | `symfony.py` | `symfony_route`, `symfony_controller`, `symfony_entity` |
| **PHP** | WordPress | `wordpress.py` | `wp_action`, `wp_filter`, `wp_shortcode`, `wp_rest_route` |
| **.NET / C#** | ASP.NET Core MVC | `aspnet_mvc.py` | `aspnet_controller`, `aspnet_action`, `aspnet_route` |
| **.NET / C#** | ASP.NET Core Web API | `aspnet_webapi.py` | `webapi_controller`, `webapi_endpoint` |
| **.NET / C#** | Entity Framework Core | `efcore.py` | `ef_dbcontext`, `ef_entity` |
| **Java** | Spring Boot | `spring_boot.py` | `spring_controller`, `spring_service`, `spring_repository` |
| **Java** | Spring MVC | `spring_mvc.py` | `spring_request_mapping`, `spring_endpoint` |
| **Java** | Spring Data JPA | `spring_jpa.py` | `jpa_entity`, `jpa_repository`, `jpa_query` |
| **SQL** | DDL Statements | `sql_ddl.py` | `sql_table`, `sql_view`, `sql_index`, `sql_constraint` |
| **SQL** | Stored Procedures | `sql_procedures.py` | `sql_procedure`, `sql_function`, `sql_trigger` |
| **Jupyter** | Notebooks | `jupyter.py` | `notebook_code_cell`, `notebook_markdown_cell`, `notebook_function`, `notebook_class`, `notebook_magic` |
| **API Schema** | OpenAPI/Swagger | `openapi.py` | `openapi_path`, `openapi_schema`, `openapi_operation` |
| **API Schema** | GraphQL SDL | `graphql_sdl.py` | `graphql_type`, `graphql_query`, `graphql_mutation`, `graphql_schema` |
| **JavaScript/TypeScript** | Next.js | `nextjs.py` | `nextjs_page`, `nextjs_api_route`, `nextjs_server_action` |
| **JavaScript/TypeScript** | NestJS | `nestjs.py` | `nest_controller`, `nest_service`, `nest_module` |
| **JavaScript/TypeScript** | Vue | `vue.py` | `vue_component`, `vue_composable` |
| **JavaScript/TypeScript** | Svelte | `svelte.py` | `svelte_component` |
| **JavaScript/TypeScript** | Angular | `angular.py` | `angular_component`, `angular_service`, `angular_module` |

---

## Suggested Additions

### Python

| Framework/Pattern | Extractor | Artifact Types | Priority |
|-------------------|-----------|----------------|----------|
| **Flask** | `flask.py` | `flask_route`, `flask_blueprint` | High |
| **FastAPI** | `fastapi.py` | `fastapi_route`, `fastapi_dependency` | High |
| **Django** | `django.py` | `django_view`, `django_url`, `django_model` | High |
| **Pydantic** | `pydantic.py` | `pydantic_model`, `pydantic_validator` | High |
| **SQLAlchemy** | `sqlalchemy.py` | `sqlalchemy_model`, `sqlalchemy_relationship` | Medium |
| **Celery** | `celery.py` | `celery_task` | Medium |
| **pytest** | `pytest.py` | `pytest_fixture`, `pytest_test` | Low |

### PHP

| Framework/Pattern | Extractor | Artifact Types | Priority |
|-------------------|-----------|----------------|----------|
| **Laravel** | `laravel.py` | `laravel_route`, `laravel_controller`, `laravel_middleware`, `laravel_model` | High |
| **Symfony** | `symfony.py` | `symfony_route`, `symfony_controller`, `symfony_service`, `symfony_entity` | High |
| **WordPress** | `wordpress.py` | `wp_action`, `wp_filter`, `wp_shortcode`, `wp_rest_route`, `wp_hook` | High |
| **Drupal** | `drupal.py` | `drupal_hook`, `drupal_route`, `drupal_plugin` | Medium |
| **CodeIgniter** | `codeigniter.py` | `ci_controller`, `ci_model`, `ci_route` | Low |

### .NET / C#

| Framework/Pattern | Extractor | Artifact Types | Priority |
|-------------------|-----------|----------------|----------|
| **ASP.NET Core MVC** | `aspnet_mvc.py` | `aspnet_controller`, `aspnet_action`, `aspnet_route` | High |
| **ASP.NET Core Web API** | `aspnet_webapi.py` | `webapi_controller`, `webapi_endpoint`, `webapi_route_attribute` | High |
| **ASP.NET Core Minimal APIs** | `aspnet_minimal.py` | `minimal_api_endpoint`, `minimal_api_group` | High |
| **Entity Framework** | `efcore.py` | `ef_dbcontext`, `ef_entity`, `ef_relationship` | High |
| **Blazor** | `blazor.py` | `blazor_component`, `blazor_page`, `blazor_parameter` | Medium |
| **.NET Standard/Core DI** | `dotnet_di.py` | `service_registration`, `dependency_injection` | Medium |
| **SignalR** | `signalr.py` | `signalr_hub`, `signalr_method` | Medium |
| **MediatR** | `mediatr.py` | `mediatr_handler`, `mediatr_request`, `mediatr_notification` | Low |

### Java

| Framework/Pattern | Extractor | Artifact Types | Priority |
|-------------------|-----------|----------------|----------|
| **Spring Boot** | `spring_boot.py` | `spring_controller`, `spring_endpoint`, `spring_service`, `spring_repository` | High |
| **Spring MVC** | `spring_mvc.py` | `spring_request_mapping`, `spring_rest_controller` | High |
| **Spring Data JPA** | `spring_jpa.py` | `jpa_entity`, `jpa_repository`, `jpa_query` | High |
| **Jakarta EE / JAX-RS** | `jaxrs.py` | `jaxrs_resource`, `jaxrs_endpoint` | Medium |
| **Hibernate** | `hibernate.py` | `hibernate_entity`, `hibernate_mapping` | Medium |
| **Micronaut** | `micronaut.py` | `micronaut_controller`, `micronaut_endpoint` | Medium |
| **Quarkus** | `quarkus.py` | `quarkus_resource`, `quarkus_endpoint` | Medium |
| **Android** | `android.py` | `android_activity`, `android_fragment`, `android_viewmodel` | Low |

### Go

| Framework/Pattern | Extractor | Artifact Types | Priority |
|-------------------|-----------|----------------|----------|
| **net/http** | `go_http.py` | `http_handler`, `http_middleware` | High |
| **Gin** | `gin.py` | `gin_route`, `gin_handler`, `gin_middleware` | High |
| **Echo** | `echo.py` | `echo_route`, `echo_handler` | Medium |
| **Chi** | `chi.py` | `chi_route`, `chi_handler` | Medium |
| **Fiber** | `fiber.py` | `fiber_route`, `fiber_handler` | Medium |
| **GORM** | `gorm.py` | `gorm_model`, `gorm_migration` | Medium |
| **gRPC** | `go_grpc.py` | `grpc_service`, `grpc_method` | Medium |

### Rust

| Framework/Pattern | Extractor | Artifact Types | Priority |
|-------------------|-----------|----------------|----------|
| **Actix Web** | `actix.py` | `actix_route`, `actix_handler`, `actix_middleware` | High |
| **Axum** | `axum.py` | `axum_route`, `axum_handler` | High |
| **Rocket** | `rocket.py` | `rocket_route`, `rocket_handler` | Medium |
| **Diesel** | `diesel.py` | `diesel_model`, `diesel_schema` | Medium |
| **SeaORM** | `seaorm.py` | `seaorm_entity`, `seaorm_relation` | Low |
| **tonic (gRPC)** | `tonic.py` | `tonic_service`, `tonic_method` | Low |

### Ruby

| Framework/Pattern | Extractor | Artifact Types | Priority |
|-------------------|-----------|----------------|----------|
| **Rails** | `rails.py` | `rails_controller`, `rails_action`, `rails_route`, `rails_model` | High |
| **Sinatra** | `sinatra.py` | `sinatra_route` | Medium |
| **Grape** | `grape.py` | `grape_endpoint`, `grape_resource` | Low |

### JavaScript/TypeScript (Additional)

| Framework/Pattern | Extractor | Artifact Types | Priority |
|-------------------|-----------|----------------|----------|
| **Next.js** | `nextjs.py` | `nextjs_page`, `nextjs_api_route`, `nextjs_server_action` | High |
| **NestJS** | `nestjs.py` | `nest_controller`, `nest_service`, `nest_module`, `nest_guard` | High |
| **Fastify** | `fastify.py` | `fastify_route`, `fastify_plugin` | Medium |
| **Hono** | `hono.py` | `hono_route`, `hono_middleware` | Medium |
| **Vue** | `vue.py` | `vue_component`, `vue_composable` | Medium |
| **Svelte** | `svelte.py` | `svelte_component`, `svelte_store` | Medium |
| **Angular** | `angular.py` | `angular_component`, `angular_service`, `angular_module`, `angular_route` | Medium |
| **Prisma** | `prisma.py` | `prisma_model`, `prisma_relation` | Medium |
| **GraphQL** | `graphql.py` | `graphql_type`, `graphql_query`, `graphql_mutation`, `graphql_resolver` | Medium |
| **tRPC** | `trpc.py` | `trpc_router`, `trpc_procedure` | Medium |
| **Drizzle** | `drizzle.py` | `drizzle_table`, `drizzle_relation` | Low |

### Kotlin

| Framework/Pattern | Extractor | Artifact Types | Priority |
|-------------------|-----------|----------------|----------|
| **Ktor** | `ktor.py` | `ktor_route`, `ktor_handler` | Medium |
| **Spring (Kotlin)** | (use spring extractors) | - | - |
| **Jetpack Compose** | `compose.py` | `compose_component`, `compose_viewmodel` | Low |

### Swift

| Framework/Pattern | Extractor | Artifact Types | Priority |
|-------------------|-----------|----------------|----------|
| **Vapor** | `vapor.py` | `vapor_route`, `vapor_controller` | Medium |
| **SwiftUI** | `swiftui.py` | `swiftui_view`, `swiftui_viewmodel` | Low |

### SQL

| Framework/Pattern | Extractor | Artifact Types | Priority |
|-------------------|-----------|----------------|----------|
| **DDL Statements** | `sql_ddl.py` | `sql_table`, `sql_view`, `sql_index`, `sql_constraint` | High |
| **Stored Procedures** | `sql_procedures.py` | `sql_procedure`, `sql_function`, `sql_trigger` | High |
| **Queries** | `sql_queries.py` | `sql_query`, `sql_cte` | Medium |
| **Migrations** | `sql_migrations.py` | `sql_migration` (detect Flyway, Liquibase, etc.) | Medium |
| **PostgreSQL** | `postgres.py` | `pg_extension`, `pg_type`, `pg_policy` (RLS) | Low |
| **MySQL** | `mysql.py` | `mysql_event`, `mysql_partition` | Low |

> **Note**: SQL parsing can use tree-sitter-sql, but may also benefit from specialized SQL parsers like `sqlglot` or `sqlparse` for dialect-aware extraction.

### Jupyter Notebooks (`.ipynb`)

| Pattern | Extractor | Artifact Types | Priority |
|---------|-----------|----------------|----------|
| **Code Cells** | `jupyter.py` | `notebook_code_cell` | High |
| **Markdown Cells** | `jupyter.py` | `notebook_markdown_cell` | High |
| **Functions/Classes** | `jupyter.py` | `notebook_function`, `notebook_class` | High |
| **Magic Commands** | `jupyter.py` | `notebook_magic` (`%pip`, `%%sql`, etc.) | Medium |
| **Imports** | `jupyter.py` | `notebook_imports` | Medium |
| **Outputs** | `jupyter.py` | `notebook_output` (optional, for executed notebooks) | Low |

> **Note**: Jupyter notebooks are JSON files with a specific structure. The extractor should:
> 1. Parse the `.ipynb` JSON structure
> 2. Extract each cell as a potential artifact
> 3. For Python code cells, optionally run tree-sitter to extract functions/classes
> 4. Preserve cell execution order and cell metadata
> 5. Handle multi-language kernels (Python, R, Julia, SQL)

### Data Science / ML

| Framework/Pattern | Extractor | Artifact Types | Priority |
|-------------------|-----------|----------------|----------|
| **scikit-learn** | `sklearn.py` | `sklearn_pipeline`, `sklearn_model` | Medium |
| **PyTorch** | `pytorch.py` | `pytorch_model`, `pytorch_dataset`, `pytorch_trainer` | Medium |
| **TensorFlow/Keras** | `tensorflow.py` | `tf_model`, `keras_layer`, `keras_callback` | Medium |
| **Hugging Face** | `huggingface.py` | `hf_model`, `hf_tokenizer`, `hf_trainer` | Medium |
| **MLflow** | `mlflow.py` | `mlflow_experiment`, `mlflow_run` | Low |
| **DVC** | `dvc.py` | `dvc_pipeline`, `dvc_stage` | Low |

### Configuration / Schema Files

| File Type | Extractor | Artifact Types | Priority |
|-----------|-----------|----------------|----------|
| **OpenAPI/Swagger** | `openapi.py` | `openapi_path`, `openapi_schema`, `openapi_operation` | High |
| **GraphQL SDL** | `graphql_sdl.py` | `graphql_type`, `graphql_query`, `graphql_mutation` | High |
| **Protobuf** | `protobuf.py` | `proto_message`, `proto_service`, `proto_rpc` | Medium |
| **Terraform** | `terraform.py` | `tf_resource`, `tf_module`, `tf_variable`, `tf_output` | Medium |
| **Kubernetes YAML** | `kubernetes.py` | `k8s_deployment`, `k8s_service`, `k8s_configmap` | Medium |
| **Docker Compose** | `docker_compose.py` | `compose_service`, `compose_volume`, `compose_network` | Low |

---

## Language Detection Additions

The `_detect_language()` method in `extractor.py` needs to be extended:

```python
def _detect_language(self, file_path: str) -> Optional[str]:
    ext = Path(file_path).suffix.lower()
    
    # Current
    if ext in (".js", ".mjs", ".cjs"):
        return "javascript"
    elif ext == ".ts":
        return "typescript"
    elif ext in (".jsx", ".tsx"):
        return "tsx"
    
    # Suggested additions
    elif ext == ".py":
        return "python"
    elif ext == ".php":
        return "php"
    elif ext == ".cs":
        return "c_sharp"
    elif ext == ".java":
        return "java"
    elif ext == ".go":
        return "go"
    elif ext == ".rs":
        return "rust"
    elif ext == ".rb":
        return "ruby"
    elif ext == ".kt":
        return "kotlin"
    elif ext == ".swift":
        return "swift"
    elif ext == ".vue":
        return "vue"
    elif ext == ".svelte":
        return "svelte"
    
    # SQL
    elif ext == ".sql":
        return "sql"
    
    # Notebooks (special handling - JSON structure)
    elif ext == ".ipynb":
        return "jupyter"  # Custom handler, not tree-sitter
    
    # Config/Schema files
    elif ext in (".proto",):
        return "protobuf"
    elif ext in (".tf", ".tfvars"):
        return "hcl"  # Terraform
    elif ext == ".graphql":
        return "graphql"
    
    return None
```

---

## Implementation Priority

### Phase 1: High-Impact Languages (Python, PHP, .NET, Java)

1. **Python**: Flask, FastAPI, Django, Pydantic
2. **PHP**: Laravel, Symfony, WordPress
3. **.NET**: ASP.NET Core MVC/Web API, Entity Framework
4. **Java**: Spring Boot, Spring MVC, Spring Data JPA

### Phase 2: Data & Notebooks

5. **SQL**: DDL statements, stored procedures, views
6. **Jupyter Notebooks**: Code cells, functions/classes, markdown
7. **OpenAPI/GraphQL**: API schema definitions

### Phase 3: Additional JS/TS Frameworks

8. **Next.js**: Pages, API routes, Server Actions
9. **NestJS**: Controllers, Services, Modules
10. **Vue/Svelte/Angular**: Components

### Phase 4: Systems Languages

11. **Go**: net/http, Gin, Echo
12. **Rust**: Actix, Axum

### Phase 5: Infrastructure & ML

13. **Terraform**: Resources, modules, variables
14. **Kubernetes**: Deployments, services, configs
15. **PyTorch/TensorFlow**: Model definitions

### Phase 6: Other Languages

16. **Ruby**: Rails
17. **Kotlin**: Ktor
18. **Swift**: Vapor

---

## Notes

### Extraction Patterns by Category

**Routes/Endpoints**:
- Decorator-based: `@app.route()`, `@GetMapping()`, `@Route()`
- Method-based: `app.get()`, `router.post()`
- Attribute-based: `[HttpGet]`, `[Route("api/...")]`
- Convention-based: Rails resource routing, Next.js file-based routing

**Components/Views**:
- Function components: `export function Component()`
- Class components: `class Component extends React.Component`
- SFC: `.vue`, `.svelte` files

**Schemas/Models**:
- ORM models: `class User(Base)`, `@Entity`
- Validation schemas: `z.object()`, Pydantic models
- Database schemas: Prisma schema, Drizzle tables

**Services/Dependencies**:
- DI registration: `services.AddScoped<T>()`
- Injectable classes: `@Injectable()`, `@Service`

---

## Contributing

When adding a new extractor:

1. Create the extractor in `src/ragchunk/extract/ast/extractors/`
2. Implement `ASTArtifactExtractor` interface
3. Register in `registry.py`
4. Add language detection if needed
5. Add test fixtures in `tests/fixtures/ast/`
6. Update this document

