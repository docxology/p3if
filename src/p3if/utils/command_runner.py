"""
Shared subprocess command runner for P3IF orchestrator tooling.

Moved from scripts/run_all.py (2026-09 audit): the subprocess/timeout/result
plumbing is importable and testable from src/; orchestrator scripts delegate
to this module.

Usage:
    from p3if.utils.command_runner import run_command

    code, stdout, stderr = run_command("python -m pytest tests/ -q", timeout=600)
"""

import os
import subprocess
from collections.abc import Mapping
from pathlib import Path


def run_command(
    cmd: str,
    cwd: Path | None = None,
    timeout: int = 300,
    project_root: Path | None = None,
) -> tuple[int, str, str]:
    """Run a shell command and capture output.

    Args:
        cmd: Command to run
        cwd: Working directory (defaults to project_root)
        timeout: Timeout in seconds
        project_root: Project root used for the PYTHONPATH bootstrap and as
            the default working directory

    Returns:
        Tuple of (return_code, stdout, stderr)
    """
    root = project_root or Path.cwd()
    try:
        # Set up environment with PYTHONPATH for p3if module
        env = os.environ.copy()
        src_path = str(root / "src")
        existing_path = env.get("PYTHONPATH", "")
        env["PYTHONPATH"] = (
            f"{src_path}:{root}:{existing_path}" if existing_path else f"{src_path}:{root}"
        )

        result = subprocess.run(
            cmd,
            shell=True,
            capture_output=True,
            text=True,
            cwd=cwd or root,
            timeout=timeout,
            env=env,
        )
        return result.returncode, result.stdout, result.stderr
    except subprocess.TimeoutExpired:
        return -1, "", f"Command timed out after {timeout}s"
    except Exception as e:
        return -1, "", str(e)


def run_argv(
    argv: list[str],
    *,
    cwd: Path | None = None,
    input_text: str = "",
    env: Mapping[str, str] | None = None,
    timeout: int = 120,
) -> str:
    """Run a tool with literal arguments and capture its UTF-8 output.

    Args:
        argv: Executable followed by separate arguments, without shell quoting.
        cwd: Optional working directory for resolving local resources.
        input_text: Text sent to the tool on standard input.
        env: Optional complete child environment.
        timeout: Time limit in seconds.

    Returns:
        The tool's standard output.

    Raises:
        ValueError: No executable was supplied.
        OSError: The executable could not be started.
        RuntimeError: The tool failed or exceeded the time limit.
    """
    if not argv:
        raise ValueError("expected an executable")
    tool = Path(argv[0]).name
    try:
        result = subprocess.run(
            argv,
            cwd=cwd,
            env=env,
            input=input_text,
            capture_output=True,
            encoding="utf-8",
            timeout=timeout,
            check=True,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(f"{tool} timed out after {timeout}s") from exc
    except subprocess.CalledProcessError as exc:
        raise RuntimeError(f"{tool} failed ({exc.returncode}): {exc.stderr[-1000:]}") from exc
    return result.stdout
