"""Authentication commands for Otter.ai CLI"""

import click
import getpass
from otterai import OtterAI, OtterAIException
from otter_cli.config import config


@click.group()
def auth():
    """Manage Otter.ai authentication"""
    pass


@auth.command()
@click.option('--username', '-u', prompt=True, help='Otter.ai username')
@click.option('--password', '-p', help='Otter.ai password (will prompt if not provided)')
def login(username, password):
    """Login to Otter.ai and store credentials"""
    if not password:
        password = getpass.getpass('Password: ')
    
    click.echo("Authenticating with Otter.ai...")
    
    # Test credentials
    otter = OtterAI()
    try:
        response = otter.login(username, password)
        if response['status'] != 200:
            click.echo(f"Login failed: {response.get('data', {}).get('message', 'Unknown error')}", err=True)
            return
        
        # Store credentials
        config.set_credentials(username, password)
        user_data = response.get('data', {})
        if 'userid' in user_data:
            config.set('userid', user_data['userid'])
        
        click.echo(f"✓ Successfully logged in as {username}")
        click.echo("Credentials stored securely")
        
    except OtterAIException as e:
        click.echo(f"Login failed: {str(e)}", err=True)
    except Exception as e:
        click.echo(f"Unexpected error: {str(e)}", err=True)


@auth.command()
def logout():
    """Logout and remove stored credentials"""
    creds = config.get_credentials()
    if not creds:
        click.echo("No stored credentials found")
        return
    
    config.delete_credentials()
    config.delete('userid')
    click.echo(f"✓ Logged out and removed credentials for {creds['username']}")


@auth.command()
def status():
    """Check authentication status"""
    creds = config.get_credentials()
    if not creds:
        click.echo("Not logged in")
        return
    
    click.echo(f"Logged in as: {creds['username']}")
    
    # Test if credentials are still valid
    click.echo("Testing credentials...")
    otter = OtterAI()
    try:
        response = otter.login(creds['username'], creds['password'])
        if response['status'] == 200:
            click.echo("✓ Credentials are valid")
            
            # Get user info
            user_response = otter.get_user()
            if user_response['status'] == 200:
                user_data = user_response.get('data', {})
                if 'email' in user_data:
                    click.echo(f"Email: {user_data['email']}")
                if 'plan' in user_data:
                    click.echo(f"Plan: {user_data['plan']}")
        else:
            click.echo("✗ Credentials are invalid or expired", err=True)
            
    except Exception as e:
        click.echo(f"✗ Failed to verify credentials: {str(e)}", err=True)