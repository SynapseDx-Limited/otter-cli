"""Download commands for Otter.ai CLI"""

import click
import os
from pathlib import Path
from tqdm import tqdm
from otterai import OtterAI, OtterAIException
from otter_cli.config import config
from otter_cli.commands.speeches import get_authenticated_client


@click.group()
def download():
    """Download speech transcripts"""
    pass


@download.command()
@click.argument('speech_id')
@click.option('--format', '-f', default=None, 
              type=click.Choice(['txt', 'pdf', 'mp3', 'docx', 'srt', 'all', 'summary']),
              help='Download format (default: txt)')
@click.option('--output', '-o', type=click.Path(), help='Output filename')
@click.option('--output-dir', '-d', type=click.Path(exists=False, file_okay=False, dir_okay=True),
              help='Output directory')
def one(speech_id, format, output, output_dir):
    """Download a single speech transcript"""
    otter = get_authenticated_client()
    
    # Determine format
    if not format:
        format = config.get_default_format()
    
    # Determine output directory
    if output_dir:
        output_path = Path(output_dir)
    else:
        output_path = config.get_download_dir()
    
    output_path.mkdir(parents=True, exist_ok=True)
    
    click.echo(f"Downloading speech {speech_id} as {format}...", err=True)
    
    try:
        if format == 'summary':
            # Handle summary format separately
            # Get speech info for filename
            speech_response = otter.get_speech(speech_id)
            if speech_response['status'] == 200:
                speech_data = speech_response.get('data', {}).get('speech', {})
                title = (speech_data.get('title') or 'Untitled').replace('/', '-').replace('\\', '-')
            else:
                title = 'Untitled'
            
            # Determine filename
            if output:
                filename = output if output.endswith('.md') else f"{output}.md"
            else:
                filename = f"{title}_{speech_id}_summary_transcript.md"
            
            full_path = output_path / filename
            
            # Create summary transcript
            response = otter.create_summary_transcript(speech_id, filename=str(full_path))
            
            if response['status'] == 200:
                click.echo(f"✓ Summary transcript created: {full_path}")
            else:
                raise click.ClickException(f"Summary creation failed: {response.get('data', {}).get('message', 'Unknown error')}")
        else:
            # Handle regular formats
            # Map 'all' to the comma-separated format string
            if format == 'all':
                format_str = 'txt,pdf,mp3,docx,srt'
            else:
                format_str = format
            
            # Get speech info first for filename
            speech_response = otter.get_speech(speech_id)
            if speech_response['status'] == 200:
                speech_data = speech_response.get('data', {}).get('speech', {})
                title = (speech_data.get('title') or 'Untitled').replace('/', '-').replace('\\', '-')
                
                # Determine filename
                if output:
                    filename = output
                else:
                    ext = 'zip' if ',' in format_str else format
                    filename = f"{title}_{speech_id}.{ext}"
                
                full_path = output_path / filename
            else:
                # Fallback if we can't get speech info
                if output:
                    filename = output
                else:
                    ext = 'zip' if ',' in format_str else format
                    filename = f"{speech_id}.{ext}"
                full_path = output_path / filename
            
            # Download
            response = otter.download_speech(speech_id, name=str(full_path.with_suffix('')), fileformat=format_str)
            
            if response['status'] == 200:
                actual_filename = response.get('data', {}).get('filename', filename)
                click.echo(f"✓ Downloaded to: {output_path / actual_filename}")
            else:
                raise click.ClickException(f"Download failed: {response.get('data', {}).get('message', 'Unknown error')}")
            
    except OtterAIException as e:
        raise click.ClickException(f"Download failed: {str(e)}")


@download.command()
@click.option('--folder', '-f', default=0, help='Folder ID to filter by')
@click.option('--format', '-F', default=None,
              type=click.Choice(['txt', 'pdf', 'mp3', 'docx', 'srt', 'all', 'summary']),
              help='Download format (default: txt)')
@click.option('--output-dir', '-d', type=click.Path(exists=False, file_okay=False, dir_okay=True),
              help='Output directory')
