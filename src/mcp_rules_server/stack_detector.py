from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Optional

from .models import StackDetectionResult

DEFAULT_ENCODING = "utf-8"


@dataclass
class Indicator:
    stack: str
    weight: float
    matchers: Iterable["Matcher"]


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding=DEFAULT_ENCODING)
    except Exception:
        return ""


def has_any_file(root: Path, patterns: Iterable[str]) -> bool:
    for pattern in patterns:
        if list(root.rglob(pattern)):
            return True
    return False


class Matcher:
    def match(self, root: Path) -> float:  # pragma: no cover - lightweight heuristic
        raise NotImplementedError


class FileExistsMatcher(Matcher):
    def __init__(self, patterns: Iterable[str], weight: float) -> None:
        self.patterns = list(patterns)
        self.weight = weight

    def match(self, root: Path) -> float:
        return self.weight if has_any_file(root, self.patterns) else 0.0


class FileContentMatcher(Matcher):
    def __init__(self, file_names: Iterable[str], substrings: Iterable[str], weight: float) -> None:
        self.file_names = list(file_names)
        self.substrings = list(substrings)
        self.weight = weight

    def match(self, root: Path) -> float:
        score = 0.0
        for name in self.file_names:
            for path in root.rglob(name):
                content = read_text(path)
                if any(token in content for token in self.substrings):
                    score = max(score, self.weight)
        return score


