"""Configuration management for Otter.ai CLI"""

import json
import os
from pathlib import Path
import keyring
from typing import Optional, Dict, Any


class Config:
    """Manage CLI configuration and credentials"""
    
    def __init__(self):
        self.config_dir = Path.home() / '.otter'
        self.config_file = self.config_dir / 'config.json'
        self.keyring_service = 'otter-cli'
        self._ensure_config_dir()
        self._config_cache = None
    
    def _ensure_config_dir(self):
        """Create config directory if it doesn't exist"""
        self.config_dir.mkdir(exist_ok=True)
        # Set restrictive permissions
        os.chmod(self.config_dir, 0o700)
    
    def _load_config(self) -> Dict[str, Any]:
        """Load configuration from file"""
        if self._config_cache is not None:
            return self._config_cache
            
        if self.config_file.exists():
            with open(self.config_file, 'r') as f:
                self._config_cache = json.load(f)
        else:
            self._config_cache = {}
        
        return self._config_cache
    
    def _save_config(self):
        """Save configuration to file"""
        with open(self.config_file, 'w') as f:
            json.dump(self._config_cache or {}, f, indent=2)
        # Set restrictive permissions
        os.chmod(self.config_file, 0o600)
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get a configuration value"""
        config = self._load_config()
        return config.get(key, default)
    
    def set(self, key: str, value: Any):
        """Set a configuration value"""
        config = self._load_config()
        config[key] = value
        self._config_cache = config
        self._save_config()
    
    def delete(self, key: str):
        """Delete a configuration value"""
        config = self._load_config()
        if key in config:
            del config[key]
            self._config_cache = config
            self._save_config()
    
    # Credential management
    def get_credentials(self) -> Optional[Dict[str, str]]:
        """Get stored credentials"""
        username = self.get('username')
        if not username:
            return None
        
        # Try environment variables first
        env_password = os.environ.get('OTTER_PASSWORD')
        if env_password:
            return {'username': username, 'password': env_password}
        
        # Try keyring
        try:
            password = keyring.get_password(self.keyring_service, username)
            if password:
                return {'username': username, 'password': password}
        except Exception:
            pass
        
        return None
    
    def set_credentials(self, username: str, password: str):
        """Store credentials securely"""
        self.set('username', username)
        try:
            keyring.set_password(self.keyring_service, username, password)
        except Exception as e:
            raise Exception(f"Failed to store password securely: {e}")
    
    def delete_credentials(self):
        """Delete stored credentials"""
        username = self.get('username')
        if username:
            try:
                keyring.delete_password(self.keyring_service, username)
            except Exception:
                pass
            self.delete('username')
    
    # Default settings
    def get_default_format(self) -> str:
        """Get default download format"""
        return self.get('default_format', 'txt')
    
    def set_default_format(self, format: str):
        """Set default download format"""
        self.set('default_format', format)
    
    def get_download_dir(self) -> Path:
        """Get default download directory"""
        dir_str = self.get('download_dir', str(Path.home() / 'Downloads' / 'otter'))
        return Path(dir_str)
    
    def set_download_dir(self, path: Path):
        """Set default download directory"""
        self.set('download_dir', str(path))


# Global config instance
config = Config()