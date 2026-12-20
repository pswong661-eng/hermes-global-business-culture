"""Tool handlers — deterministic cross-cultural analysis over bundled research data.

Design rules (Hermes plugin contract):
1. Handlers receive ``args: dict`` and return a JSON string — ALWAYS, even on error.
2. Never raise. Catch everything and return error JSON.
3. Accept ``**kwargs`` for forward compatibility.
4. Pure stdlib, no network, no filesystem writes: safe offline enterprise use.
"""

import difflib
import json
import unicodedata
from pathlib import Path

_PLUGIN_DIR = Path(__file__).resolve().parent

# ---------------------------------------------------------------- data loading

def _load(name):
    path = _PLUGIN_DIR / "data" / name
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception as exc:  # pragma: no cover - defensive
        return {"_load_error": "Could not read %s: %s" % (name, exc)}

try:
    _COUNTRIES_DOC = _load("countries.json")
    _REGIONS_DOC = _load("regions.json")
    COUNTRIES = _COUNTRIES_DOC.get("countries", {})
    REGIONS = _REGIONS_DOC.get("regions", {})
except Exception:  # pragma: no cover - defensive
    COUNTRIES, REGIONS = {}, {}

# Meyer scale definitions: key -> (label, low pole, high pole)
MEYER_SCALES = [
    ("comm", "Communicating", "low-context (explicit, precise)", "high-context (implicit, layered)"),
    ("eval", "Evaluating", "direct negative feedback", "indirect negative feedback"),
    ("lead", "Leading", "egalitarian (boss as peer)", "hierarchical (status distance)"),
    ("decide", "Deciding", "consensual (group decides)", "top-down (boss decides)"),
    ("trust", "Trusting", "task-based trust", "relationship-based trust"),
    ("dis", "Disagreeing", "confrontational (open debate)", "avoids confrontation (harmony)"),
    ("sched", "Scheduling", "linear-time (agenda, punctuality)", "flexible-time (relationships > clock)"),
    ("pers", "Persuading", "applications-first (conclusion up front)", "principles-first (theory first)"),
]

# Value-orientation bands: the authors' own 1-5 estimates (not proprietary scores).
BAND_LABELS = {1: "very low", 2: "low", 3: "medium", 4: "high", 5: "very high"}
VALUE_DIMS = [
    ("hierarchy", "Hierarchy acceptance"),
    ("individualism", "Individualism"),
    ("achievement", "Achievement drive"),
    ("uncertainty", "Uncertainty avoidance"),
    ("long_term", "Long-term orientation"),
    ("indulgence", "Indulgence"),
]

# What a 2+ band value gap means when the HOST is higher / lower than home.
_VALUE_MEANINGS = {
    "hierarchy": {
        "higher": "Host expects more deference to rank: titles, seniority order, and decisions routed through the top.",
        "lower": "Host expects flatter interaction: juniors speak up, first names come quickly, rank carries less weight.",
    },
    "individualism": {
        "higher": "Host values personal initiative and individual accountability; appeals to group loyalty carry less weight.",
        "lower": "Host thinks in groups: family, team and network obligations shape decisions; build the relationship with the group, not only the individual.",
    },
    "achievement": {
        "higher": "Host rewards competition, assertiveness and visible results; heavy modesty can read as lack of confidence.",
        "lower": "Host prizes consensus, modesty and care; hard selling and self-promotion can backfire.",
    },
    "uncertainty": {
        "higher": "Host wants structure: detailed plans, written terms, contingencies and references before committing.",
        "lower": "Host is comfortable improvising: heavy process and very long contracts can read as distrust or slowness.",
    },
    "long_term": {
        "higher": "Host plans long-term and pragmatically; durable partnership matters more than quick wins.",
        "lower": "Host leans to near-term results and established tradition; show early, concrete benefits.",
    },
    "indulgence": {
        "higher": "Host is relaxed about leisure and enjoyment; social warmth and informality help.",
        "lower": "Host values restraint and duty; keep socialising measured and formal at first.",
    },
}

