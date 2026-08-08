"""
URL gathering: runs archive/crawler-based tools (gau, waybackurls, katana)
and probes a URL/subdomain list with httpx to find what's actually alive.
"""

import subprocess
from core.config import URL_TOOLS, LIVE_HOSTS_TOOLS
from modules.generic import gather_category


def gather_urls(domain: str, threads: int = 6) -> dict[str, list[str]]:
    """Runs every available URL discovery tool in parallel."""
    return gather_category("urls", URL_TOOLS, domain, threads=threads)


def probe_live_hosts(input_file: str, timeout: int = 300) -> list[str]:
    """Runs httpx against a file of subdomains/URLs to check which are live."""
    command = LIVE_HOSTS_TOOLS["httpx"](input_file)
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=timeout)
        return [line.strip() for line in result.stdout.splitlines() if line.strip()]
    except FileNotFoundError:
        print("[!] httpx not found on PATH — skipping live-host probing")
        return []
    except subprocess.TimeoutExpired:
        print(f"[!] httpx timed out after {timeout}s")
        return []
