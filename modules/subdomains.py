"""
Subdomain gathering: runs external tools + queries crt.sh and CertSpotter
(certificate transparency logs), which need no external binary — just requests.
"""

import requests
from core.config import SUBDOMAIN_TOOLS, CRTSH_ENABLED, CERTSPOTTER_ENABLED
from modules.generic import gather_category


def query_crtsh(domain: str, timeout: int = 20) -> list[str]:
    """Query crt.sh for certificates issued to *.domain."""
    url = f"https://crt.sh/?q=%25.{domain}&output=json"
    try:
        resp = requests.get(url, timeout=timeout)
        resp.raise_for_status()
        entries = resp.json()
        names = set()
        for entry in entries:
            for name in entry.get("name_value", "").split("\n"):
                name = name.strip().lstrip("*.")
                if name.endswith(domain):
                    names.add(name.lower())
        return sorted(names)
    except Exception as e:
        print(f"[!] crt.sh query failed: {e}")
        return []


def query_certspotter(domain: str, timeout: int = 20) -> list[str]:
    """Query CertSpotter's free API for certificates issued to *.domain."""
    url = f"https://api.certspotter.com/v1/issuances?domain={domain}&include_subdomains=true&expand=dns_names"
    try:
        resp = requests.get(url, timeout=timeout)
        resp.raise_for_status()
        entries = resp.json()
        names = set()
        for entry in entries:
            for name in entry.get("dns_names", []):
                name = name.strip().lstrip("*.")
                if name.endswith(domain):
                    names.add(name.lower())
        return sorted(names)
    except Exception as e:
        print(f"[!] CertSpotter query failed: {e}")
        return []


def gather_subdomains(domain: str, threads: int = 6) -> dict[str, list[str]]:
    """Runs every available subdomain tool plus crt.sh / CertSpotter in parallel."""
    results = gather_category("subdomains", SUBDOMAIN_TOOLS, domain, threads=threads)

    if CRTSH_ENABLED:
        print("[+] Querying crt.sh...")
        r = query_crtsh(domain)
        results["crtsh"] = r
        print(f"    -> crtsh: {len(r)} lines")

    if CERTSPOTTER_ENABLED:
        print("[+] Querying CertSpotter...")
        r = query_certspotter(domain)
        results["certspotter"] = r
        print(f"    -> certspotter: {len(r)} lines")

    return results