# What a large gap on each scale means when the HOST is HIGHER / LOWER than home,
# plus the adaptation move. Written as (misread_risk, adaptation).
_GAP_MEANINGS = {
    "comm": {
        "higher": (
            "Host reads messages through context, relationships and what is NOT said. Your explicit "
            "directness may read as blunt or naive; their 'yes' may mean only 'I hear you'.",
            "Slow down, confirm understanding through a trusted intermediary, put key points in writing "
            "AFTER the meeting, listen for silence and hesitation as signals.",
        ),
        "lower": (
            "Host expects explicit, precise, written communication. Your implied meanings and softened "
            "phrasing read as evasive or unclear.",
            "Say exactly what you mean in writing; state conclusions and deadlines plainly; do not rely "
            "on shared context.",
        ),
    },
    "eval": {
        "higher": (
            "Host gives negative feedback indirectly (upgraders, private channels, third parties). Your "
            "direct criticism — even of work, not people — causes public loss of face.",
            "Wrap criticism: 'have you considered...', deliver hard messages privately or through a "
            "senior intermediary, praise publicly and correct privately.",
        ),
        "lower": (
            "Host gives blunt negative feedback as professional respect and expects the same back. Your "
            "softened hedging reads as unclear or even dishonest.",
            "Take blunt feedback as engagement, not offence; answer criticism with facts, not emotion; "
            "be specific about problems.",
        ),
    },
    "lead": {
        "higher": (
            "Host respects steep hierarchy: titles, seniority and protocol. Bypassing the senior person "
            "or treating the boss as a peer damages the relationship.",
            "Address and defer to the most senior person, use titles, send your own most-senior "
            "representative, never skip levels.",
        ),
        "lower": (
            "Host runs flat: the junior engineer may contradict the CEO and first names are immediate. "
            "Your formality reads as stiff or evasive.",
            "Drop the ceremony, engage everyone in the room as an equal, expect decisions to be "
            "challenged on merit regardless of rank.",
        ),
    },
    "decide": {
        "higher": (
            "The boss decides — quickly and personally. Endless group alignment looks weak; the deal "
            "lives or dies with one person.",
            "Identify and cultivate the single decision-maker; get their private blessing; expect fast "
            "verbal decisions that formal paper follows later.",
        ),
        "lower": (
            "Decisions are consensual: nemawashi-style alignment before the meeting. Your pressure for a "
            "fast decision feels aggressive and forces a face-losing answer.",
            "Socialize the idea with each stakeholder before the meeting; accept slow pre-alignment; "
            "once decided, the decision is solid and execution fast.",
        ),
    },
    "trust": {
        "higher": (
            "Host builds trust through meals, time, family talk and favors — contracts come AFTER "
            "confidence. Task-first behavior reads as cold and untrustworthy.",
            "Invest relationship time BEFORE negotiating terms: multiple meals, personal questions, "
            "patience; count months, not meetings.",
        ),
        "lower": (
            "Host builds trust through competence and delivery — dinners do not substitute for "
            "credentials. Relationship-first approaches can read as time-wasting or manipulative.",
            "Lead with track record, references, data and clean contracts; keep meetings efficient; "
            "deliver early to build credit.",
        ),
    },
    "dis": {
        "higher": (
            "Host avoids open disagreement to preserve harmony. Your devil's-advocate debating reads as "
            "hostility; their silence in the meeting hides real objections.",
            "Do not push for public debate; surface objections one-on-one afterwards; read warm "
            "agreement as politeness and verify through allies.",
        ),
        "lower": (
            "Host treats open disagreement as intellectual honesty and engagement. Your harmony-preserving "
            "silence reads as having no ideas or no spine.",
            "State your position and defend it with energy; do not take challenge personally; a heated "
            "exchange is often the start of the deal, not the end.",
        ),
    },
    "sched": {
        "higher": (
            "Host treats time as elastic: meetings start late, run long, and get interrupted — and "
            "deadlines are aspirations. Your clock discipline can read as distrust.",
            "Build 2-3x schedule slack, confirm everything the day before, keep warm personal follow-up, "
            "never show visible impatience.",
        ),
        "lower": (
            "Host treats the agenda and the clock as a contract. Lateness, overruns and reopened "
            "schedules read as disrespect or incompetence.",
            "Arrive 10 minutes early, send agendas ahead, end on time, treat deadlines as binding "
            "promises.",
        ),
    },
    "pers": {
        "higher": (
            "Host wants principles and method first — the 'why' and the theory before any "
            "recommendation. Leading with your conclusion reads as unsophisticated.",
            "Present the framework, method and reasoning first; let the conclusion arrive as a logical "
            "consequence; expect longer analysis phases.",
        ),
        "lower": (
            "Host wants the answer up front — executive summary, then support. Your methodical "
            "theory-first build-up reads as waffle.",
            "Lead with the recommendation and headline numbers; keep methodology in an appendix; expect "
            "interruptions with 'so what's the answer'.",
        ),
    },
}

