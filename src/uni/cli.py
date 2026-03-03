"""
Enhanced UNI CLI

Full-featured CLI with all YOLO additions.
"""

import os
import sys
from pathlib import Path
from typing import Optional

import click

from uni.engine import UniEngine
from uni.llm import LLMConfig
from uni.types import UniParseError, UniValidationError
from uni.exporter import Exporter
from uni.templates import TemplateManager, list_templates_cli, render_template_cli
from uni.repl import start_repl
from uni.watch import UniWatchMode, BatchWatcher
from uni.server import app
from uni.observability import (
    ExecutionHistory,
    ConstraintVisualizer,
    UniLogger,
)


@click.group()
@click.version_option(version="0.2.0")
@click.option("--verbose", "-v", is_flag=True, help="Verbose output")
@click.option("--api-key", envvar="KIMI_API_KEY", help="API key")
@click.pass_context
def cli(ctx, verbose, api_key):
    """UNI - Universal Neural Interface CLI v0.2"""
    ctx.ensure_object(dict)
    ctx.obj["verbose"] = verbose
    ctx.obj["api_key"] = api_key


@cli.command()
@click.argument("document", type=click.Path(exists=True))
@click.pass_context
def validate(ctx, document):
    """Validate a UNI document."""
    with open(document, "r") as f:
        content = f.read()

    engine = UniEngine()

    try:
        parsed = engine.parse_document(content)
        engine.validate_document(parsed)
        click.echo(click.style("✅ Document is valid", fg="green"))

    except UniParseError as e:
        click.echo(click.style(f"❌ Parse error: {e}", fg="red"), err=True)
        sys.exit(1)

    except UniValidationError as e:
        click.echo(click.style(f"❌ Validation error: {e}", fg="red"), err=True)
        sys.exit(1)


@cli.command()
@click.argument("document", type=click.Path(exists=True))
@click.option("--output", "-o", type=click.Path(), help="Output file")
@click.option("--model", default="moonshot-v1-8k", help="Model to use")
@click.option("--append-result", is_flag=True, help="Append RESULT to document")
@click.option("--stream", is_flag=True, help="Stream output")
@click.option("--verbose", "-v", is_flag=True, help="Verbose output")
@click.pass_context
def execute(ctx, document, output, model, append_result, stream, verbose):
    """Execute a UNI document."""
    api_key = ctx.obj.get("api_key") or os.environ.get("KIMI_API_KEY")

    if not api_key:
        click.echo(click.style("❌ API key required", fg="red"), err=True)
        sys.exit(1)

    with open(document, "r") as f:
        content = f.read()

    llm_config = LLMConfig(api_key=api_key, model=model)
    engine = UniEngine(llm_config)

    try:
        parsed = engine.parse_document(content)
        engine.validate_document(parsed)

        click.echo(click.style("✅ Document valid, executing...", fg="green"))

        executed = engine.execute_document(parsed)

        # Visualize constraints
        if verbose:
            viz = ConstraintVisualizer.visualize_text(
                executed.result.constraints_report
            )
            click.echo(viz)

        result_text = engine.format_result_block(executed)

        if append_result:
            with open(document, "a") as f:
                f.write("\n\n")
                f.write(result_text)
            click.echo(click.style(f"✅ RESULT appended to {document}", fg="green"))

        elif output:
            with open(output, "w") as f:
                f.write(result_text)
            click.echo(click.style(f"✅ RESULT written to {output}", fg="green"))

        else:
            click.echo("\n" + result_text)

    except Exception as e:
        click.echo(click.style(f"❌ Error: {e}", fg="red"), err=True)
        sys.exit(1)


@cli.command()
@click.argument("document", type=click.Path(exists=True))
def parse(document):
    """Parse and display document structure."""
    with open(document, "r") as f:
        content = f.read()

    engine = UniEngine()

    try:
        parsed = engine.parse_document(content)

        click.echo(click.style("📋 Document Structure:", fg="blue", bold=True))
        click.echo(f"  ID: {parsed.meta.id}")
        click.echo(f"  Version: {parsed.meta.uni_version}")
        click.echo(f"  Task Type: {parsed.meta.task_type.value}")
        click.echo(f"  Goal: {parsed.intent.goal}")
        click.echo(f"  Constraints: {len(parsed.constraints.constraints)}")
        click.echo(f"  Data Items: {len(parsed.data.items)}")
        click.echo(f"  Output Format: {parsed.output_schema.format.value}")

    except UniParseError as e:
        click.echo(click.style(f"❌ Parse error: {e}", fg="red"), err=True)
        sys.exit(1)


