"""Command line interface for UpdateScout."""

import json
from typing import Optional

import httpx
import typer
from rich.console import Console
from rich.table import Table

app = typer.Typer(
    name="updatescout",
    help="UpdateScout CLI - Monitor release notes and get notified of changes",
)
console = Console()

DEFAULT_API_URL = "http://localhost:8000"


def get_api_url() -> str:
    """Get API URL from environment or default."""
    import os

    return os.environ.get("UPDATESCOUT_API_URL", DEFAULT_API_URL)


@app.command("add")
def add_monitor(
    url: str = typer.Option(..., "--url", "-u", help="URL to monitor"),
    company: str = typer.Option(..., "--company", "-c", help="Company name"),
    product: str = typer.Option(..., "--product", "-p", help="Product name"),
    interest: str = typer.Option(..., "--interest", "-i", help="What you're interested in"),
    email: str = typer.Option(..., "--email", "-e", help="Your email address"),
    api_url: str = typer.Option(None, "--api", help="API URL"),
):
    """Add a new monitor."""
    api = api_url or get_api_url()

    try:
        response = httpx.post(
            f"{api}/api/monitors",
            json={
                "url": url,
                "company_name": company,
                "product_name": product,
                "interest_description": interest,
                "user_email": email,
            },
            timeout=30.0,
        )
        response.raise_for_status()
        data = response.json()
        console.print(f"[green]Monitor created with ID: {data['id']}[/green]")
    except httpx.HTTPError as e:
        console.print(f"[red]Error: {e}[/red]")
        raise typer.Exit(1)


@app.command("list")
def list_monitors(
    active_only: bool = typer.Option(False, "--active", "-a", help="Show only active monitors"),
    api_url: str = typer.Option(None, "--api", help="API URL"),
):
    """List all monitors."""
    api = api_url or get_api_url()

    try:
        response = httpx.get(
            f"{api}/api/monitors",
            params={"active_only": active_only},
            timeout=30.0,
        )
        response.raise_for_status()
        monitors = response.json()

        if not monitors:
            console.print("[yellow]No monitors found[/yellow]")
            return

        table = Table(title="Monitors")
        table.add_column("ID", style="cyan")
        table.add_column("Company")
        table.add_column("Product")
        table.add_column("URL")
        table.add_column("Active", style="green")
        table.add_column("Last Checked")

        for m in monitors:
            table.add_row(
                str(m["id"]),
                m["company_name"],
                m["product_name"],
                m["url"][:50] + "..." if len(m["url"]) > 50 else m["url"],
                "Yes" if m["active"] else "No",
                m["last_checked"] or "Never",
            )

        console.print(table)
    except httpx.HTTPError as e:
        console.print(f"[red]Error: {e}[/red]")
        raise typer.Exit(1)


@app.command("check")
def check_now(
    monitor_id: int = typer.Argument(..., help="Monitor ID to check"),
    api_url: str = typer.Option(None, "--api", help="API URL"),
):
    """Trigger an immediate check for a monitor."""
    api = api_url or get_api_url()

    try:
        response = httpx.post(
            f"{api}/api/monitors/{monitor_id}/check",
            timeout=30.0,
        )
        response.raise_for_status()
        data = response.json()
        console.print(f"[green]{data['message']}[/green]")
    except httpx.HTTPStatusError as e:
        if e.response.status_code == 404:
            console.print(f"[red]Monitor {monitor_id} not found[/red]")
        else:
            console.print(f"[red]Error: {e}[/red]")
        raise typer.Exit(1)


@app.command("changes")
def list_changes(
    monitor_id: Optional[int] = typer.Option(None, "--monitor", "-m", help="Filter by monitor ID"),
    unread: bool = typer.Option(False, "--unread", "-u", help="Show only unread changes"),
    api_url: str = typer.Option(None, "--api", help="API URL"),
):
    """List detected changes."""
    api = api_url or get_api_url()

    try:
        params = {}
        if monitor_id:
            params["monitor_id"] = monitor_id
        if unread:
            params["unread_only"] = True

        response = httpx.get(
            f"{api}/api/changes",
            params=params,
            timeout=30.0,
        )
        response.raise_for_status()
        data = response.json()

        if not data["changes"]:
            console.print("[yellow]No changes found[/yellow]")
            return

        table = Table(title=f"Changes ({data['total']} total)")
        table.add_column("ID", style="cyan")
        table.add_column("Company")
        table.add_column("Product")
        table.add_column("Summary")
        table.add_column("Score", style="yellow")
        table.add_column("Read")

        for c in data["changes"]:
            summary = c["summary"][:60] + "..." if len(c["summary"]) > 60 else c["summary"]
            table.add_row(
                str(c["id"]),
                c["company_name"],
                c["product_name"],
                summary,
                f"{c['relevance_score']:.0%}",
                "Yes" if c["read"] else "No",
            )

        console.print(table)
    except httpx.HTTPError as e:
        console.print(f"[red]Error: {e}[/red]")
        raise typer.Exit(1)


@app.command("read")
def mark_read(
    change_id: int = typer.Argument(..., help="Change ID to mark as read"),
    api_url: str = typer.Option(None, "--api", help="API URL"),
):
    """Mark a change as read."""
    api = api_url or get_api_url()

    try:
        response = httpx.put(
            f"{api}/api/changes/{change_id}/read",
            timeout=30.0,
        )
        response.raise_for_status()
        console.print(f"[green]Change {change_id} marked as read[/green]")
    except httpx.HTTPStatusError as e:
        if e.response.status_code == 404:
            console.print(f"[red]Change {change_id} not found[/red]")
        else:
            console.print(f"[red]Error: {e}[/red]")
        raise typer.Exit(1)


@app.command("delete")
def delete_monitor(
    monitor_id: int = typer.Argument(..., help="Monitor ID to delete"),
    force: bool = typer.Option(False, "--force", "-f", help="Skip confirmation"),
    api_url: str = typer.Option(None, "--api", help="API URL"),
):
    """Delete a monitor."""
    api = api_url or get_api_url()

    if not force:
        confirm = typer.confirm(f"Are you sure you want to delete monitor {monitor_id}?")
        if not confirm:
            raise typer.Abort()

    try:
        response = httpx.delete(
            f"{api}/api/monitors/{monitor_id}",
            timeout=30.0,
        )
        response.raise_for_status()
        console.print(f"[green]Monitor {monitor_id} deleted[/green]")
    except httpx.HTTPStatusError as e:
        if e.response.status_code == 404:
            console.print(f"[red]Monitor {monitor_id} not found[/red]")
        else:
            console.print(f"[red]Error: {e}[/red]")
        raise typer.Exit(1)


@app.command("status")
def system_status(
    api_url: str = typer.Option(None, "--api", help="API URL"),
):
    """Show system status."""
    api = api_url or get_api_url()

    try:
        response = httpx.get(f"{api}/api/status", timeout=30.0)
        response.raise_for_status()
        data = response.json()

        console.print("\n[bold]UpdateScout Status[/bold]\n")
        console.print(f"Status: [green]{data['status']}[/green]")
        console.print(f"LLM Provider: {data['llm_provider']}")
        console.print(f"Monitors: {data['monitors_count']} ({data['active_monitors']} active)")
        console.print(f"Changes: {data['changes_count']} ({data['unread_changes']} unread)")
        if data["last_check"]:
            console.print(f"Last Check: {data['last_check']}")
        console.print()
    except httpx.HTTPError as e:
        console.print(f"[red]Error connecting to API: {e}[/red]")
        raise typer.Exit(1)


def main():
    """Entry point for CLI."""
    app()


if __name__ == "__main__":
    main()
