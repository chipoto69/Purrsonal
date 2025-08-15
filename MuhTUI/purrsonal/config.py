"""Configuration management for Purrsonal"""

import os
from pathlib import Path
import toml
from typing import Dict, Any, Optional

class Config:
    """Configuration manager for Purrsonal"""
    
    DEFAULT_CONFIG = {
        "general": {
            "notes_dir": "~/Purrsonal",
            "editor": os.environ.get("EDITOR", "nvim"),
            "theme": "dark",
        },
        "search": {
            "preview_lines": 20,
            "max_results": 100,
            "ignore_patterns": [".git", ".DS_Store", "__pycache__"],
        },
        "keybindings": {
            "quit": "q",
            "search": "/",
            "new_note": "n",
            "edit": "e",
            "delete": "d",
            "refresh": "r",
            "toggle_preview": "p",
        },
        "templates": {
            "daily": "# Daily Note - {date}\n\n## Tasks\n- [ ] \n\n## Notes\n\n",
            "meeting": "# Meeting - {title}\n**Date:** {date}\n**Attendees:** \n\n## Agenda\n\n## Notes\n\n## Action Items\n- [ ] \n",
            "project": "# Project - {title}\n\n## Overview\n\n## Goals\n\n## Tasks\n- [ ] \n\n## Resources\n\n",
        }
    }
    
    def __init__(self, config_path: Optional[Path] = None):
        """Initialize configuration"""
        self.config_dir = Path.home() / ".purr"
        self.config_file = config_path or (self.config_dir / "config.toml")
        self.config = self.load_config()
        
    def load_config(self) -> Dict[str, Any]:
        """Load configuration from file or create default"""
        if self.config_file.exists():
            try:
                with open(self.config_file, 'r') as f:
                    user_config = toml.load(f)
                    # Merge with defaults
                    config = self.DEFAULT_CONFIG.copy()
                    config.update(user_config)
                    return config
            except Exception as e:
                print(f"Error loading config: {e}")
                return self.DEFAULT_CONFIG
        else:
            # Create default config
            self.save_config(self.DEFAULT_CONFIG)
            return self.DEFAULT_CONFIG
    
    def save_config(self, config: Dict[str, Any]) -> None:
        """Save configuration to file"""
        self.config_dir.mkdir(parents=True, exist_ok=True)
        with open(self.config_file, 'w') as f:
            toml.dump(config, f)
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get configuration value by dot notation key"""
        keys = key.split('.')
        value = self.config
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        return value
    
    def set(self, key: str, value: Any) -> None:
        """Set configuration value by dot notation key"""
        keys = key.split('.')
        config = self.config
        for k in keys[:-1]:
            if k not in config:
                config[k] = {}
            config = config[k]
        config[keys[-1]] = value
        self.save_config(self.config)
    
    @property
    def notes_dir(self) -> Path:
        """Get notes directory path"""
        path = Path(self.get("general.notes_dir", "~/Purrsonal")).expanduser()
        path.mkdir(parents=True, exist_ok=True)
        return path
    
    @property
    def templates_dir(self) -> Path:
        """Get templates directory path"""
        path = self.config_dir / "templates"
        path.mkdir(parents=True, exist_ok=True)
        return path