# Same-side gaps: both cultures lean to the same pole, host further or less far.
# Keyed by direction (host higher / lower on the 0-100 scale), so the wording is
# relative ("more explicit than you") and holds on either side of the midpoint.
# Each entry: (how the host differs, adaptation).
_SAME_SIDE = {
    "comm": {
        "higher": ("more context-dependent than you",
                   "Say less outright, read silences, and confirm key points privately or in a gentle written follow-up."),
        "lower": ("more explicit than you",
                  "State key points and deadlines more plainly than you would at home, and confirm them in writing."),
    },
    "eval": {
        "higher": ("more indirect with criticism than you",
                   "Soften negative feedback a notch further and deliver it privately."),
        "lower": ("more direct with criticism than you",
                  "Expect franker feedback than you are used to, and be a little more specific about problems yourself."),
    },
    "lead": {
        "higher": ("more hierarchical than you",
                   "Add a little more formality: titles, seniority order, and the senior person first."),
        "lower": ("flatter than you",
                  "Relax protocol a notch: engage the whole room and expect rank to matter a bit less."),
    },
    "decide": {
        "higher": ("more top-down than you",
                   "Put more effort into the main decision-maker and expect quicker verbal decisions."),
        "lower": ("more consensus-driven than you",
                  "Allow extra time to align each stakeholder before asking for a decision."),
    },
    "trust": {
        "higher": ("more relationship-based than you",
                   "Invest even more relationship time than you would at home before negotiating terms."),
        "lower": ("more task-based than you",
                  "Relationships still matter, but bring more evidence alongside them: references, data and visible follow-through."),
    },
    "dis": {
        "higher": ("more harmony-seeking than you",
                   "Tone down open debate and raise objections one-on-one."),
        "lower": ("more open to debate than you",
                  "Expect more open challenge than at home and engage with it on the merits."),
    },
    "sched": {
        "higher": ("more flexible with time than you",
                   "Build extra slack into schedules and confirm appointments the day before."),
        "lower": ("more clock-driven than you",
                  "Tighten your timekeeping: arrive early, keep to the agenda, and treat deadlines as firm."),
    },
    "pers": {
        "higher": ("more principles-first than you",
                   "Give more of the reasoning and method before your recommendation."),
        "lower": ("more applications-first than you",
                  "Bring your recommendation forward and keep the method shorter."),
    },
}

# Task families -> weights per Meyer key (default 1.0)
_TASK_WEIGHTS = {
    "negotiation": {"trust": 1.7, "decide": 1.4, "dis": 1.3, "comm": 1.2, "sched": 1.1},
    "first_meeting": {"comm": 1.5, "trust": 1.4, "lead": 1.3, "eval": 1.1},
    "management": {"lead": 1.7, "eval": 1.5, "dis": 1.5},
    "communication": {"comm": 1.7, "eval": 1.4, "dis": 1.3},
    "payment": {"trust": 1.6, "sched": 1.4, "decide": 1.2},
    "trip": {"sched": 1.5, "lead": 1.3, "trust": 1.2, "comm": 1.1},
    "gift": {"trust": 1.5, "lead": 1.4, "comm": 1.3},
    "hiring": {"lead": 1.5, "eval": 1.4, "comm": 1.3, "dis": 1.2, "pers": 1.2},
}

_TASK_HINTS = {
    "negotiation": "Anchor patiently, keep warmth while holding position, and remember a signed term sheet is the START of the relationship in relationship-based cultures — maintenance calls are part of the deal.",
    "first_meeting": "Bring your most senior credible person, respect titles and seating, let the host set pace and small-talk length, and exchange cards/contacts with ceremony where expected.",
    "management": "Give feedback privately and indirectly in high-context cultures (public correction causes resignations), and use one-on-ones to learn what the group will not say openly.",
    "communication": "Match directness to the host's Evaluating position: soften or sharpen your emails, put conclusions first or last, and follow verbal agreements with gentle written summaries.",
    "payment": "In relationship-first cultures, payment follows personal confidence more than invoice terms: maintain warm senior-to-senior contact, expect schedule slip, and avoid threatening escalation paths as a first move.",
    "gift": "Match the gift to the relationship stage and the recipient's seniority; give and receive with both hands where that is customary; avoid locally unlucky items (the country highlights list specifics). Before any gift to officials or state-company staff, check anti-corruption rules: FCPA, UK Bribery Act, local law and company policy.",
    "hiring": "Read interviews through the candidate's culture: modesty can hide strong results in group-oriented cultures, and deference can look like low initiative in hierarchical ones. Ask for specific examples, explain how decisions and feedback work in your team, and check references through trusted networks where relationships carry weight.",
    "trip": "Confirm every appointment the day before, build slack for late starts and extended hospitality, and never cut a courtesy ritual short to 'save time' — the ritual IS the business.",
}

