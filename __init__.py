"""global-business-culture plugin — registration.

Registers three deterministic culture-analysis tools, an in-session
``/culture <country> [task]`` command, and a bundled practitioner playbook
skill (``global-business-culture:business-culture-playbook``).
"""

import json
import logging
from pathlib import Path

try:  # normal case: imported as a package by the Hermes plugin loader
    from . import schemas, tools
except ImportError:  # imported bare (pytest walking the dash-named dir)
    import schemas  # noqa: F401  (plugin dir is on sys.path via conftest.py)
    import tools

logger = logging.getLogger(__name__)

_SKILL_MD = Path(__file__).resolve().parent / "skills" / "business-culture-playbook" / "SKILL.md"


def _format_slash_brief(raw_args):
    """Implement /culture <country> [task] as a compact markdown brief."""
    try:
        parts = tools._clip((raw_args or "").strip()).split()
        if not parts:
            return (
                "Usage: /culture <country> [task] — e.g. /culture South Korea negotiation.\n"
                "Tasks: " + _TASK_LIST + "."
            )
        name, used, _sug = tools.resolve_country_prefix(parts)
        country = " ".join(parts[:used]) if name else parts[0]
        task = " ".join(parts[used:] if name else parts[1:]) or None
        payload = {"country": country}
        if task:
            payload["task"] = task
        data = json.loads(tools.culture_brief(payload))
        if "error" in data:
            sug = ", ".join(data.get("suggestions", [])[:6]) or "-"
            return "Not found: %s\nTry: %s" % (country, sug)
        lines = ["**%s** — %s | %s | Lewis: %s" % (
            data["country"],
            data["positioning"]["region"].split("(")[0].strip(),
            data["positioning"]["globe_cluster"],
            data["positioning"]["lewis_type"],
        )]
        if data.get("data_note"):
            lines.append("_%s_" % data["data_note"])
        lines.append("")
        lines.append("**Trust:** " + data["trust_currency"])
        lines.append("**Decisions:** " + data["decision_path"])
        lines.append("**Communication:** " + data["communication"])
        lines.append("**Contracts:** " + data["contract_treatment"])
        if data.get("task_hint"):
            lines.append("**Task hint (%s):** %s" % (data["task"], data["task_hint"]))
        lines.append("")
        lines.append("**Country highlights:**")
        for h in data.get("country_highlights", [])[:5]:
            lines.append("• " + h)
        lines.append("")
        lines.append("**Taboos:**")
        for t in data.get("taboos", [])[:3]:
            lines.append("• " + t)
        lines.append("")
        lines.append("Deeper: culture_gap_analysis(home='%s') for ranked misread risks." % data["country"])
        return "\n".join(lines)
    except Exception as exc:  # never raise from a command handler
        return "culture command failed: %s" % exc


_TASK_LIST = "negotiation, first meeting, management, communication, payment, gift, hiring, trip"


def _format_slash_gap(raw_args):
    """Implement /culture-gap <home> <host> [task] as a compact markdown summary."""
    try:
        parts = tools._clip((raw_args or "").strip()).split()
        usage = (
            "Usage: /culture-gap <home> <host> [task] — e.g. /culture-gap Laos Australia negotiation "
            "or /culture-gap United States to Japan first meeting.\nTasks: " + _TASK_LIST + "."
        )
        if len(parts) < 2:
            return usage
        home, used_h, sug_h = tools.resolve_country_prefix(parts)
        if not home:
            return "Home country not found: %s\nTry: %s" % (parts[0], ", ".join(sug_h[:6]) or "-")
        rest = parts[used_h:]
        while rest and rest[0].lower() in tools._SEPARATORS:
            rest = rest[1:]
        host, used_o, sug_o = tools.resolve_country_prefix(rest)
        if not host:
            return "Host country not found: %s\nTry: %s" % (
                rest[0] if rest else "(missing)", ", ".join(sug_o[:6]) or "-")
        task = " ".join(rest[used_o:]) or None
        payload = {"home_country": home, "host_country": host}
        if task:
            payload["task"] = task
        data = json.loads(tools.culture_gap_analysis(payload))
        if "error" in data:
            return data["error"]
        lines = ["**%s → %s** (task: %s)" % (data["home_country"], data["host_country"], data["task"])]
        if data.get("data_note"):
            lines.append("_%s_" % data["data_note"])
        lines.append("")
        lines.append("**Top actions:**")
        for i, a in enumerate(data.get("top_actions", []), 1):
            lines.append("%d. %s" % (i, a))
        if data.get("biggest_gaps"):
            lines.append("")
            lines.append("**Biggest gaps:**")
            for g in data["biggest_gaps"]:
                lines.append("• " + g)
        flags = data.get("value_flags", [])
        if flags:
            lines.append("")
            lines.append("**Value differences:**")
            for f in flags[:4]:
                lines.append("• %s — %s" % (f["note"], f["meaning"]))
        lines.append("")
        lines.append("Full detail: culture_gap_analysis(home_country='%s', host_country='%s')." % (home, host))
        return "\n".join(lines)
    except Exception as exc:  # never raise from a command handler
        return "culture-gap command failed: %s" % exc


def register(ctx):
    """Wire schemas to handlers; register tools, the /culture command, and the skill."""
    ctx.register_tool(
        name="culture_brief",
        toolset="culture",
        schema=schemas.CULTURE_BRIEF,
        handler=tools.culture_brief,
    )
    ctx.register_tool(
        name="culture_gap_analysis",
        toolset="culture",
        schema=schemas.CULTURE_GAP_ANALYSIS,
        handler=tools.culture_gap_analysis,
    )
    ctx.register_tool(
        name="culture_countries",
        toolset="culture",
        schema=schemas.CULTURE_COUNTRIES,
        handler=tools.culture_countries,
    )

    ctx.register_command(
        "culture",
        _format_slash_brief,
        description="Business-culture brief for a country (/culture Japan negotiation)",
        args_hint="<country> [task]",
    )
    ctx.register_command(
        "culture-gap",
        _format_slash_gap,
        description="Ranked cultural gaps and top actions (/culture-gap Laos Australia negotiation)",
        args_hint="<home> <host> [task]",
    )

    if _SKILL_MD.exists():
        ctx.register_skill(
            "business-culture-playbook",
            _SKILL_MD,
            description=(
                "Practitioner playbook for cross-border deals: stalled-deal diagnosis, first visits, "
                "negotiation prep, emails and feedback across cultures, ASEAN/frontier-market overlay."
            ),
        )
    else:  # pragma: no cover - packaging error guard
        logger.warning("global-business-culture: bundled SKILL.md missing at %s", _SKILL_MD)