@cli.command()
@click.argument("document", type=click.Path(exists=True))
@click.option(
    "--format",
    "-f",
    default="json",
    type=click.Choice(["json", "yaml", "markdown", "html"]),
)
@click.option("--output", "-o", type=click.Path(), help="Output file")
def export(document, format, output):
    """Export document to various formats."""
    with open(document, "r") as f:
        content = f.read()

    engine = UniEngine()
    parsed = engine.parse_document(content)

    if format == "json":
        result = Exporter.to_json(parsed)
    elif format == "yaml":
        result = Exporter.to_yaml(parsed)
    elif format == "markdown":
        result = Exporter.to_markdown(parsed)
    elif format == "html":
        result = Exporter.to_html(parsed)

    if output:
        with open(output, "w") as f:
            f.write(result)
        click.echo(click.style(f"✅ Exported to {output}", fg="green"))
    else:
        click.echo(result)


@cli.group()
def template():
    """Template management commands."""
    pass


@template.command("list")
def list_templates():
    """List available templates."""
    list_templates_cli()


@template.command("render")
@click.argument("name")
@click.option("--output", "-o", type=click.Path(), help="Output file")
@click.option("--var", multiple=True, help="Template variables (key=value)")
def render_template(name, output, var):
    """Render a template."""
    manager = TemplateManager()

    # Parse variables
    variables = {}
    for v in var:
        if "=" in v:
            key, value = v.split("=", 1)
            variables[key] = value

    content = manager.render_template(name, variables)

    if content:
        if output:
            with open(output, "w") as f:
                f.write(content)
            click.echo(click.style(f"✅ Template rendered to {output}", fg="green"))
        else:
            click.echo(content)
    else:
        click.echo(click.style(f"❌ Template '{name}' not found", fg="red"), err=True)


@cli.command()
def interactive():
    """Start interactive REPL mode."""
    start_repl()


@cli.command()
@click.argument("document", type=click.Path(exists=True))
@click.option("--api-key", envvar="KIMI_API_KEY", help="API key")
def watch(document, api_key):
    """Watch document for changes and auto-execute."""
    if not api_key:
        click.echo(click.style("❌ API key required", fg="red"), err=True)
        sys.exit(1)

    watcher = UniWatchMode(document, api_key)
    watcher.run()


@cli.command()
@click.argument("directory", type=click.Path(exists=True))
@click.option("--pattern", default="*.uni", help="File pattern to watch")
@click.option("--api-key", envvar="KIMI_API_KEY", help="API key")
def watch_batch(directory, pattern, api_key):
    """Watch directory for UNI files."""
    if not api_key:
        click.echo(click.style("❌ API key required", fg="red"), err=True)
        sys.exit(1)

    watcher = BatchWatcher(directory, api_key, pattern)
    watcher.run()


@cli.command()
@click.option("--host", default="0.0.0.0", help="Host to bind")
@click.option("--port", default=8000, help="Port to listen on")
@click.option("--reload", is_flag=True, help="Auto-reload on changes")
def server(host, port, reload):
    """Start HTTP API server."""
    import uvicorn

    click.echo(f"🚀 Starting UNI API server on {host}:{port}")
    uvicorn.run(app, host=host, port=port, reload=reload)