# Word stems -> task. A stem matches a whole word that starts with it
# ("negotiat" matches "negotiation", "negotiating"); short stems match exactly.
_TASK_STEMS = [
    ("negotiat", "negotiation"), ("deal", "negotiation"), ("sales", "negotiation"),
    ("selling", "negotiation"), ("contract", "negotiation"), ("bargain", "negotiation"),
    ("partnership", "negotiation"),
    ("manag", "management"), ("feedback", "management"), ("team", "management"),
    ("supervis", "management"),
    ("email", "communication"), ("e mail", "communication"), ("messag", "communication"),
    ("writ", "communication"), ("communicat", "communication"), ("letter", "communication"),
    ("payment", "payment"), ("pay", "payment"), ("collect", "payment"), ("invoice", "payment"),
    ("debt", "payment"), ("overdue", "payment"),
    ("gift", "gift"),
    ("hiring", "hiring"), ("hire", "hiring"), ("recruit", "hiring"), ("interview", "hiring"),
    ("candidate", "hiring"),
    ("trip", "trip"), ("travel", "trip"), ("journey", "trip"),
    ("meeting", "first_meeting"), ("meet", "first_meeting"), ("visit", "first_meeting"),
    ("intro", "first_meeting"),
]
_SHORT_STEM = 4  # stems shorter than this must match a whole word exactly

# Country aliases: normalized alias -> canonical name
_ALIASES = {
    "usa": "United States", "us": "United States", "u s": "United States",
    "u s a": "United States", "america": "United States", "united states of america": "United States",
    "states": "United States",
    "uk": "United Kingdom", "u k": "United Kingdom", "britain": "United Kingdom",
    "great britain": "United Kingdom", "england": "United Kingdom", "scotland": "United Kingdom",
    "uae": "United Arab Emirates", "emirates": "United Arab Emirates", "dubai": "United Arab Emirates",
    "the emirates": "United Arab Emirates",
    "korea": "South Korea", "republic of korea": "South Korea", "rok": "South Korea",
    "holland": "Netherlands", "the netherlands": "Netherlands",
    "czech republic": "Czechia", "czech rep": "Czechia",
    "burma": "Myanmar",
    "lao": "Laos", "lao pdr": "Laos", "laos pdr": "Laos", "lao peoples democratic republic": "Laos",
    "viet nam": "Vietnam", "vietnam": "Vietnam",
    "hongkong": "Hong Kong", "hk": "Hong Kong", "hong kong sar": "Hong Kong",
    "saudi": "Saudi Arabia", "ksa": "Saudi Arabia", "kingdom of saudi arabia": "Saudi Arabia",
    "prc": "China", "pr china": "China", "peoples republic of china": "China",
    "russia federation": "Russia", "russian federation": "Russia",
    "turkiye": "Turkey",
    "deutschland": "Germany",
    "espana": "Spain",
    "nihon": "Japan", "nippon": "Japan",
    "suid afrika": "South Africa", "rsa": "South Africa",
    "new york": "United States",
    "kampuchea": "Cambodia", "siam": "Thailand", "pilipinas": "Philippines",
    "bharat": "India", "roc": "Taiwan", "republic of china": "Taiwan",
}

# Local-script names (Lao, Thai, Khmer, Burmese, Chinese, Japanese, Korean, Hindi, Russian).
_NATIVE_ALIASES = {
    "Laos": ["ລາວ", "ສປປ ລາວ", "ປະເທດລາວ", "ลาว", "老挝", "寮國"],
    "Thailand": ["ไทย", "ประเทศไทย", "ໄທ", "泰国", "泰國"],
    "Cambodia": ["កម្ពុជា", "ກຳປູເຈຍ", "กัมพูชา", "柬埔寨"],
    "Myanmar": ["မြန်မာ", "ມຽນມາ", "พม่า", "เมียนมา", "缅甸", "緬甸"],
    "Vietnam": ["ຫວຽດນາມ", "เวียดนาม", "越南"],
    "China": ["中国", "中國", "ຈີນ", "จีน"],
    "Japan": ["日本", "ຍີ່ປຸ່ນ", "ญี่ปุ่น"],
    "South Korea": ["한국", "대한민국", "韩国", "韓國", "ເກົາຫຼີ", "ເກົາຫຼີໃຕ້", "เกาหลีใต้", "เกาหลี"],
    "Taiwan": ["台湾", "臺灣", "台灣", "ໄຕ້ຫວັນ", "ไต้หวัน"],
    "Hong Kong": ["香港", "ຮົງກົງ", "ฮ่องกง"],
    "Singapore": ["新加坡", "ສິງກະໂປ", "สิงคโปร์"],
    "Malaysia": ["马来西亚", "馬來西亞", "ມາເລເຊຍ", "มาเลเซีย"],
    "Indonesia": ["印度尼西亚", "印尼", "ອິນໂດເນເຊຍ", "อินโดนีเซีย"],
    "Philippines": ["菲律宾", "菲律賓", "ຟີລິບປິນ", "ฟิลิปปินส์"],
    "India": ["भारत", "印度", "ອິນເດຍ", "อินเดีย"],
    "Australia": ["澳大利亚", "澳洲", "ອົດສະຕຣາລີ", "ອົດສະຕາລີ", "ออสเตรเลีย"],
    "United States": ["美国", "美國", "ອາເມລິກາ", "ສະຫະລັດອາເມລິກາ", "อเมริกา", "สหรัฐอเมริกา"],
    "United Kingdom": ["英国", "英國", "ອັງກິດ", "อังกฤษ", "สหราชอาณาจักร"],
    "France": ["法国", "法國", "ຝຣັ່ງ", "ฝรั่งเศส"],
    "Germany": ["德国", "德國", "ເຢຍລະມັນ", "เยอรมนี"],
    "Russia": ["Россия", "俄罗斯", "俄羅斯", "ລັດເຊຍ", "รัสเซีย"],
}

