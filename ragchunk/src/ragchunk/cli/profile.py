"""Profile generation CLI."""

import json
from pathlib import Path
from typing import Optional

import typer

try:
    import yaml
except ImportError:
    yaml = None  # type: ignore

from ragchunk.core.semantic_profile import ArtifactDefinition, SemanticProfile

app = typer.Typer(help="Semantic profile management")


def detect_repo_type(repo_root: Path) -> str:
    """
    Detect repository type from structure.

    Args:
        repo_root: Repository root

    Returns:
        Repository type: 'api-ts', 'react', or 'mixed'
    """
    package_json = repo_root / "package.json"
    has_react = False
    has_api = False

    # Check package.json
    if package_json.exists():
        try:
            with open(package_json, "r") as f:
                data = json.load(f)
                deps = {**data.get("dependencies", {}), **data.get("devDependencies", {})}

                # Check for React
                if any("react" in dep.lower() for dep in deps):
                    has_react = True

                # Check for API frameworks
                if any(
                    dep in deps
                    for dep in ["express", "fastify", "koa", "hapi", "nestjs", "fastapi"]
                ):
                    has_api = True
        except Exception:
            pass

    # Check file patterns
    ts_files = list(repo_root.rglob("*.ts"))
    tsx_files = list(repo_root.rglob("*.tsx"))
    jsx_files = list(repo_root.rglob("*.jsx"))

    if tsx_files or jsx_files:
        has_react = True

    # Check for route files
    route_files = list(repo_root.rglob("*route*.ts")) + list(repo_root.rglob("*route*.js"))
    if route_files:
        has_api = True

    if has_react and has_api:
        return "mixed"
    elif has_react:
        return "react"
    elif has_api:
        return "api-ts"
    else:
        return "api-ts"  # Default


def generate_profile(repo_type: str, repo_root: Path) -> SemanticProfile:
    """
    Generate semantic profile for repository type.

    Args:
        repo_type: Repository type
        repo_root: Repository root

    Returns:
        SemanticProfile instance
    """
    artifacts = []

    if repo_type in ("api-ts", "mixed"):
        # API artifacts
        artifacts.extend(
            [
                ArtifactDefinition(
                    artifact_type="express_route",
                    atomic=True,
                    boost=2.0,
                    file_patterns=["**/routes/**", "**/*route*.ts", "**/*route*.js"],
                ),
                ArtifactDefinition(
                    artifact_type="handler_function",
                    atomic=True,
                    boost=1.5,
                ),
                ArtifactDefinition(
                    artifact_type="schema_definition",
                    atomic=True,
                    boost=1.8,
                ),
                ArtifactDefinition(
                    artifact_type="middleware_block",
                    atomic=True,
                    boost=1.2,
                ),
            ]
        )

    if repo_type in ("react", "mixed"):
        # React artifacts
        artifacts.extend(
            [
                ArtifactDefinition(
                    artifact_type="component",
                    atomic=True,
                    boost=2.0,
                    file_patterns=["**/*.tsx", "**/*.jsx"],
                ),
                ArtifactDefinition(
                    artifact_type="hook",
                    atomic=True,
                    boost=1.8,
                    file_patterns=["**/hooks/**", "**/use*.ts", "**/use*.tsx"],
                ),
                ArtifactDefinition(
                    artifact_type="page_module",
                    atomic=True,
                    boost=2.5,
                    file_patterns=["**/page.tsx", "**/page.ts", "**/pages/**"],
                ),
                ArtifactDefinition(
                    artifact_type="store_definition",
                    atomic=True,
                    boost=1.5,
                    file_patterns=["**/store/**", "**/*store*.ts"],
                ),
            ]
        )

    return SemanticProfile(
        repo_type=repo_type,
        artifacts=artifacts,
        atomicity_rules={art.artifact_type: art.atomic for art in artifacts},
        pooling_defaults={art.artifact_type: art.boost for art in artifacts if art.boost},
    )


@app.command()
def init(
    repo_type: Optional[str] = typer.Option(
        None, "--repo-type", help="Repository type (api-ts, react, mixed). Auto-detected if not provided."
    ),
    output: Optional[str] = typer.Option(
        None, "--output", "-o", help="Output file path (default: .rag/semantic-profile.yaml)"
    ),
    repo_root: str = typer.Option(".", "--repo-root", help="Repository root directory"),
):
    """Generate a semantic profile for the repository."""
    repo_path = Path(repo_root).resolve()

    if not repo_path.exists():
        typer.echo(f"Error: Repository root does not exist: {repo_path}")
        raise typer.Exit(1)

    # Detect repo type if not provided
    if not repo_type:
        repo_type = detect_repo_type(repo_path)
        typer.echo(f"Detected repository type: {repo_type}")

    # Generate profile
    profile = generate_profile(repo_type, repo_path)

    # Determine output path
    if output:
        output_path = Path(output)
    else:
        output_path = repo_path / ".rag" / "semantic-profile.yaml"
        output_path.parent.mkdir(parents=True, exist_ok=True)

    # Write profile
    if yaml is None:
        typer.echo("Error: PyYAML is required to generate YAML profiles. Install with: pip install pyyaml")
        raise typer.Exit(1)

    with open(output_path, "w") as f:
        yaml.dump(profile.model_dump(exclude_none=True), f, default_flow_style=False, sort_keys=False)

    typer.echo(f"Generated semantic profile: {output_path}")
    typer.echo(f"  Repository type: {repo_type}")
    typer.echo(f"  Artifact types: {len(profile.artifacts)}")