@click.option('--source', '-s', default='owned', help='Source filter (owned/shared)')
@click.option('--limit', '-l', type=int, help='Limit number of downloads')
@click.option('--skip-existing', is_flag=True, help='Skip files that already exist')
def all(folder, format, output_dir, source, limit, skip_existing):
    """Download all speech transcripts"""
    otter = get_authenticated_client()
    
    # Determine format
    if not format:
        format = config.get_default_format()
    
    # Handle summary format for bulk downloads
    if format == 'summary':
        # Summary format doesn't use the bulk export API
        format_str = None
    elif format == 'all':
        format_str = 'txt,pdf,mp3,docx,srt'
    else:
        format_str = format
    
    # Determine output directory
    if output_dir:
        output_path = Path(output_dir)
    else:
        output_path = config.get_download_dir()
    
    output_path.mkdir(parents=True, exist_ok=True)
    
    click.echo(f"Fetching speech list...", err=True)
    
    try:
        # Get all speeches
        response = otter.get_speeches(folder=folder, page_size=100, source=source)
        if response['status'] != 200:
            raise click.ClickException(f"Failed to fetch speeches: {response.get('data', {}).get('message', 'Unknown error')}")
        
        # The API returns speeches directly in the data array
        data = response.get('data', [])
        speeches = data if isinstance(data, list) else data.get('speeches', [])
        
        if limit:
            speeches = speeches[:limit]
        
        if not speeches:
            click.echo("No speeches found to download")
            return
        
        click.echo(f"Found {len(speeches)} speeches to download", err=True)
        
        # Download each speech with progress bar
        downloaded = 0
        skipped = 0
        failed = 0
        
        with tqdm(total=len(speeches), desc="Downloading") as pbar:
            for speech in speeches:
                speech_id = speech.get('otid')
                title = (speech.get('title') or 'Untitled').replace('/', '-').replace('\\', '-')
                
                if format == 'summary':
                    # Handle summary format
                    filename = f"{title}_{speech_id}_summary_transcript.md"
                    full_path = output_path / filename
                    
                    # Skip if exists
                    if skip_existing and full_path.exists():
                        skipped += 1
                        pbar.update(1)
                        continue
                    
                    try:
                        # Create summary transcript
                        response = otter.create_summary_transcript(speech_id, filename=str(full_path))
                        
                        if response['status'] == 200:
                            downloaded += 1
                        else:
                            failed += 1
                            click.echo(f"\n✗ Failed to create summary for {speech_id}: {response.get('data', {}).get('message', 'Unknown error')}", err=True)
                            
                    except Exception as e:
                        failed += 1
                        click.echo(f"\n✗ Failed to create summary for {speech_id}: {str(e)}", err=True)
                else:
                    # Determine filename
                    ext = 'zip' if ',' in format_str else format
                    filename = f"{title}_{speech_id}.{ext}"
                    full_path = output_path / filename
                    
                    # Skip if exists
                    if skip_existing and full_path.exists():
                        skipped += 1
                        pbar.update(1)
                        continue
                    
                    try:
                        # Download
                        response = otter.download_speech(
                            speech_id, 
                            name=str(full_path.with_suffix('')),
                            fileformat=format_str
                        )
                        
                        if response['status'] == 200:
                            downloaded += 1
                        else:
                            failed += 1
                            click.echo(f"\n✗ Failed to download {speech_id}: {response.get('data', {}).get('message', 'Unknown error')}", err=True)
                            
                    except Exception as e:
                        failed += 1
                        click.echo(f"\n✗ Failed to download {speech_id}: {str(e)}", err=True)
                
                pbar.update(1)
        
        # Summary
        click.echo(f"\n✓ Download complete:")
        click.echo(f"  Downloaded: {downloaded}")
        if skipped > 0:
            click.echo(f"  Skipped: {skipped}")
        if failed > 0:
            click.echo(f"  Failed: {failed}")
        click.echo(f"  Output directory: {output_path}")
        
    except OtterAIException as e:
        raise click.ClickException(f"Download failed: {str(e)}")