# ISO 3166 codes. Two-letter codes that are common English words are left out
# (in, it, at, no, be, my, id, co, pe, es) so "in"/"it" are never read as a country.
_ISO_CODES = {
    "United States": ["usa"], "Canada": ["ca", "can"], "United Kingdom": ["gb", "gbr"],
    "Ireland": ["ie", "irl"], "Australia": ["au", "aus"], "New Zealand": ["nz", "nzl"],
    "France": ["fr", "fra"], "Belgium": ["bel"], "Italy": ["ita"], "Spain": ["esp"],
    "Portugal": ["pt", "prt"], "Greece": ["gr", "grc"], "Germany": ["de", "deu"],
    "Switzerland": ["ch", "che"], "Austria": ["aut"], "Netherlands": ["nl", "nld"],
    "Sweden": ["se", "swe"], "Norway": ["nor"], "Denmark": ["dk", "dnk"], "Finland": ["fi", "fin"],
    "Poland": ["pl", "pol"], "Czechia": ["cz", "cze"], "Hungary": ["hu", "hun"],
    "Romania": ["ro", "rou"], "Russia": ["ru", "rus"], "Turkey": ["tr", "tur"],
    "Israel": ["il", "isr"], "United Arab Emirates": ["ae", "are"], "Saudi Arabia": ["sa", "sau"],
    "Egypt": ["eg", "egy"], "Nigeria": ["ng", "nga"], "Kenya": ["ke", "ken"],
    "South Africa": ["za", "zaf"], "Brazil": ["br", "bra"], "Mexico": ["mx", "mex"],
    "Argentina": ["arg"], "Chile": ["cl", "chl"], "Colombia": ["col"], "Peru": ["per"],
    "China": ["cn", "chn"], "Hong Kong": ["hkg"], "Taiwan": ["tw", "twn"], "Japan": ["jp", "jpn"],
    "South Korea": ["kr", "kor"], "India": ["ind"], "Pakistan": ["pk", "pak"],
    "Bangladesh": ["bd", "bgd"], "Sri Lanka": ["lk", "lka"], "Singapore": ["sg", "sgp"],
    "Malaysia": ["mys"], "Indonesia": ["idn"], "Thailand": ["th", "tha"], "Vietnam": ["vn", "vnm"],
    "Philippines": ["ph", "phl"], "Laos": ["la", "lao"], "Cambodia": ["kh", "khm"],
    "Myanmar": ["mm", "mmr"],
}

_PUNCT_TABLE = dict.fromkeys(
    i for i in range(0x110000)
    if unicodedata.category(chr(i)).startswith("P")
)


def _normalize(text):
    """lowercase, strip diacritics + punctuation, collapse whitespace."""
    if not isinstance(text, str):
        return ""
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = text.lower().translate(_PUNCT_TABLE)
    return " ".join(text.split())


# normalized-name -> canonical name (case/diacritic-insensitive exact index)
_NORM_INDEX = {_normalize(name): name for name in COUNTRIES}


def _build_alias_index():
    idx = {}
    for alias, name in _ALIASES.items():
        if name in COUNTRIES:
            idx[_normalize(alias)] = name
    for source in (_NATIVE_ALIASES, _ISO_CODES):
        for name, aliases in source.items():
            if name not in COUNTRIES:
                continue
            for alias in aliases:
                key = _normalize(alias)
                if key and key not in _NORM_INDEX:
                    idx.setdefault(key, name)
    return idx


_ALIAS_INDEX = _build_alias_index()


def _resolve_exact(norm):
    """Exact name or alias only (no fuzzy/containment). Returns canonical name or None."""
    cands = [norm]
    if norm.startswith("the "):
        cands.append(norm[4:])
    else:
        cands.append("the " + norm)
    for cand in cands:
        if cand in _NORM_INDEX:
            return _NORM_INDEX[cand]
        if cand in _ALIAS_INDEX:
            return _ALIAS_INDEX[cand]
    return None


_SEPARATORS = {"to", "vs", "versus", "and", "with", "from", "into", "->", "→", "=>", "-", "x"}


