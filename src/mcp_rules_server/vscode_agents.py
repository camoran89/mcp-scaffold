import os
from pathlib import Path
from typing import Any, Dict, List
import json


class VSCodeAgentsDetector:
    """Detects available agents from VSCode/GitHub Copilot configuration."""

    def __init__(self) -> None:
        self.config_paths = self._get_config_paths()

    def _get_config_paths(self) -> List[Path]:
        """Get possible VSCode MCP configuration paths."""
        paths = []
        
        # Windows paths
        if os.name == 'nt':
            appdata = os.getenv('APPDATA')
            if appdata:
                paths.append(Path(appdata) / 'Code' / 'User' / 'globalStorage' / 'rooveterinaryinc.roo-cline' / 'settings' / 'cline_mcp_settings.json')
                paths.append(Path(appdata) / 'Code' / 'User' / 'settings.json')
        
        # macOS/Linux paths
        home = Path.home()
        paths.extend([
            home / 'Library' / 'Application Support' / 'Code' / 'User' / 'globalStorage' / 'rooveterinaryinc.roo-cline' / 'settings' / 'cline_mcp_settings.json',
            home / '.config' / 'Code' / 'User' / 'globalStorage' / 'rooveterinaryinc.roo-cline' / 'settings' / 'cline_mcp_settings.json',
            home / 'Library' / 'Application Support' / 'Code' / 'User' / 'settings.json',
            home / '.config' / 'Code' / 'User' / 'settings.json',
        ])
        
        # Environment variable override
        custom_path = os.getenv('VSCODE_MCP_CONFIG')
        if custom_path:
            paths.insert(0, Path(custom_path))
        
        return paths

    def detect_agents(self) -> List[Dict[str, Any]]:
        """Detect available MCP agents from VSCode configuration."""
        agents = []
        
        for config_path in self.config_paths:
            if config_path.exists():
                try:
                    with open(config_path, 'r', encoding='utf-8') as f:
                        config = json.load(f)
                    
                    # Check for MCP servers configuration
                    mcp_servers = config.get('mcpServers', {})
                    for name, server_config in mcp_servers.items():
                        agents.append({
                            'name': name,
                            'type': 'mcp_server',
                            'config': server_config,
                            'source': str(config_path)
                        })
                    
                    # Check for GitHub Copilot agents
                    copilot_config = config.get('github.copilot', {})
                    if copilot_config:
                        agents.append({
                            'name': 'github-copilot',
                            'type': 'copilot',
                            'config': copilot_config,
                            'source': str(config_path)
                        })
                    
                except (json.JSONDecodeError, IOError):
                    # Silently skip malformed or inaccessible configs
                    continue
        
        return agents

    def get_active_agents_summary(self) -> Dict[str, Any]:
        """Get a summary of active agents with their capabilities."""
        agents = self.detect_agents()
        
        return {
            'total': len(agents),
            'agents': agents,
            'config_paths_checked': [str(p) for p in self.config_paths if p.exists()],
        }
