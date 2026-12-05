from __future__ import annotations

import ast
import os
from pathlib import Path

from .config import Config
from .models import Diagnostic, ModuleNode, RepoGraph


def _resolved_roots(root: Path, config: Config) -> tuple[Path, ...]:
    if config.source_roots:
        roots = []
        for item in config.source_roots:
            resolved = (root / item).resolve()
            try:
                resolved.relative_to(root)
            except ValueError as exc:
                raise ValueError(f"source root must stay inside the project: {item}") from exc
            roots.append(resolved)
        roots = tuple(roots)
        missing = [item for item in roots if not item.is_dir()]
        if missing:
            names = ", ".join(item.as_posix() for item in missing)
            raise ValueError(f"configured source root does not exist: {names}")
        return roots

    src_root = root / "src"
    if src_root.is_dir():
        roots = [src_root.resolve()]
        roots.extend((root / name).resolve() for name in config.test_paths if (root / name).is_dir())
        return tuple(dict.fromkeys(roots))
    return (root.resolve(),)


def _is_excluded(relative: Path, excluded_names: tuple[str, ...]) -> bool:
    return any(part in excluded_names for part in relative.parts)


def _module_name(path: Path, source_root: Path) -> str | None:
    relative = path.relative_to(source_root).with_suffix("")
    parts = list(relative.parts)
    if parts and parts[-1] == "__init__":
        parts.pop()
    if not parts or any(part.startswith(".") for part in parts):
        return None
    return ".".join(parts)


def _is_test_file(path: Path, root: Path, test_paths: tuple[str, ...]) -> bool:
    relative_parts = path.relative_to(root).parts
    filename = path.name.lower()
    normalized_test_paths = {item.lower() for item in test_paths}
    return (
        any(part.lower() in normalized_test_paths for part in relative_parts[:-1])
        or filename.startswith("test_")
        or filename.endswith("_test.py")
    )


def _relative_import_base(
    current_module: str,
    is_package: bool,
    level: int,
    imported_module: str | None,
) -> str | None:
    package_parts = current_module.split(".") if is_package else current_module.split(".")[:-1]
    remove_count = max(level - 1, 0)
    if remove_count > len(package_parts):
        return None
    base_parts = package_parts[: len(package_parts) - remove_count]
    if imported_module:
        base_parts.extend(imported_module.split("."))
    return ".".join(base_parts) or None


def _longest_internal_match(candidate: str, known_modules: set[str]) -> str | None:
    parts = candidate.split(".")
    for end in range(len(parts), 0, -1):
        match = ".".join(parts[:end])
        if match in known_modules:
            return match
    return None


def _resolve_imports(
    tree: ast.AST,
    current_module: str,
    is_package: bool,
    known_modules: set[str],
) -> tuple[str, ...]:
    dependencies: set[str] = set()
    for node in ast.walk(tree):
        candidates: list[str] = []
        if isinstance(node, ast.Import):
            candidates.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                base = _relative_import_base(
                    current_module,
                    is_package,
                    node.level,
                    node.module,
                )
                if base:
                    candidates.append(base)
                    candidates.extend(
                        f"{base}.{alias.name}" for alias in node.names if alias.name != "*"
                    )
            elif node.module:
                candidates.append(node.module)
                candidates.extend(
                    f"{node.module}.{alias.name}" for alias in node.names if alias.name != "*"
                )

        for candidate in candidates:
            resolved = _longest_internal_match(candidate, known_modules)
            if resolved and resolved != current_module:
                dependencies.add(resolved)
    return tuple(sorted(dependencies))


def scan_repository(root: Path, config: Config | None = None) -> RepoGraph:
    root = root.resolve()
    if not root.is_dir():
        raise ValueError(f"not a directory: {root}")
    config = config or Config()
    roots = _resolved_roots(root, config)
    discovered: dict[str, tuple[Path, bool]] = {}
    diagnostics: list[Diagnostic] = []

    for source_root in roots:
        for current, directories, filenames in os.walk(source_root, followlinks=False):
            current_path = Path(current)
            relative_dir = current_path.relative_to(root)
            directories[:] = sorted(
                name
                for name in directories
                if name not in config.exclude
                and not _is_excluded(relative_dir / name, config.exclude)
            )
            for filename in sorted(filenames):
                if not filename.endswith(".py"):
                    continue
                path = current_path / filename
                try:
                    relative = path.relative_to(root).as_posix()
                    module_name = _module_name(path, source_root)
                except ValueError:
                    continue
                if not module_name:
                    continue
                if module_name in discovered:
                    diagnostics.append(
                        Diagnostic(
                            relative,
                            f"duplicate module name '{module_name}' also found at "
                            f"{discovered[module_name][0].relative_to(root).as_posix()}",
                        )
                    )
                    continue
                discovered[module_name] = (path, _is_test_file(path, root, config.test_paths))

    known_modules = set(discovered)
    nodes: dict[str, ModuleNode] = {}
    for module_name, (path, is_test) in sorted(discovered.items()):
        relative = path.relative_to(root).as_posix()
        try:
            source = path.read_text(encoding="utf-8")
            tree = ast.parse(source, filename=relative)
        except (OSError, UnicodeDecodeError) as exc:
            diagnostics.append(Diagnostic(relative, f"could not read Python source: {exc}"))
            nodes[module_name] = ModuleNode(module_name, relative, (), is_test)
            continue
        except SyntaxError as exc:
            message = f"line {exc.lineno or '?'}: {exc.msg}"
            diagnostics.append(Diagnostic(relative, message))
            nodes[module_name] = ModuleNode(module_name, relative, (), is_test, message)
            continue

        is_package = path.name == "__init__.py"
        dependencies = _resolve_imports(tree, module_name, is_package, known_modules)
        nodes[module_name] = ModuleNode(module_name, relative, dependencies, is_test)

    return RepoGraph(root, nodes, diagnostics, roots)