def resolve_country_prefix(tokens):
    """Read a country name from the start of a token list.

    Tries the longest run of tokens that is an exact name or alias first, so
    'United States negotiation' -> ('United States', 2). Falls back to the full
    resolver on the first token. Returns (canonical or None, tokens_used, suggestions).
    """
    for i in range(min(len(tokens), 5), 0, -1):
        name = _resolve_exact(_normalize(" ".join(tokens[:i])))
        if name:
            return name, i, []
    if not tokens:
        return None, 0, sorted(COUNTRIES)[:8]
    name, sug = _resolve_country(tokens[0])
    return name, (1 if name else 0), sug


def _resolve_country(raw):
    """Return (canonical_name or None, suggestions list)."""
    if not isinstance(raw, str) or not raw.strip():
        return None, sorted(COUNTRIES)[:8]
    norm = _normalize(raw)
    if not norm:
        return None, sorted(COUNTRIES)[:8]
    exact = _resolve_exact(norm)
    if exact:
        return exact, []
    # containment: "united states inc" / "south korean market"
    contains = [name for name in sorted(COUNTRIES) if norm in _normalize(name)]
    if len(contains) == 1:
        return contains[0], []
    close_norms = difflib.get_close_matches(norm, list(_NORM_INDEX), n=4, cutoff=0.72)
    close = [_NORM_INDEX[c] for c in close_norms]
    if len(close) == 1 and not contains:
        return close[0], []
    pool = contains + [c for c in close if c not in contains]
    return None, (pool if pool else sorted(COUNTRIES)[:6])


def _resolve_task(raw):
    """Map free text to a task family using whole-word stems ('ideal' is not 'deal')."""
    if not isinstance(raw, str) or not raw.strip():
        return None
    low = raw.strip().lower()
    if low in _TASK_WEIGHTS:
        return low
    norm = _normalize(raw)
    if not norm:
        return None
    padded = " %s " % norm
    for task in _TASK_WEIGHTS:
        if (" %s " % task.replace("_", " ")) in padded:
            return task
    words = norm.split()
    for stem, task in _TASK_STEMS:
        if " " in stem:
            if stem in norm:
                return task
            continue
        for w in words:
            if w == stem or (len(stem) >= _SHORT_STEM and w.startswith(stem)):
                return task
    return None


def _short_pole(text):
    """'task-based trust' from 'task-based trust', 'low-context' from 'low-context (explicit, precise)'."""
    return text.split(" (")[0]


def _pole(key, pos):
    for k, _label, low, high in MEYER_SCALES:
        if k == key:
            return _short_pole(low if pos <= 50 else high)
    return ""


def _headline(g):
    """Readable gap headline using the scale's own poles (never 'LESS trusting')."""
    hp, op = _pole(g["scale"], g["home"]), _pole(g["scale"], g["host"])
    if hp != op:
        return "%s: %s (you, %d) → %s (host, %d)" % (
            g["scale_label"], hp, g["home"], op, g["host"])
    return "%s: both %s; host %s so (you %d, host %d)" % (
        g["scale_label"], op, "more" if abs(g["host"] - 50) > abs(g["home"] - 50) else "less",
        g["home"], g["host"])


def _risk(abs_delta):
    if abs_delta >= 30:
        return "HIGH"
    if abs_delta >= 18:
        return "MODERATE"
    return "LOW"


# Security bound: country/task/query strings never legitimately exceed this.
# Clipping at entry caps compute on pathological inputs and keeps error echoes
# small so a hostile tool argument cannot flood the model context.
_MAX_INPUT = 200


def _clip(raw):
    """Bound an attacker-influenced string to _MAX_INPUT chars (+ length marker)."""
    if not isinstance(raw, str) or len(raw) <= _MAX_INPUT:
        return raw
    return "%s...[%d chars total]" % (raw[:_MAX_INPUT], len(raw))



def _meyer_view(name):
    entry = COUNTRIES[name]
    out = {}
    for key, label, low, high in MEYER_SCALES:
        pos = entry.get("meyer", {}).get(key)
        if pos is None:
            continue
        pole = low if pos <= 50 else high
        out[key] = {"position": pos, "label": label, "leans": pole}
    return out


def _values_view(name):
    entry = COUNTRIES[name]
    bands = entry.get("value_bands", {})
    out = {}
    for key, label in VALUE_DIMS:
        level = bands.get(key)
        if level is None:
            continue
        out[key] = {"label": label, "band": BAND_LABELS.get(level, "?"), "level": level}
    return out


def _region_data(name):
    region_key = COUNTRIES[name].get("region", "")
    return REGIONS.get(region_key, {})


def _decision_pace(entry):
    v = entry.get("meyer", {}).get("decide", 50)
    return "slow consensual pre-alignment" if v < 40 else "fast top-down" if v > 70 else "mixed"


def _feedback_style(entry):
    v = entry.get("meyer", {}).get("eval", 50)
    return "indirect, face-preserving" if v > 60 else "direct" if v < 40 else "moderate"


