from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True, slots=True)
class Diagnostic:
    path: str
    message: str


@dataclass(slots=True)
class ModuleNode:
    name: str
    path: str
    dependencies: tuple[str, ...]
    is_test: bool
    syntax_error: str | None = None


@dataclass(slots=True)
class RepoGraph:
    root: Path
    nodes: dict[str, ModuleNode]
    diagnostics: list[Diagnostic] = field(default_factory=list)
    source_roots: tuple[Path, ...] = ()

    @property
    def reverse_dependencies(self) -> dict[str, set[str]]:
        reverse: dict[str, set[str]] = {name: set() for name in self.nodes}
        for importer, node in self.nodes.items():
            for dependency in node.dependencies:
                reverse.setdefault(dependency, set()).add(importer)
        return reverse

    @property
    def path_to_module(self) -> dict[str, str]:
        return {node.path: name for name, node in self.nodes.items()}

    def module_name_for_path(self, relative_path: str) -> str | None:
        candidate = (self.root / relative_path).resolve()
        for source_root in self.source_roots:
            try:
                local_path = candidate.relative_to(source_root)
            except ValueError:
                continue
            if local_path.suffix != ".py":
                return None
            parts = list(local_path.with_suffix("").parts)
            if parts and parts[-1] == "__init__":
                parts.pop()
            return ".".join(parts) or None
        return None


@dataclass(frozen=True, slots=True)
class ImpactedTest:
    module: str
    path: str
    distance: int
    severity: str
    affected_by: tuple[str, ...]
    dependency_chain: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class ImpactReport:
    changed_files: tuple[str, ...]
    changed_modules: tuple[str, ...]
    unmatched_files: tuple[str, ...]
    affected_modules: tuple[str, ...]
    tests: tuple[ImpactedTest, ...]
    diagnostics: tuple[Diagnostic, ...]

