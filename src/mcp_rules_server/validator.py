from datetime import datetime
from pathlib import Path
from typing import Any, Dict
import json


class ValidationReportGenerator:
    """Generates markdown reports from commit generation results."""

    def generate_report(self, commit_data: Dict[str, Any], output_dir: Path) -> Path:
        """Generate a markdown report from commit generation data."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"commit_report_{timestamp}.md"
        output_path = output_dir / filename

        # Generate markdown content
        content = self._format_report(commit_data)

        # Write to file
        output_path.write_text(content, encoding="utf-8")
        return output_path

    def _format_report(self, data: Dict[str, Any]) -> str:
        """Format commit data as markdown."""
        lines = [
            "# Commit Generation Report",
            f"\n**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            "\n---\n",
            "## Workflow Instructions",
            "",
            "This report was generated following the AGENTS.md workflow.",
            "The commit generation should have included:",
            "",
            "1. ✓ Stack detection for context in report",
            "2. ✓ VSCode agents detection for available tools",
            "3. ✓ Rules loading (commit-guidelines.md)",
            "4. ⚠️  User interaction: Is this a release version?",
            "5. ⚠️  Commit message generation following SemVer format",
            "6. ⚠️  User confirmation before applying commit",
            "7. ⚠️  CHANGELOG.md update if release version",
            "",
            "**Note:** Steps marked with ⚠️ require user interaction and should be completed interactively.",
            "\n---\n",
        ]

        # Workflow responses (from required user interaction)
        lines.append("## Workflow Responses\n")
        is_release = data.get("is_release")
        if is_release is not None:
            release_label = "versión de release" if is_release else "desarrollo/feature"
            lines.append(f"- Analysis scope: **{scope_label}**")
        else:
            lines.append("- Analysis scope: ⚠️ not provided (ask the user)")

        release = data.get("is_release")
        if release is True:
            lines.append("- Release intent: **Sí, es publicación**")
        elif release is False:
            lines.append("- Release intent: **No, commit normal**")
        else:
            lines.append("- Release intent: ⚠️ not provided (ask the user)")

        lines.append("\n---\n")

        # Stack Detection
        detected = data.get("detected", {})
        lines.append("## Stack Detection\n")
        lines.append(f"**Detected Stack:** `{detected.get('best', 'unknown')}`\n")
        
        if detected.get("scores"):
            lines.append("### Detection Scores\n")
            for stack, score in detected["scores"].items():
                lines.append(f"- **{stack}**: {score}")
            lines.append("\n")

        # VSCode Agents
        vscode_agents = data.get("vscode_agents", {})
        lines.append("## VSCode Agents\n")
        lines.append(f"**Total Agents:** {vscode_agents.get('total', 0)}\n")
        
        agents = vscode_agents.get("agents", [])
        if agents:
            lines.append("### Configured Agents\n")
            for agent in agents:
                lines.append(f"- **{agent.get('name')}** ({agent.get('type')})")
                if agent.get('config'):
                    lines.append(f"  - Config: `{json.dumps(agent['config'], indent=2)}`")
            lines.append("\n")

        # Rules
        rules_data = data.get("rules", {})
        lines.append("## Rules Loaded\n")
        lines.append(f"**Stack:** `{rules_data.get('stack', 'unknown')}`\n")
        
        rules = rules_data.get("rules", [])
        if rules:
            lines.append("### Available Rules\n")
            for rule in rules:
                lines.append(f"- **{rule.get('stack')}/{rule.get('kind')}**")
                lines.append(f"  - Path: `{rule.get('path')}`")
            lines.append("\n")

        # Agent Flow
        agent_flow = data.get("agent_flow", {})
        if agent_flow.get("agents_md"):
            lines.append("## Agent Flow\n")
            lines.append("```markdown")
            lines.append(agent_flow["agents_md"])
            lines.append("```\n")

        return "\n".join(lines)
