"""
Central config for the recon framework — tools organized by recon phase.

Each category maps tool_name -> a function that builds the CLI command.
Some tools need extra inputs (wordlist, resolvers, input file, token) —
those are documented and read from config values below instead of being
hardcoded, so you only need to edit this file once.

Tools that are GUI-first or interactive-shell-first (Maltego, Recon-ng,
SpiderFoot's web UI) are listed in MANUAL_TOOLS for visibility, but are
not auto-run — they need a human driving them.
"""

import shutil
import os

# ---- User-editable defaults for tools that need more than a domain ----
DEFAULT_WORDLIST = "wordlists/subdomains.txt"     # for gobuster/shuffledns/puredns
DEFAULT_RESOLVERS = "wordlists/resolvers.txt"      # for shuffledns/puredns/massdns
GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "")  # for github-subdomains

# ============================================================
# 1. Domain collection (passive / OSINT-heavy)
# ============================================================
DOMAINS_TOOLS = {
    "subfinder": lambda d: ["subfinder", "-d", d, "-silent"],
    "amass": lambda d: ["amass", "enum", "-passive", "-d", d],
    "assetfinder": lambda d: ["assetfinder", "--subs-only", d],
    "theharvester": lambda d: ["theHarvester", "-d", d, "-b", "all"],
    "whois": lambda d: ["whois", d],
    "asnmap": lambda d: ["asnmap", "-d", d, "-silent"],
}

# ============================================================
# 2. Subdomain enumeration
# ============================================================
SUBDOMAIN_TOOLS = {
    "subfinder": lambda d: ["subfinder", "-d", d, "-silent"],
    "amass": lambda d: ["amass", "enum", "-passive", "-d", d],
    "assetfinder": lambda d: ["assetfinder", "--subs-only", d],
    "findomain": lambda d: ["findomain", "-t", d, "-q"],
    "github-subdomains": lambda d: ["github-subdomains", "-d", d, "-t", GITHUB_TOKEN],
    "dnsrecon": lambda d: ["dnsrecon", "-d", d],
    "dnsenum": lambda d: ["dnsenum", d],
    "fierce": lambda d: ["fierce", "--domain", d],
    "sublist3r": lambda d: ["sublist3r", "-d", d],
    "knockpy": lambda d: ["knockpy", d],
    "gobuster-dns": lambda d: ["gobuster", "dns", "-d", d, "-w", DEFAULT_WORDLIST, "-q"],
    "shuffledns": lambda d: ["shuffledns", "-d", d, "-w", DEFAULT_WORDLIST, "-r", DEFAULT_RESOLVERS, "-silent"],
    "puredns": lambda d: ["puredns", "bruteforce", DEFAULT_WORDLIST, d, "-r", DEFAULT_RESOLVERS],
}

# ============================================================
# 2b. URL discovery (archive/crawler based)
# ============================================================
URL_TOOLS = {
    "gau": lambda d: ["gau", "--subs", d],
    "waybackurls": lambda d: ["waybackurls", d],
    "katana": lambda d: ["katana", "-u", f"https://{d}", "-silent", "-jc"],
}

# ============================================================
# 3. IP extraction / DNS resolution (needs a subdomain list, not a domain)
# ============================================================
IP_TOOLS = {
    "dnsx": lambda infile: ["dnsx", "-l", infile, "-a", "-resp", "-silent"],
    "dig": lambda d: ["dig", d, "ANY", "+noall", "+answer"],
    "host": lambda d: ["host", d],
    "nslookup": lambda d: ["nslookup", d],
    "nmap": lambda d: ["nmap", "-sn", d],
}

# ============================================================
# 4. DNS enumeration (records, zone info)
# ============================================================
DNS_ENUM_TOOLS = {
    "dnsrecon": lambda d: ["dnsrecon", "-d", d],
    "dnsenum": lambda d: ["dnsenum", d],
    "dig": lambda d: ["dig", d, "ANY", "+noall", "+answer"],
    "host": lambda d: ["host", "-a", d],
    "nslookup": lambda d: ["nslookup", "-type=any", d],
    "fierce": lambda d: ["fierce", "--domain", d],
}