# ---------------------------------------------------------------- tool handlers

def culture_brief(args, **kwargs):
    try:
        raw_country = _clip(args.get("country", ""))
        task = _resolve_task(_clip(args.get("task", "")))
        name, suggestions = _resolve_country(raw_country)
        if name is None:
            return json.dumps({
                "error": "Country not found: %r" % raw_country,
                "suggestions": suggestions,
                "hint": "Call culture_countries with a query to search coverage.",
            })
        entry = COUNTRIES[name]
        region = _region_data(name)
        result = {
            "country": name,
            "positioning": {
                "region": region.get("label", entry.get("region", "")),
                "globe_cluster": entry.get("globe_cluster", ""),
                "lewis_type": entry.get("lewis", ""),
                "meyer_scales": _meyer_view(name),
                "value_orientation": _values_view(name),
            },
            "trust_currency": region.get("trust_currency", ""),
            "decision_path": region.get("decision_path", ""),
            "communication": region.get("communication", ""),
            "contract_treatment": region.get("contract", ""),
            "etiquette": region.get("etiquette", []),
            "taboos": region.get("taboos", []),
            "country_highlights": entry.get("highlights", []),
        }
        if entry.get("extrapolated"):
            result["data_note"] = (
                "Scale positions extrapolated from GLOBE-cluster neighbours (country not in the "
                "original published data sets); practitioner highlights are field-based."
            )
        if task:
            result["task"] = task
            result["task_hint"] = _TASK_HINTS.get(task, "")
        result["next_step"] = (
            "Run culture_gap_analysis with your home country to see the ranked gaps that cause "
            "misreads in this specific pairing."
        )
        return json.dumps(result, ensure_ascii=False)
    except Exception as exc:
        return json.dumps({"error": "culture_brief failed: %s" % exc})


def culture_gap_analysis(args, **kwargs):
    try:
        raw_home = _clip(args.get("home_country", ""))
        home, sug_h = _resolve_country(raw_home)
        if home is None:
            return json.dumps({
                "error": "home_country not found: %r" % raw_home,
                "suggestions": sug_h,
            })
        raw_host = _clip(args.get("host_country", ""))
        host, sug_o = _resolve_country(raw_host)
        if host is None:
            return json.dumps({
                "error": "host_country not found: %r" % raw_host,
                "suggestions": sug_o,
            })
        if home == host:
            return json.dumps({
                "error": "home and host are the same country (%s)" % home,
                "hint": "Gap analysis compares two different cultures.",
            })
        task = _resolve_task(_clip(args.get("task", "")))
        weights = _TASK_WEIGHTS.get(task, {}) if task else {}

        home_e, host_e = COUNTRIES[home], COUNTRIES[host]
        gaps = []
        for key, label, low, high in MEYER_SCALES:
            h = home_e.get("meyer", {}).get(key)
            o = host_e.get("meyer", {}).get(key)
            if h is None or o is None:
                continue
            delta = o - h
            ad = abs(delta)
            direction = "higher" if delta > 0 else "lower"
            risk, adapt = _GAP_MEANINGS.get(key, {}).get(direction, ("", ""))
            if _risk(ad) == "LOW":
                # Templates describe a large gap; at small distances they would overstate it.
                risk = "Positions are close (%s %d vs %d): little risk of misreading each other here." % (label, h, o)
                adapt = "No special adaptation needed on this scale."
            elif _pole(key, h) == _pole(key, o) and key in _SAME_SIDE:
                # Both lean the same way: a difference of degree, not of kind. The
                # opposite-pole templates would misstate it.
                how, adapt = _SAME_SIDE[key][direction]
                risk = "You both lean %s, but the host is %s (%d vs your %d). Same instincts, different intensity." % (
                    _pole(key, o), how, o, h)
            gaps.append({
                "scale": key,
                "scale_label": label,
                "home": h,
                "host": o,
                "delta": delta,
                "gap": ad,
                "risk": _risk(ad),
                "weight": weights.get(key, 1.0),
                "ranked_gap": round(ad * weights.get(key, 1.0), 1),
                "misread_risk": risk,
                "adaptation": adapt,
            })
        gaps.sort(key=lambda g: g["ranked_gap"], reverse=True)

        # Value-orientation flags: secondary, only gaps of 2+ bands are meaningful
        value_flags = []
        for key, label in VALUE_DIMS:
            hv = home_e.get("value_bands", {}).get(key)
            ov = host_e.get("value_bands", {}).get(key)
            if hv is None or ov is None:
                continue
            d = ov - hv
            if abs(d) < 2:
                continue
            value_flags.append({
                "dimension": key, "label": label,
                "home": BAND_LABELS[hv], "host": BAND_LABELS[ov], "band_delta": d,
                "note": "%s: host %s vs home %s" % (label, BAND_LABELS[ov], BAND_LABELS[hv]),
                "meaning": _VALUE_MEANINGS.get(key, {}).get("higher" if d > 0 else "lower", ""),
            })

        headline = []
        for g in gaps[:3]:
            if g["risk"] == "LOW":
                continue
            headline.append(_headline(g))

        top_actions = [
            "%s (%s gap): %s" % (g["scale_label"], g["risk"], g["adaptation"])
            for g in gaps if g["risk"] != "LOW"
        ][:3] or ["Positions are close on every scale: no major adaptation needed; "
                  "focus on individual and company differences."]

        result = {
            "home_country": home,
            "host_country": host,
            "task": task or "general",
            "biggest_gaps": headline,
            "top_actions": top_actions,
            "gaps_ranked": gaps,
            "value_flags": value_flags,
            "synthesis": {
                "trust_mode_host": (
                    "relationship-based" if host_e.get("meyer", {}).get("trust", 50) > 50 else "task-based"
                ),
                "trust_mode_home": (
                    "relationship-based" if home_e.get("meyer", {}).get("trust", 50) > 50 else "task-based"
                ),
                "decision_pace_host": _decision_pace(host_e),
                "decision_pace_home": _decision_pace(home_e),
                "feedback_style_host": _feedback_style(host_e),
                "feedback_style_home": _feedback_style(home_e),
            },
        }
        extrap = [
            "%s (%s)" % (name, role)
            for name, role in ((home, "home"), (host, "host"))
            if COUNTRIES[name].get("extrapolated")
        ]
        if extrap:
            result["data_note"] = (
                "Scale positions for %s extrapolated from GLOBE-cluster neighbours; "
                "treat as directional." % " and ".join(extrap)
            )
        return json.dumps(result, ensure_ascii=False)
    except Exception as exc:
        return json.dumps({"error": "culture_gap_analysis failed: %s" % exc})