@cli.command()
@click.argument("directory", type=click.Path(exists=True))
@click.option("--output", "-o", type=click.Path(), help="Output directory")
@click.option(
    "--format",
    "-f",
    default="json",
    type=click.Choice(["json", "yaml", "markdown", "html"]),
)
@click.option("--api-key", envvar="KIMI_API_KEY", help="API key")
def batch(directory, output, format, api_key):
    """Process all UNI files in directory."""
    if not api_key:
        click.echo(click.style("❌ API key required", fg="red"), err=True)
        sys.exit(1)

    from uni.exporter import BatchExporter

    llm_config = LLMConfig(api_key=api_key)
    engine = UniEngine(llm_config)

    documents = []
    path = Path(directory)

    for file in path.glob("*.uni"):
        click.echo(f"Processing {file.name}...")

        with open(file) as f:
            content = f.read()

        try:
            parsed = engine.parse_document(content)
            engine.validate_document(parsed)
            executed = engine.execute_document(parsed)
            documents.append((file.stem, executed))
        except Exception as e:
            click.echo(click.style(f"  ❌ Error: {e}", fg="red"))

    # Export batch
    if output:
        BatchExporter.export_batch(documents, format, output)
    else:
        click.echo(f"\n✅ Processed {len(documents)} documents")


@cli.command()
def history():
    """Show execution history."""
    hist = ExecutionHistory()
    stats = hist.get_stats()

    click.echo(click.style("📊 Execution History:", fg="blue", bold=True))
    click.echo(f"  Total executions: {stats['total_executions']}")
    click.echo(f"  Successful: {stats['successful']}")
    click.echo(f"  Failed: {stats['failed']}")
    click.echo(f"  Avg latency: {stats['avg_latency_ms']:.2f}ms")

    recent = hist.get_recent(5)
    if recent:
        click.echo("\nRecent executions:")
        for rec in recent:
            status = "✅" if rec.metrics.success else "❌"
            click.echo(f"  {status} {rec.document_id} ({rec.timestamp})")


@cli.command()
@click.argument("prompt")
@click.option(
    "--output", "-o", type=click.Path(), help="Output file for generated UNI document"
)
@click.option(
    "--execute", "-e", is_flag=True, help="Execute the generated document immediately"
)
@click.option("--show", "-s", is_flag=True, help="Show the generated document")
@click.pass_context
def generate(ctx, prompt, output, execute, show):
    """Generate a UNI document from a simple prompt."""
    api_key = ctx.obj.get("api_key") or os.environ.get("KIMI_API_KEY")

    if not api_key:
        click.echo(
            click.style("❌ API key required for generation", fg="red"), err=True
        )
        sys.exit(1)

    click.echo(click.style("🎯 Prompt to UNI Converter", fg="blue", bold=True))
    click.echo(f"Prompt: {prompt}\n")

    try:
        from uni.llm import LLMConfig
        from uni.prompt_generator import AutoUNIExecutor

        llm_config = LLMConfig(api_key=api_key)
        executor = AutoUNIExecutor(llm_config)

        # Générer et optionnellement exécuter
        result = executor.execute(prompt, execute=execute)

        if result["success"]:
            # Afficher le document généré
            if show or not output:
                click.echo(click.style("\n📄 Generated UNI Document:", fg="green"))
                click.echo("=" * 60)
                click.echo(result["uni_document"])
                click.echo("=" * 60)

            # Sauvegarder dans un fichier
            if output:
                with open(output, "w") as f:
                    f.write(result["uni_document"])
                click.echo(click.style(f"\n✅ Document saved to {output}", fg="green"))

            # Afficher le résultat d'exécution
            if execute and result["execution_result"]:
                click.echo(click.style("\n⚡ Execution Result:", fg="blue"))
                if "error" in result["execution_result"]:
                    click.echo(
                        click.style(
                            f"Error: {result['execution_result']['error']}", fg="red"
                        )
                    )
                else:
                    click.echo(f"Output: {result['execution_result'].get('output')}")
                    click.echo(
                        f"Confidence: {result['execution_result'].get('confidence')}"
                    )
        else:
            click.echo(click.style("\n❌ Generation failed", fg="red"))
            if result.get("parse_error"):
                click.echo(f"Parse error: {result['parse_error']}")
            if result.get("validation_error"):
                click.echo(f"Validation error: {result['validation_error']}")
            sys.exit(1)

    except Exception as e:
        click.echo(click.style(f"❌ Error: {e}", fg="red"), err=True)
        sys.exit(1)


def main():
    """Entry point."""
    cli()
