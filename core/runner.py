"""
Handles execution of external recon tools as subprocesses,
in parallel, with timeouts and clean error handling.
"""

import subprocess
import concurrent.futures
from core.config import DEFAULT_TIMEOUT, DEFAULT_THREADS


def run_command(command: list[str], timeout: int = DEFAULT_TIMEOUT) -> list[str]:
    """Run one command, return its stdout lines. Never raises - logs and returns []."""
    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        if result.returncode != 0 and not result.stdout:
            print(f"[!] {command[0]} exited {result.returncode}: {result.stderr.strip()[:200]}")
        return [line.strip() for line in result.stdout.splitlines() if line.strip()]
    except FileNotFoundError:
        print(f"[!] {command[0]} not found on PATH — skipping")
        return []
    except subprocess.TimeoutExpired:
        print(f"[!] {command[0]} timed out after {timeout}s — skipping")
        return []
    except Exception as e:
        print(f"[!] Unexpected error running {command[0]}: {e}")
        return []


def run_many(tool_commands: dict[str, list[str]], threads: int = DEFAULT_THREADS) -> dict[str, list[str]]:
    """
    Run several tools in parallel.
    tool_commands: {tool_name: command_list}
    Returns: {tool_name: [output_lines]}
    """
    results: dict[str, list[str]] = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=threads) as executor:
        futures = {
            executor.submit(run_command, cmd): name
            for name, cmd in tool_commands.items()
        }
        for future in concurrent.futures.as_completed(futures):
            name = futures[future]
            output = future.result()
            results[name] = output
            print(f"    -> {name}: {len(output)} lines")
    return results