# Common names for groups of countries -> region keys
_REGION_ALIASES = {
    "asean": ["southeast-asia"], "sea": ["southeast-asia"],
    "middle east": ["mena"],
    "latam": ["latin-america"],
    "africa": ["subsaharan-africa"],
    "scandinavia": ["nordic"],
    "english speaking": ["anglo"], "anglosphere": ["anglo"],
    "asia": ["east-asia", "southeast-asia", "south-asia"],
    "europe": ["latin-europe", "germanic", "nordic", "eastern-europe"],
}
# Specific country lists for groups that are subsets of a region or span extra countries
_REGION_COUNTRY_EXTRAS = {
    "europe": ["United Kingdom", "Ireland"],
    "africa": ["Egypt"],
    "north africa": ["Egypt"],
    "south america": ["Argentina", "Brazil", "Chile", "Colombia", "Peru"],
    "dach": ["Austria", "Germany", "Switzerland"],
    "gulf": ["Saudi Arabia", "United Arab Emirates"],
    "gcc": ["Saudi Arabia", "United Arab Emirates"],
    "arab": ["Egypt", "Saudi Arabia", "United Arab Emirates"],
    "mekong": ["Cambodia", "Laos", "Myanmar", "Thailand", "Vietnam"],
    "indochina": ["Cambodia", "Laos", "Vietnam"],
}


def culture_countries(args, **kwargs):
    try:
        query = _normalize(_clip(args.get("query", "")))
        q_flat = query.replace(" ", "")
        region_hits = set(_REGION_ALIASES.get(query, []))
        extra_names = set(_REGION_COUNTRY_EXTRAS.get(query, []))
        exact_country = _resolve_exact(query) if query and not (region_hits or extra_names) else None
        by_region = {}
        for name in sorted(COUNTRIES):
            region = COUNTRIES[name].get("region", "other")
            if query:
                region_title = REGIONS.get(region, {}).get("label", "").split("(")[0]
                haystacks = (
                    _normalize(name).replace(" ", ""),
                    _normalize(region).replace(" ", ""),
                    _normalize(region_title).replace(" ", ""),
                )
                if exact_country:
                    if name != exact_country:
                        continue
                elif region_hits or extra_names:
                    if region not in region_hits and name not in extra_names:
                        continue
                elif not any(q_flat in h for h in haystacks):
                    continue
            by_region.setdefault(region, []).append(name)
        total = sum(len(v) for v in by_region.values())
        result = {
            "total_covered": len(COUNTRIES),
            "matched": total,
            "regions": {
                region: {
                    "playbook": REGIONS.get(region, {}).get("label", region),
                    "countries": names,
                }
                for region, names in sorted(by_region.items())
            },
            "hint": "Use culture_brief / culture_gap_analysis with any of these names or common aliases.",
        }
        return json.dumps(result, ensure_ascii=False)
    except Exception as exc:
        return json.dumps({"error": "culture_countries failed: %s" % exc})
