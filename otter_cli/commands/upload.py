"""Upload commands for Otter.ai CLI"""

import click
import os
from pathlib import Path
from tqdm import tqdm
from otterai import OtterAI, OtterAIException
from otter_cli.config import config
from otter_cli.commands.speeches import get_authenticated_client


# Supported audio formats and their MIME types
SUPPORTED_FORMATS = {
    '.mp3': 'audio/mpeg',
    '.mp4': 'audio/mp4',
    '.m4a': 'audio/mp4',
    '.wav': 'audio/wav',
    '.webm': 'audio/webm',
    '.ogg': 'audio/ogg',
}


def get_content_type(file_path):
    """Determine content type from file extension"""
    ext = Path(file_path).suffix.lower()
    if ext not in SUPPORTED_FORMATS:
        raise click.ClickException(
            f"Unsupported file format: {ext}. Supported formats: {', '.join(SUPPORTED_FORMATS.keys())}"
        )
    return SUPPORTED_FORMATS[ext]


@click.group()
def upload():
    """Upload audio files for transcription"""
    pass


@upload.command()
@click.argument('file_path', type=click.Path(exists=True))
@click.option('--wait', is_flag=True, help='Wait for transcription to complete')
@click.option('--download', is_flag=True, help='Download transcript after upload')
@click.option('--format', '-f', default='txt',
              type=click.Choice(['txt', 'pdf', 'mp3', 'docx', 'srt', 'summary']),
              help='Download format if --download is used')
def one(file_path, wait, download, format):
    """Upload a single audio file"""
    otter = get_authenticated_client()

    file_path = Path(file_path)

    if not file_path.is_file():
        raise click.ClickException(f"Not a file: {file_path}")

    # Determine content type
    try:
        content_type = get_content_type(file_path)
    except click.ClickException as e:
        raise e

    click.echo(f"Uploading {file_path.name}...", err=True)

    try:
        response = otter.upload_speech(str(file_path), content_type=content_type)

        if response['status'] == 200:
            data = response.get('data', {})
            speech_id = data.get('speech', {}).get('id') or data.get('otid')
            click.echo(f"✓ Upload successful!")
            click.echo(f"  Speech ID: {speech_id}")
            click.echo(f"  File: {file_path.name}")

            if wait:
                click.echo("Note: Waiting for transcription is not yet implemented", err=True)

            if download and speech_id:
                click.echo(f"\nDownloading transcript as {format}...", err=True)
                # TODO: Implement download after upload
                click.echo("Note: Auto-download is not yet implemented", err=True)
        else:
            error_msg = response.get('data', {}).get('message', 'Unknown error')
            raise click.ClickException(f"Upload failed: {error_msg}")

    except OtterAIException as e:
        raise click.ClickException(f"Upload failed: {str(e)}")


@upload.command()
@click.argument('directory', type=click.Path(exists=True, file_okay=False, dir_okay=True))
@click.option('--pattern', '-p', default='*', help='File pattern to match (e.g., "*.mp3")')
@click.option('--recursive', '-r', is_flag=True, help='Search recursively in subdirectories')
def batch(directory, pattern, recursive):
    """Upload multiple audio files from a directory"""
    otter = get_authenticated_client()

    directory = Path(directory)

    # Find all matching files
    if recursive:
        files = list(directory.rglob(pattern))
    else:
        files = list(directory.glob(pattern))

    # Filter to only supported audio files
    audio_files = [
        f for f in files
        if f.is_file() and f.suffix.lower() in SUPPORTED_FORMATS
    ]

    if not audio_files:
        click.echo(f"No supported audio files found in {directory}")
        click.echo(f"Supported formats: {', '.join(SUPPORTED_FORMATS.keys())}")
        return

    click.echo(f"Found {len(audio_files)} audio file(s) to upload", err=True)

    uploaded = 0
    failed = 0
    results = []

    with tqdm(total=len(audio_files), desc="Uploading") as pbar:
        for file_path in audio_files:
            try:
                content_type = get_content_type(file_path)
                response = otter.upload_speech(str(file_path), content_type=content_type)

                if response['status'] == 200:
                    data = response.get('data', {})
                    speech_id = data.get('speech', {}).get('id') or data.get('otid')
                    uploaded += 1
                    results.append({
                        'file': file_path.name,
                        'status': 'success',
                        'speech_id': speech_id
                    })
                else:
                    failed += 1
                    error_msg = response.get('data', {}).get('message', 'Unknown error')
                    results.append({
                        'file': file_path.name,
                        'status': 'failed',
                        'error': error_msg
                    })
                    click.echo(f"\n✗ Failed: {file_path.name} - {error_msg}", err=True)

            except Exception as e:
                failed += 1
                results.append({
                    'file': file_path.name,
                    'status': 'failed',
                    'error': str(e)
                })
                click.echo(f"\n✗ Failed: {file_path.name} - {str(e)}", err=True)

            pbar.update(1)

    # Summary
    click.echo(f"\n✓ Upload complete:")
    click.echo(f"  Uploaded: {uploaded}")
    if failed > 0:
        click.echo(f"  Failed: {failed}")

    # Show successful uploads
    if uploaded > 0:
        click.echo(f"\nSuccessfully uploaded files:")
        for result in results:
            if result['status'] == 'success':
                click.echo(f"  • {result['file']} → Speech ID: {result['speech_id']}")