# ============================================================
# 5. Reverse DNS / Reverse IP (input: a file of IPs)
# ============================================================
REVERSE_DNS_TOOLS = {
    "hakrevdns": lambda infile: ["hakrevdns", "-f", infile],
    "dnsx": lambda infile: ["dnsx", "-l", infile, "-ptr", "-resp", "-silent"],
}

# ============================================================
# 6. Certificate transparency
# ============================================================
CERT_TRANSPARENCY_TOOLS = {
    "subfinder": lambda d: ["subfinder", "-d", d, "-silent", "-sources", "crtsh"],
    "amass": lambda d: ["amass", "enum", "-passive", "-d", d],
    # crt.sh and CertSpotter are plain HTTPS requests, handled in modules/subdomains.py
}
CRTSH_ENABLED = True
CERTSPOTTER_ENABLED = True

# ============================================================
# 7. Live host discovery
# ============================================================
LIVE_HOSTS_TOOLS = {
    "httpx": lambda infile: ["httpx", "-l", infile, "-silent", "-status-code", "-title", "-tech-detect"],
    "httprobe": lambda infile: ["httprobe"],  # reads domains from stdin
    "naabu": lambda d: ["naabu", "-host", d, "-silent"],
    "nmap": lambda d: ["nmap", "-sV", "--top-ports", "100", d],
}

# ============================================================
# 8. OSINT (people, docs, metadata — not just infra)
# ============================================================
OSINT_TOOLS = {
    "theharvester": lambda d: ["theHarvester", "-d", d, "-b", "all"],
    "metagoofil": lambda d: ["metagoofil", "-d", d, "-t", "pdf,doc,docx,xlsx", "-l", "20", "-o", "metagoofil_out"],
    # exiftool runs on downloaded files, not the domain directly — see README
}

# ============================================================
# 9. ASN information
# ============================================================
ASN_TOOLS = {
    "asnmap": lambda d: ["asnmap", "-d", d, "-silent"],
    "amass": lambda d: ["amass", "intel", "-org", d],
    "whois": lambda d: ["whois", d],
}

# ============================================================
# 10. Port scanning (input: an IP or resolved host)
# ============================================================
PORT_SCAN_TOOLS = {
    "naabu": lambda target: ["naabu", "-host", target, "-silent"],
    "nmap": lambda target: ["nmap", "-sV", target],
    "masscan": lambda target: ["masscan", target, "-p1-65535", "--rate=1000"],
    "rustscan": lambda target: ["rustscan", "-a", target],
}

# ============================================================
# GUI-first / interactive-shell tools — not auto-runnable, listed for visibility
# ============================================================
MANUAL_TOOLS = {
    "recon-ng": "Interactive shell with its own module/workspace system — drive it manually or script its console commands separately.",
    "spiderfoot": "Best used via its own web UI (sf.py -l 127.0.0.1:5001); has a CLI but the workflow is module-heavy, not a single command.",
    "maltego": "GUI-only transform graph tool — no meaningful CLI automation path.",
    "exiftool": "Runs on downloaded files (from metagoofil, etc.), not directly on a domain.",
}

ALL_CATEGORIES = {
    "domains": DOMAINS_TOOLS,
    "subdomains": SUBDOMAIN_TOOLS,
    "urls": URL_TOOLS,
    "ips": IP_TOOLS,
    "dns-enum": DNS_ENUM_TOOLS,
    "reverse-dns": REVERSE_DNS_TOOLS,
    "cert-transparency": CERT_TRANSPARENCY_TOOLS,
    "live-hosts": LIVE_HOSTS_TOOLS,
    "osint": OSINT_TOOLS,
    "asn": ASN_TOOLS,
    "port-scan": PORT_SCAN_TOOLS,
}

DEFAULT_TIMEOUT = 300  # seconds per tool
DEFAULT_THREADS = 6


def available_tools(tool_dict: dict) -> list[str]:
    """Return only the tools from a given dict that are actually installed."""
    return [name for name in tool_dict if shutil.which(name) is not None]


def missing_tools(tool_dict: dict) -> list[str]:
    """Return tools that are configured but not found on PATH."""
    installed = available_tools(tool_dict)
    return [name for name in tool_dict if name not in installed]
