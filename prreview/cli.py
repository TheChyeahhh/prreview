from __future__ import annotations

import os
import sys
import click
from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown
from rich.rule import Rule
from dotenv import load_dotenv

from .fetcher import parse_input, fetch_pr, build_prompt
from .ai import review

load_dotenv()
console = Console()

VERDICT_STYLES = {
    "APPROVE": ("green", "✅ APPROVE"),
    "REQUEST CHANGES": ("red", "❌ REQUEST CHANGES"),
    "NEEDS DISCUSSION": ("yellow", "💬 NEEDS DISCUSSION"),
}


def detect_verdict(result: str) -> tuple[str, str]:
    upper = result.upper()
    if "REQUEST CHANGES" in upper:
        return VERDICT_STYLES["REQUEST CHANGES"]
    if "NEEDS DISCUSSION" in upper:
        return VERDICT_STYLES["NEEDS DISCUSSION"]
    if "APPROVE" in upper:
        return VERDICT_STYLES["APPROVE"]
    return ("cyan", "📋 REVIEWED")


@click.command()
@click.argument("pr_ref")
@click.option(
    "--backend", "-b", default=None,
    type=click.Choice(["claude", "openai"], case_sensitive=False),
    help="AI backend. Defaults to AI_BACKEND env var or claude.",
)
@click.option(
    "--comment", "-c", is_flag=True, default=False,
    help="Post the review as a comment on the GitHub PR.",
)
def main(pr_ref: str, backend: str | None, comment: bool) -> None:
    """AI-powered pull request reviewer.

    \b
    Accepted formats:
      prreview https://github.com/owner/repo/pull/123
      prreview owner/repo#123
      prreview 123   (run inside the repo)
    """
    selected_backend = backend or os.getenv("AI_BACKEND", "claude").lower()

    try:
        repo, number = parse_input(pr_ref)
    except ValueError as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        sys.exit(1)

    console.print()
    console.print(Rule("[dim]prreview[/dim]"))
    console.print(f"  [dim]PR:[/dim]      #{number}{f'  ({repo})' if repo else ''}")
    console.print(f"  [dim]Backend:[/dim] {selected_backend}")
    console.print()

    with console.status("[bold green]Fetching PR...[/bold green]"):
        try:
            pr = fetch_pr(repo, number)
        except RuntimeError as e:
            console.print(f"[bold red]Error:[/bold red] {e}")
            sys.exit(1)

    title = pr.get("title", "")
    additions = pr.get("additions", 0)
    deletions = pr.get("deletions", 0)
    files = pr.get("files", [])
    author = pr.get("author", {}).get("login", "")

    console.print(f"  [bold]{title}[/bold]")
    console.print(f"  [dim]@{author} · +{additions} -{deletions} · {len(files)} file(s)[/dim]")
    console.print()

    prompt = build_prompt(pr, repo)

    with console.status("[bold green]Reviewing PR...[/bold green]"):
        try:
            result = review(prompt, selected_backend)
        except ValueError as e:
            console.print(f"[bold red]Error:[/bold red] {e}")
            sys.exit(1)
        except Exception as e:
            console.print(f"[bold red]Unexpected error:[/bold red] {e}")
            sys.exit(1)

    verdict_color, verdict_label = detect_verdict(result)

    console.print(
        Panel(
            Markdown(result),
            title=f"[bold cyan]PR Review[/bold cyan]  "
                  f"[dim]#{number}{f' · {repo}' if repo else ''}[/dim]",
            border_style="cyan",
            padding=(1, 2),
        )
    )
    console.print()
    console.print(
        Panel(
            f"[bold {verdict_color}]{verdict_label}[/bold {verdict_color}]",
            border_style=verdict_color,
            padding=(0, 2),
        )
    )
    console.print()

    # Optionally post as GitHub comment
    if comment:
        # Sanitize: strip null bytes and limit length to avoid shell surprises
        safe_result = result.replace("\x00", "").strip()[:8000]
        comment_body = f"## prreview — AI Code Review\n\n{safe_result}"
        cmd = ["gh", "pr", "comment", number, "--body", comment_body]
        if repo:
            cmd += ["--repo", repo]

        import subprocess
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode == 0:
            console.print("[bold green]✓ Review posted as GitHub comment.[/bold green]")
        else:
            console.print(f"[bold red]Failed to post comment:[/bold red] {r.stderr.strip()}")
        console.print()


if __name__ == "__main__":
    main()
