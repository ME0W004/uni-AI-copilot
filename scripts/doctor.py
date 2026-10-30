#!/usr/bin/env python3
"""Environment and Dependency Diagnostic Script for University Knowledge Assistant.

Checks installed development tools, Python version, virtual environment status,
and core repository dependencies without installing or modifying software.
"""

import os
import shutil
import subprocess
import sys
from importlib.util import find_spec
from pathlib import Path


def print_check(name: str, passed: bool, detail: str) -> None:
    """Print check status with colorized tag."""
    status_tag = "[OK]" if passed else "[FAIL]"
    print(f"{status_tag} {name}: {detail}")


def check_python_version() -> bool:
    """Verify Python version is 3.12 or higher."""
    major, minor, micro = sys.version_info[:3]
    version_str = f"{major}.{minor}.{micro}"
    passed = (major == 3 and minor >= 12) or major > 3
    print_check(
        "Python Version",
        passed,
        f"{version_str} (>= 3.12 required)" if not passed else version_str,
    )
    return passed


def check_tool(tool_name: str, min_version_desc: str = "") -> bool:
    """Check whether a command-line tool is available in PATH."""
    path = shutil.which(tool_name)
    if not path:
        print_check(f"Tool '{tool_name}'", False, "Not found in system PATH")
        return False

    try:
        result = subprocess.run(
            [tool_name, "--version"],
            capture_output=True,
            text=True,
            check=False,
            timeout=5,
        )
        version_output = result.stdout.strip() or result.stderr.strip()
        version_line = version_output.split("\n")[0] if version_output else "Available"
        print_check(f"Tool '{tool_name}'", True, f"{version_line} ({path})")
        return True
    except Exception as e:
        print_check(f"Tool '{tool_name}'", True, f"Found at {path} (version query failed: {e})")
        return True


def check_virtualenv() -> bool:
    """Check if script is executing inside a virtual environment."""
    in_venv = sys.prefix != sys.base_prefix or "VIRTUAL_ENV" in os.environ
    venv_path = sys.prefix if in_venv else "None"
    print_check("Virtual Environment", in_venv, venv_path)
    return in_venv


def check_python_package(package_name: str, import_name: str | None = None) -> bool:
    """Check if a Python package can be imported."""
    mod = import_name or package_name
    spec = find_spec(mod)
    passed = spec is not None
    print_check(f"Python Package '{package_name}'", passed, "Installed" if passed else "Missing")
    return passed


def check_directory_structure() -> bool:
    """Verify mandatory directory roots exist."""
    required_paths = [
        Path("src/university_rag"),
        Path("docs/architecture"),
        Path("docs/contracts"),
        Path("docs/research"),
        Path("docs/development"),
        Path("knowledge_base/raw"),
        Path(".agents/rules"),
        Path(".agents/skills"),
        Path("tests"),
    ]

    all_exist = True
    for p in required_paths:
        exists = p.exists()
        if not exists:
            print_check(f"Directory '{p}'", False, "Missing")
            all_exist = False

    if all_exist:
        print_check(
            "Directory Structure", True, "All structural packages and documentation roots present"
        )

    return all_exist


def main() -> int:
    """Run all diagnostics and return exit code."""
    print("=" * 65)
    print(" University Knowledge Assistant — Environment Diagnostic Doctor")
    print("=" * 65)

    checks = [
        check_python_version(),
        check_tool("uv"),
        check_tool("git"),
        check_virtualenv(),
        check_directory_structure(),
    ]

    print("\nVerifying Core & Dev Python Packages:")
    package_checks = [
        check_python_package("fastapi"),
        check_python_package("pydantic"),
        check_python_package("pydantic-settings", "pydantic_settings"),
        check_python_package("httpx"),
        check_python_package("pytest"),
        check_python_package("ruff"),
        check_python_package("mypy"),
        check_python_package("jsonschema"),
    ]

    checks.extend(package_checks)

    print("-" * 65)
    all_passed = all(checks)
    if all_passed:
        print("[SUCCESS] All environment requirements and dependencies are verified!")
        print("System is ready for development.\n")
        return 0
    else:
        print("[WARNING] One or more diagnostic checks failed.")
        print("Please review the missing dependencies above and run 'uv sync'.\n")
        return 1


if __name__ == "__main__":
    sys.exit(main())
