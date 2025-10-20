#!/usr/bin/env python3
"""Main CLI entry point for Otter.ai"""

import click
import sys
from pathlib import Path

from otter_cli import __version__
from otter_cli.commands import auth, speeches, download, upload


@click.group()
@click.version_option(version=__version__, prog_name='otter')
@click.pass_context
def cli(ctx):
    """Otter.ai CLI - Manage and download Otter.ai transcripts
    
    This tool provides programmatic access to Otter.ai transcripts for
    processing, categorization, and knowledge extraction.
    
    WARNING: This uses unofficial APIs. Use at your own risk and be
    mindful of rate limits to avoid account suspension.
    """
    ctx.ensure_object(dict)


cli.add_command(auth.auth)
cli.add_command(speeches.speeches)
cli.add_command(download.download)
cli.add_command(upload.upload)


def main():
    """Main entry point"""
    try:
        cli()
    except KeyboardInterrupt:
        click.echo("\nOperation cancelled by user", err=True)
        sys.exit(130)
    except Exception as e:
        click.echo(f"Error: {str(e)}", err=True)
        sys.exit(1)


if __name__ == '__main__':
    main()