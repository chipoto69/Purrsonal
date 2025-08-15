#!/usr/bin/env python3
"""
Remote Browser Agent Client

Use this on your local machine to send browsing tasks to the remote agents.
"""
import asyncio
import json
import sys
from typing import Optional, List
import httpx
import click
from rich.console import Console
from rich.table import Table
from rich.json import JSON
from rich.progress import Progress

console = Console()


class BrowserClient:
    def __init__(self, base_url: str = "http://localhost:8765", api_key: Optional[str] = None):
        self.base_url = base_url.rstrip('/')
        self.headers = {"Content-Type": "application/json"}
        if api_key:
            self.headers["Authorization"] = f"Bearer {api_key}"
    
    async def fetch(self, url: str, render_js: bool = False, screenshot: bool = False, 
                   analyze: bool = True) -> dict:
        """Fetch a URL using the remote browser agents."""
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                f"{self.base_url}/mcp/fetch",
                headers=self.headers,
                json={
                    "url": url,
                    "render_js": render_js,
                    "screenshot": screenshot,
                    "analyze": analyze
                }
            )
            response.raise_for_status()
            return response.json()
    
    async def health_check(self) -> bool:
        """Check if the remote server is healthy."""
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(f"{self.base_url}/healthz")
                return response.status_code == 200
        except:
            return False


@click.group()
@click.option('--server', '-s', default='http://localhost:8765', 
              help='Remote server URL (use with SSH tunnel)')
@click.option('--api-key', '-k', envvar='BROWSER_API_KEY',
              help='API key for authentication')
@click.pass_context
def cli(ctx, server, api_key):
    """Remote Browser Agent Client"""
    ctx.obj = BrowserClient(server, api_key)


@cli.command()
@click.pass_obj
async def health(client):
    """Check server health"""
    if await client.health_check():
        console.print("[green]✅ Server is healthy![/green]")
    else:
        console.print("[red]❌ Server is not responding[/red]")
        sys.exit(1)


@cli.command()
@click.argument('url')
@click.option('--js/--no-js', default=False, help='Enable JavaScript rendering')
@click.option('--screenshot/--no-screenshot', default=False, help='Capture screenshot')
@click.option('--analyze/--no-analyze', default=True, help='Run analysis')
@click.option('--output', '-o', help='Save output to file')
@click.pass_obj
async def fetch(client, url, js, screenshot, analyze, output):
    """Fetch and analyze a URL"""
    with Progress() as progress:
        task = progress.add_task("[cyan]Fetching URL...", total=None)
        
        try:
            result = await client.fetch(url, js, screenshot, analyze)
            progress.update(task, completed=True)
            
            # Display results
            console.print(f"\n[bold green]✅ Fetched:[/bold green] {url}")
            
            if 'metadata' in result:
                meta = result['metadata']
                
                # Show timing
                if 'fetch_time_ms' in meta:
                    console.print(f"[dim]Fetch time: {meta['fetch_time_ms']}ms[/dim]")
                
                # Show analysis summary
                if 'analysis' in meta and meta['analysis']:
                    analysis = meta['analysis']
                    
                    if analysis.get('summary'):
                        console.print(f"\n[bold]Summary:[/bold]\n{analysis['summary'][:200]}...")
                    
                    if analysis.get('entities'):
                        console.print(f"\n[bold]Entities Found:[/bold]")
                        for entity_type, entities in analysis['entities'].items():
                            if entities:
                                console.print(f"  {entity_type}: {len(entities)} found")
                    
                    if analysis.get('key_points'):
                        console.print(f"\n[bold]Key Points:[/bold]")
                        for point in analysis['key_points'][:3]:
                            console.print(f"  • {point}")
            
            # Save output if requested
            if output:
                with open(output, 'w') as f:
                    json.dump(result, f, indent=2)
                console.print(f"\n[green]Output saved to {output}[/green]")
                
        except httpx.HTTPStatusError as e:
            console.print(f"[red]Error: {e.response.status_code} - {e.response.text}[/red]")
            sys.exit(1)
        except Exception as e:
            console.print(f"[red]Error: {str(e)}[/red]")
            sys.exit(1)


@cli.command()
@click.argument('urls', nargs=-1, required=True)
@click.option('--js/--no-js', default=False, help='Enable JavaScript rendering')
@click.option('--concurrent', '-c', default=3, help='Concurrent requests')
@click.pass_obj
async def batch(client, urls, js, concurrent):
    """Fetch multiple URLs in parallel"""
    
    async def fetch_one(url):
        try:
            return await client.fetch(url, render_js=js), None
        except Exception as e:
            return None, str(e)
    
    # Create tasks with semaphore for concurrency control
    sem = asyncio.Semaphore(concurrent)
    
    async def fetch_with_sem(url):
        async with sem:
            return url, await fetch_one(url)
    
    # Fetch all URLs
    tasks = [fetch_with_sem(url) for url in urls]
    
    with Progress() as progress:
        task = progress.add_task("[cyan]Fetching URLs...", total=len(urls))
        
        results = []
        for coro in asyncio.as_completed(tasks):
            url, (result, error) = await coro
            results.append((url, result, error))
            progress.advance(task)
    
    # Display results table
    table = Table(title="Batch Fetch Results")
    table.add_column("URL", style="cyan")
    table.add_column("Status", style="green")
    table.add_column("Summary", style="dim")
    
    for url, result, error in results:
        if error:
            table.add_row(url, "[red]Failed[/red]", f"[red]{error}[/red]")
        else:
            summary = "No analysis"
            if result and 'metadata' in result:
                analysis = result['metadata'].get('analysis', {})
                if analysis.get('summary'):
                    summary = analysis['summary'][:50] + "..."
            table.add_row(url, "[green]Success[/green]", summary)
    
    console.print(table)


@cli.command()
@click.argument('pattern')
@click.option('--depth', '-d', default=2, help='Crawl depth')
@click.option('--max-pages', '-m', default=10, help='Maximum pages to crawl')
@click.pass_obj
async def crawl(client, pattern, depth, max_pages):
    """Crawl websites matching a pattern (coming soon)"""
    console.print("[yellow]⚠️  Crawl feature not yet implemented[/yellow]")
    console.print(f"Would crawl: {pattern} to depth {depth}, max {max_pages} pages")


@cli.command()
@click.pass_obj
def tunnel(client):
    """Show SSH tunnel command for remote access"""
    console.print("[bold]SSH Tunnel Commands:[/bold]\n")
    
    console.print("1. Basic tunnel:")
    console.print("   [cyan]ssh -L 8765:localhost:8765 user@remote-server[/cyan]\n")
    
    console.print("2. With Redis Commander:")
    console.print("   [cyan]ssh -L 8765:localhost:8765 -L 8081:localhost:8081 user@remote-server[/cyan]\n")
    
    console.print("3. Persistent tunnel (add to ~/.ssh/config):")
    console.print("""   [cyan]Host browser-tunnel
       HostName remote-server
       User your-user
       LocalForward 8765 localhost:8765
       LocalForward 8081 localhost:8081
       ServerAliveInterval 60[/cyan]
   
   Then connect with: [cyan]ssh browser-tunnel[/cyan]""")


def main():
    """Run the async CLI"""
    cli(_anyio_backend="asyncio")


if __name__ == "__main__":
    main()