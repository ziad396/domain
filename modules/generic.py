"""
Generic runner for any tool category defined in core/config.py.
Handles the common case: tool takes a single positional argument
(domain, or an input file for tools that need a resolved list).
"""

from core.config import available_tools, missing_tools, MANUAL_TOOLS
from core.runner import run_many


def gather_category(category_name: str, tool_dict: dict, arg: str, threads: int = 6) -> dict[str, list[str]]:
    """
    Runs every available tool in a category against `arg`
    (a domain, or a file path for tools that need pre-resolved input).
    Returns {tool_name: [output_lines]}.
    """
    tools_to_run = available_tools(tool_dict)
    skipped = missing_tools(tool_dict)
    if skipped:
        print(f"[i] [{category_name}] Not installed, skipping: {', '.join(skipped)}")

    manual_here = [t for t in tool_dict if t in MANUAL_TOOLS]
    for t in manual_here:
        print(f"[i] [{category_name}] {t} needs manual driving: {MANUAL_TOOLS[t]}")

    commands = {}
    for name in tools_to_run:
        try:
            commands[name] = tool_dict[name](arg)
        except Exception as e:
            print(f"[!] [{category_name}] Could not build command for {name}: {e}")

    if not commands:
        print(f"[i] [{category_name}] No runnable tools found — install some or check config.py")
        return {}

    print(f"[+] [{category_name}] Running {len(commands)} tool(s)...")
    return run_many(commands, threads=threads)
