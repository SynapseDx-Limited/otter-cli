"""Speech management commands for Otter.ai CLI"""

import click
import json
from otterai import OtterAI, OtterAIException
from otter_cli.config import config
from otter_cli.formatter import Formatter


def get_authenticated_client():
    """Get authenticated OtterAI client"""
    creds = config.get_credentials()
    if not creds:
        raise click.ClickException("Not logged in. Run 'otter auth login' first.")
    
    otter = OtterAI()
    try:
        response = otter.login(creds['username'], creds['password'])
        if response['status'] != 200:
            raise click.ClickException("Authentication failed. Please login again.")
    except OtterAIException as e:
        raise click.ClickException(f"Failed to authenticate: {str(e)}")
    
    return otter


@click.group(name='list')
def speeches():
    """List and search speeches"""
    pass


@speeches.command()
@click.option('--folder', '-f', default=0, help='Folder ID to filter by')
@click.option('--page-size', '-p', default=1000, help='Number of results to fetch (default: 1000)')
@click.option('--source', '-s', default='owned', help='Source filter (owned/shared)')
@click.option('--format', '-F', type=click.Choice(['table', 'json', 'csv']), default='table', help='Output format')
@click.option('--output', '-o', type=click.File('w'), help='Output to file')
def all(folder, page_size, source, format, output):
    """List all speeches"""
    otter = get_authenticated_client()
    
    click.echo("Fetching speeches...", err=True)
    
    try:
        response = otter.get_speeches(folder=folder, page_size=page_size, source=source)
        
        if response is None:
            raise click.ClickException("API returned None response")
            
        if response.get('status') != 200:
            error_data = response.get('data') or {}
            error_message = error_data.get('message', 'Unknown error') if isinstance(error_data, dict) else 'Unknown error'
            raise click.ClickException(f"Failed to fetch speeches: {error_message}")
        
        # The API returns speeches directly in the data array
        data = response.get('data', [])
        
        if data is None:
            speeches = []
        elif isinstance(data, list):
            speeches = data
        else:
            speeches = data.get('speeches', [])
        
        # Format output
        formatted = Formatter.format_speeches(speeches, format=format)
        
        if output:
            output.write(formatted)
            click.echo(f"✓ Written {len(speeches)} speeches to {output.name}", err=True)
        else:
            click.echo(formatted)
            click.echo(f"\nTotal: {len(speeches)} speeches", err=True)
            
    except OtterAIException as e:
        raise click.ClickException(f"Failed to fetch speeches: {str(e)}")


@speeches.command()
@click.argument('speech_id')
@click.option('--format', '-f', type=click.Choice(['table', 'json']), default='table', help='Output format')
def get(speech_id, format):
    """Get details of a specific speech"""
    otter = get_authenticated_client()
    
    click.echo(f"Fetching speech {speech_id}...", err=True)
    
    try:
        response = otter.get_speech(speech_id)
        if response['status'] != 200:
            error_data = response.get('data') or {}
            error_message = error_data.get('message', 'Unknown error') if isinstance(error_data, dict) else 'Unknown error'
            raise click.ClickException(f"Failed to fetch speech: {error_message}")
        
        speech = response.get('data', {})
        
        # Format output
        formatted = Formatter.format_speech(speech, format=format)
        click.echo(formatted)
        
    except OtterAIException as e:
        raise click.ClickException(f"Failed to fetch speech: {str(e)}")


@speeches.command()
@click.argument('query')
@click.option('--speech-id', '-s', required=True, help='Speech ID to search within')
@click.option('--size', '-n', default=500, help='Maximum number of results')
@click.option('--format', '-f', type=click.Choice(['table', 'json']), default='table', help='Output format')
def search(query, speech_id, size, format):
    """Search within a speech transcript"""
    otter = get_authenticated_client()
    
    click.echo(f"Searching for '{query}' in speech {speech_id}...", err=True)
    
    try:
        response = otter.query_speech(query, speech_id, size=size)
        if response['status'] != 200:
            error_data = response.get('data') or {}
            error_message = error_data.get('message', 'Unknown error') if isinstance(error_data, dict) else 'Unknown error'
            raise click.ClickException(f"Search failed: {error_message}")
        
        results = response.get('data', {})
        
        if format == 'json':
            click.echo(json.dumps(results, indent=2))
        else:
            # Format search results as table
            matches = results.get('matches', [])
            if not matches:
                click.echo("No matches found")
                return
            
            click.echo(f"\nFound {len(matches)} matches:\n")
            for i, match in enumerate(matches, 1):
                click.echo(f"Match {i}:")
                if 'text' in match:
                    click.echo(f"  Text: {match['text']}")
                if 'timestamp' in match:
                    click.echo(f"  Time: {match['timestamp']}")
                if 'speaker' in match:
                    click.echo(f"  Speaker: {match['speaker']}")
                click.echo()
        
    except OtterAIException as e:
        raise click.ClickException(f"Search failed: {str(e)}")