class StackDetector:
    """Detects likely stacks based on repo files and contents."""

    def __init__(self) -> None:
        self.indicators: List[Indicator] = [
            Indicator(
                stack="angular",
                weight=1.0,
                matchers=[
                    FileExistsMatcher(["angular.json"], 0.7),
                    FileContentMatcher(["package.json"], ["@angular/core"], 0.8),
                    FileContentMatcher(["**/*.component.ts"], ["@Component"], 0.6),
                    FileExistsMatcher(["src/app/app.component.ts"], 0.5),
                ],
            ),
            Indicator(
                stack="react-native",
                weight=1.0,
                matchers=[
                    FileContentMatcher(["package.json"], ["react-native"], 0.8),
                ],
            ),
            Indicator(
                stack="react",
                weight=1.0,
                matchers=[
                    FileContentMatcher(["package.json"], ["react"], 0.6),
                    FileContentMatcher(["package.json"], ["next"], 0.2),
                ],
            ),
            Indicator(
                stack="vue",
                weight=1.0,
                matchers=[FileContentMatcher(["package.json"], ["vue"], 0.8)],
            ),
            Indicator(
                stack="svelte",
                weight=1.0,
                matchers=[FileContentMatcher(["package.json"], ["svelte"], 0.8)],
            ),
            Indicator(
                stack="flutter",
                weight=1.0,
                matchers=[FileContentMatcher(["pubspec.yaml"], ["sdk: flutter"], 0.9)],
            ),
            Indicator(
                stack="android",
                weight=1.0,
                matchers=[
                    FileExistsMatcher(["**/build.gradle", "**/build.gradle.kts"], 0.6),
                    FileContentMatcher(["build.gradle", "build.gradle.kts"], ["com.android.application", "com.android.library"], 0.8),
                ],
            ),
            Indicator(
                stack="ios",
                weight=1.0,
                matchers=[FileExistsMatcher(["*.xcodeproj", "*.xcworkspace"], 0.8)],
            ),
            Indicator(
                stack="nestjs",
                weight=1.0,
                matchers=[FileContentMatcher(["package.json"], ["@nestjs/core"], 0.85)],
            ),
            Indicator(
                stack="node",
                weight=1.0,
                matchers=[
                    FileContentMatcher(["package.json"], ["express", "fastify", "koa"], 0.6),
                    FileExistsMatcher(["index.js", "server.js"], 0.3),
                ],
            ),
            Indicator(
                stack="spring",
                weight=1.0,
                matchers=[
                    FileContentMatcher(["pom.xml", "build.gradle", "build.gradle.kts"], ["spring-boot", "springframework"], 0.9),
                ],
            ),
            Indicator(
                stack="dotnet",
                weight=1.0,
                matchers=[FileExistsMatcher(["*.csproj", "*.sln"], 0.9)],
            ),
            Indicator(
                stack="python-fastapi",
                weight=1.0,
                matchers=[FileContentMatcher(["pyproject.toml", "requirements.txt"], ["fastapi"], 0.9)],
            ),
            Indicator(
                stack="python-django",
                weight=1.0,
                matchers=[FileContentMatcher(["pyproject.toml", "requirements.txt"], ["django"], 0.9)],
            ),
            Indicator(
                stack="python-native",
                weight=0.6,
                matchers=[FileExistsMatcher(["*.py"], 0.6)],
            ),
            Indicator(
                stack="java-native",
                weight=0.6,
                matchers=[FileExistsMatcher(["*.java"], 0.6)],
            ),
            Indicator(
                stack="go",
                weight=1.0,
                matchers=[FileExistsMatcher(["go.mod"], 0.9)],
            ),
            Indicator(
                stack="terraform",
                weight=1.0,
                matchers=[FileExistsMatcher(["*.tf", "*.tf.json"], 0.9)],
            ),
        ]

    def detect(self, root: Path) -> List[StackDetectionResult]:
        results: List[StackDetectionResult] = []
        for indicator in self.indicators:
            score = 0.0
            for matcher in indicator.matchers:
                score += matcher.match(root) * indicator.weight
            if score > 0:
                results.append(
                    StackDetectionResult(
                        stack=indicator.stack,
                        reason=f"Coincidencias heuristicas para {indicator.stack}",
                        score=score,
                    )
                )
        results.sort(key=lambda r: r.score, reverse=True)
        return results

    def best_stack(self, root: Path, default: str = "workers") -> str:
        detections = self.detect(root)
        raw = detections[0].stack if detections else default
        return self._map_to_category(raw)

    def _map_to_category(self, stack: str) -> str:
        """Map specific frameworks/languages to generic categories.

        Categories:
        - app-web: Angular/React/Vue/Svelte and similar
        - app-mobile: React Native/Flutter/Android/iOS
        - apis: HTTP APIs/services (Node/NestJS/Spring/.NET/FastAPI/Django/Go)
        - workers: background jobs, scripts, CLIs (Python/Java/etc.)
        """
        mapping = {
            # Web apps
            "angular": "app-web",
            "react": "app-web",
            "vue": "app-web",
            "svelte": "app-web",
            # Mobile apps
            "react-native": "app-mobile",
            "flutter": "app-mobile",
            "android": "app-mobile",
            "ios": "app-mobile",
            # APIs/services
            "nestjs": "apis",
            "node": "apis",
            "spring": "apis",
            "dotnet": "apis",
            "python-fastapi": "apis",
            "python-django": "apis",
            "go": "apis",
            # Workers/scripts/others
            "python-native": "workers",
            "java-native": "workers",
            "terraform": "workers",
        }
        return mapping.get(stack, "workers")

    def scores_as_dict(self, root: Path) -> Dict[str, float]:
        return {r.stack: r.score for r in self.detect(root)}

    def stacks_for_category(self, category: str) -> List[str]:
        """Return all specific stacks that map to a given category.

        Example: category 'app-web' -> ['angular', 'react', 'vue', 'svelte']
        """
        # Collect from known indicators to future-proof additions
        stacks: List[str] = []
        for ind in self.indicators:
            try:
                if self._map_to_category(ind.stack) == category:
                    stacks.append(ind.stack)
            except Exception:
                # ignore malformed indicator entries
                pass
        return stacks

    def get_stack_version(self, root: Path, stack: str) -> Optional[str]:
        """Detect version of a specific stack/framework.
        
        Generic version detection based on common patterns.
        Returns version string or None if not detected.
        """
        import json
        import re
        
        # Map stack names to their package/dependency names
        stack_to_package = {
            # Web frameworks
            "angular": "@angular/core",
            "react": "react",
            "react-native": "react-native",
            "vue": "vue",
            "svelte": "svelte",
            # Node.js frameworks
            "nestjs": "@nestjs/core",
            "node": "express",  # fallback to express if present
            # Python frameworks
            "python-fastapi": "fastapi",
            "python-django": "django",
            # Other
            "flutter": "flutter",  # special case
        }
        
        package_name = stack_to_package.get(stack)
        
        # 1. Try package.json for JavaScript/TypeScript projects
        package_json = root / "package.json"
        if package_json.exists() and package_name and stack != "flutter":
            try:
                data = json.loads(read_text(package_json))
                deps = {**data.get("dependencies", {}), **data.get("devDependencies", {})}
                version = deps.get(package_name, "")
                # Extract version number (remove ^, ~, >=, etc.)
                match = re.search(r"(\d+\.\d+(?:\.\d+)?)", version)
                if match:
                    return match.group(1)
            except Exception:
                pass
        
        # 2. Try requirements.txt for Python projects
        if stack.startswith("python-") and package_name:
            requirements = root / "requirements.txt"
            if requirements.exists():
                try:
                    content = read_text(requirements)
                    # Match: package==1.2.3 or package>=1.2.3
                    pattern = rf"{package_name}[=><~!]+([0-9.]+)"
                    match = re.search(pattern, content, re.IGNORECASE)
                    if match:
                        return match.group(1)
                except Exception:
                    pass
            
            # Try pyproject.toml
            pyproject = root / "pyproject.toml"
            if pyproject.exists():
                try:
                    content = read_text(pyproject)
                    pattern = rf"{package_name}[\"']?\s*[=><~!]+\s*[\"']?([0-9.]+)"
                    match = re.search(pattern, content, re.IGNORECASE)
                    if match:
                        return match.group(1)
                except Exception:
                    pass
        
        # 3. Try pubspec.yaml for Flutter/Dart projects
        if stack == "flutter":
            pubspec = root / "pubspec.yaml"
            if pubspec.exists():
                try:
                    content = read_text(pubspec)
                    # Look for SDK version or Flutter version
                    match = re.search(r"^\s*sdk:\s*['\"]?>=?([0-9.]+)", content, re.MULTILINE)
                    if match:
                        return match.group(1)
                except Exception:
                    pass
        
        # 4. Try build.gradle for Android/Java Spring projects
        if stack in ("android", "spring"):
            for gradle_file in ["build.gradle", "build.gradle.kts"]:
                gradle_path = root / gradle_file
                if gradle_path.exists():
                    try:
                        content = read_text(gradle_path)
                        if stack == "android":
                            # Look for compileSdk or targetSdk
                            match = re.search(r"compileSdk[=\s]+(\d+)", content)
                            if match:
                                return match.group(1)
                        elif stack == "spring":
                            # Look for Spring Boot version
                            match = re.search(r"org\.springframework\.boot['\"]?\s*version\s*['\"]([0-9.]+)", content)
                            if match:
                                return match.group(1)
                    except Exception:
                        pass
        
        # 5. Try pom.xml for Java/Spring projects
        if stack in ("spring", "java-native"):
            pom_xml = root / "pom.xml"
            if pom_xml.exists():
                try:
                    content = read_text(pom_xml)
                    # Look for spring-boot parent version
                    match = re.search(r"<parent>.*?<version>([0-9.]+)</version>.*?</parent>", content, re.DOTALL)
                    if match:
                        return match.group(1)
                except Exception:
                    pass
        
        # 6. Try .csproj for .NET projects
        if stack == "dotnet":
            for csproj in root.rglob("*.csproj"):
                try:
                    content = read_text(csproj)
                    # Look for TargetFramework
                    match = re.search(r"<TargetFramework>net([0-9.]+)</TargetFramework>", content)
                    if match:
                        return match.group(1)
                except Exception:
                    pass
        
        return None
