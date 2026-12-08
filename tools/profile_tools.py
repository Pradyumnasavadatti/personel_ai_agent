
"""
Tools an LLM agent can call to answer questions about Pradyumna Savadatti.

All data lives in profile_data.json (same folder). Edit that file to update
the agent's knowledge; the functions here don't need to change.

Every function returns plain JSON-serializable dicts/lists, so results can be
passed straight back to the model as tool output.

Usage:
    from profile_tools import TOOL_SCHEMAS, call_tool
    # give TOOL_SCHEMAS to your LLM, then for each tool call:
    result = call_tool(name, arguments_dict)
"""

import json
import re
from datetime import date
from pathlib import Path

DATA_FILE = Path(__file__).with_name("profile_data.json")

with DATA_FILE.open(encoding="utf-8") as f:
    DATA = json.load(f)


# ---------------------------------------------------------------- helpers

# Common ways people refer to the same technology.
_ALIASES = {
    "golang": "go",
    "springboot": "spring boot",
    "spring": "spring boot",
    "react": "react.js",
    "reactjs": "react.js",
    "node": "node.js",
    "nodejs": "node.js",
    "express": "express.js",
    "next": "next.js",
    "nextjs": "next.js",
    "postgres": "postgresql",
    "mongo": "mongodb",
    "js": "javascript",
    "ts": "typescript",
    "tailwind": "tailwind css",
    "shadcn": "shadcn/ui",
    "cobra": "cobra cli",
    "whisper": "openai whisper",
    "gpt": "chatgpt",
    "openai": "chatgpt",
    "k8s": "kubernetes",
    "mcp": "model context protocol (mcp)",
    "rest": "restful apis",
    "rest api": "restful apis",
    "ci/cd": "jenkins (ci/cd)",
    "jenkins": "jenkins (ci/cd)",
}


def _norm(text):
    text = (text or "").strip().lower()
    return _ALIASES.get(text, text)


def _matches(term, value):
    """Loose match: exact after normalization, or one contains the other."""
    a, b = _norm(term), _norm(value)
    if not a or not b:
        return False
    if a == b:
        return True
    # word-boundary containment so "go" doesn't match "google"
    return bool(re.search(rf"(?<![a-z0-9]){re.escape(a)}(?![a-z0-9])", b))


def _months_between(start, end):
    sy, sm = map(int, start.split("-"))
    ey, em = map(int, end.split("-"))
    return (ey - sy) * 12 + (em - sm)


def _today_ym():
    t = date.today()
    return f"{t.year:04d}-{t.month:02d}"


# ------------------------------------------------------------------ tools

def get_profile_overview():
    """Name, headline, location, summary and total experience."""
    p = DATA["personal"]
    return {
        "name": p["name"],
        "headline": p["headline"],
        "location": p["location"],
        "summary": p["summary"],
        "total_experience": get_total_experience(),
        "current_role": next(
            ({"title": e["title"], "company": e["company"], "client": e.get("client")}
             for e in DATA["experience"] if e.get("current")),
            None,
        ),
    }


def get_contact_info():
    """Email, phone, portfolio, LinkedIn and GitHub."""
    return DATA["contact"]


def get_total_experience():
    """Total professional experience, computed from job dates up to today."""
    months = sum(
        _months_between(e["start"], e["end"] or _today_ym()) for e in DATA["experience"]
    )
    years, rem = divmod(months, 12)
    return {
        "years": years,
        "months": rem,
        "total_months": months,
        "text": f"{years} years {rem} months",
    }


def get_experience(company=None):
    """Work history, optionally filtered by company or client name."""
    jobs = DATA["experience"]
    if company:
        jobs = [
            e for e in jobs
            if _matches(company, e["company"]) or _matches(company, e.get("client") or "")
        ]
    return {"experience": jobs, "count": len(jobs)}


def get_skills(category=None):
    """
    Technical skills grouped by category. Valid categories: languages, backend,
    databases, devops_cloud, ai, testing_practices, frontend. Omit for all.
    """
    skills = DATA["skills"]
    if category:
        key = category.strip().lower().replace(" ", "_").replace("&", "").replace("__", "_")
        if key not in skills:
            return {"error": f"Unknown category '{category}'", "valid_categories": list(skills)}
        return {key: skills[key]}
    return skills


def check_skill(skill):
    """
    Does Pradyumna know a given technology, and where has he used it?
    Searches the skills list, work experience and projects.
    """
    in_categories = [
        cat for cat, items in DATA["skills"].items()
        if any(_matches(skill, s) for s in items)
    ]
    in_jobs = [
        f'{e["title"]} at {e["company"]}'
        for e in DATA["experience"]
        if any(_matches(skill, t) for t in e["technologies"])
        or any(_matches(skill, h) for h in e["highlights"])
    ]
    in_projects = [
        p["name"] for p in DATA["projects"]
        if any(_matches(skill, t) for t in p["technologies"])
        or _matches(skill, p["description"])
    ]
    return {
        "skill": skill,
        "has_skill": bool(in_categories or in_jobs or in_projects),
        "skill_categories": in_categories,
        "used_at_work": in_jobs,
        "used_in_projects": in_projects,
    }


def list_projects(technology=None, category=None, featured_only=False):
    """
    Short list of projects. Optional filters: a technology (e.g. 'Go'),
    a category (Backend, Full stack, Frontend, AI / CLI, Game), or featured only.
    """
    results = []
    for p in DATA["projects"]:
        if featured_only and not p.get("featured"):
            continue
        if category and not _matches(category, p["category"]):
            continue
        if technology and not any(_matches(technology, t) for t in p["technologies"]):
            continue
        results.append({
            "name": p["name"],
            "category": p["category"],
            "summary": p["summary"],
            "technologies": p["technologies"],
            "latest": p.get("latest", False),
        })
    return {"projects": results, "count": len(results)}


def get_project_details(project_name):
    """Full details and links for one project (partial names are fine)."""
    q = _norm(project_name)
    for p in DATA["projects"]:
        if _norm(p["name"]) == q:
            return p
    candidates = [p for p in DATA["projects"] if q in _norm(p["name"])]
    if len(candidates) == 1:
        return candidates[0]
    if candidates:
        return {"error": "Multiple projects match", "matches": [p["name"] for p in candidates]}
    return {
        "error": f"No project named '{project_name}'",
        "available_projects": [p["name"] for p in DATA["projects"]],
    }


def get_education():
    """Degrees and institutions."""
    return {"education": DATA["education"]}


def get_achievements():
    """Awards and recognitions."""
    return {"achievements": DATA["achievements"]}


def search_profile(query):
    """
    Keyword search across the whole profile. Use as a fallback when no other
    tool clearly fits the question.
    """
    words = [w for w in re.findall(r"[a-z0-9.+#/]+", query.lower()) if len(w) > 2]
    if not words:
        return {"query": query, "results": []}

    def score(text):
        t = text.lower()
        return sum(1 for w in words if w in t)

    hits = []

    def add(section, title, text):
        s = score(title + " " + text)
        if s:
            hits.append({"section": section, "title": title, "text": text, "score": s})

    add("summary", "Summary", DATA["personal"]["summary"])
    for e in DATA["experience"]:
        for h in e["highlights"]:
            add("experience", f'{e["title"]} at {e["company"]}', h)
    for p in DATA["projects"]:
        add("project", p["name"], p["description"] + " Tech: " + ", ".join(p["technologies"]))
    for cat, items in DATA["skills"].items():
        add("skills", cat, ", ".join(items))
    for ed in DATA["education"]:
        add("education", ed["degree"], f'{ed["institution"]}, {ed["location"]}')
    for a in DATA["achievements"]:
        add("achievement", "Achievement", a)

    hits.sort(key=lambda h: h["score"], reverse=True)
    for h in hits:
        h.pop("score")
    return {"query": query, "results": hits[:8]}


# ------------------------------------------------- registry & JSON schemas

TOOLS = {
    "get_profile_overview": get_profile_overview,
    "get_contact_info": get_contact_info,
    "get_total_experience": get_total_experience,
    "get_experience": get_experience,
    "get_skills": get_skills,
    "check_skill": check_skill,
    "list_projects": list_projects,
    "get_project_details": get_project_details,
    "get_education": get_education,
    "get_achievements": get_achievements,
    "search_profile": search_profile,
}


def _schema(name, description, properties=None, required=None):
    return {
        "name": name,
        "description": description,
        "input_schema": {
            "type": "object",
            "properties": properties or {},
            "required": required or [],
        },
    }


# Anthropic-style schemas. For OpenAI, use to_openai_tools().
TOOL_SCHEMAS = [
    _schema("get_profile_overview",
            "Get Pradyumna's name, headline, location, professional summary, current role and total experience. Use for 'who is he' / 'tell me about him' questions."),
    _schema("get_contact_info",
            "Get Pradyumna's email, phone, portfolio, LinkedIn and GitHub links."),
    _schema("get_total_experience",
            "Get Pradyumna's total years and months of professional experience, calculated up to today."),
    _schema("get_experience",
            "Get Pradyumna's work history: roles, companies, clients, dates, responsibilities, technologies and awards.",
            {"company": {"type": "string", "description": "Optional company or client name to filter by, e.g. 'Brillio' or 'Verizon'."}}),
    _schema("get_skills",
            "Get Pradyumna's technical skills grouped by category.",
            {"category": {"type": "string",
                          "enum": ["languages", "backend", "databases", "devops_cloud", "ai", "testing_practices", "frontend"],
                          "description": "Optional category. Omit to get all skills."}}),
    _schema("check_skill",
            "Check whether Pradyumna knows a specific technology and where he has used it (work and projects). Use for 'does he know X?' / 'has he worked with X?'.",
            {"skill": {"type": "string", "description": "Technology or skill name, e.g. 'Kafka', 'Go', 'React'."}},
            ["skill"]),
    _schema("list_projects",
            "List Pradyumna's projects with a one-line summary each. Can filter by technology, category or featured projects.",
            {"technology": {"type": "string", "description": "Optional technology filter, e.g. 'Go', 'Spring Boot'."},
             "category": {"type": "string", "description": "Optional category: Backend, Full stack, Frontend, AI / CLI, Game."},
             "featured_only": {"type": "boolean", "description": "Only return featured projects."}}),
    _schema("get_project_details",
            "Get the full description, tech stack, GitHub, live and demo links for one project.",
            {"project_name": {"type": "string", "description": "Project name or part of it, e.g. 'TodoX', 'video summarizer'."}},
            ["project_name"]),
    _schema("get_education",
            "Get Pradyumna's education: degree, college, location and years."),
    _schema("get_achievements",
            "Get Pradyumna's awards and recognitions."),
    _schema("search_profile",
            "Keyword search across Pradyumna's whole profile. Use only when no other tool fits the question.",
            {"query": {"type": "string", "description": "Search keywords."}},
            ["query"]),
]


def to_openai_tools():
    """Same schemas in OpenAI function-calling format."""
    return [
        {"type": "function",
         "function": {"name": s["name"], "description": s["description"], "parameters": s["input_schema"]}}
        for s in TOOL_SCHEMAS
    ]


def call_tool(name, arguments=None):
    """Run a tool by name with a dict of arguments. Returns a JSON string."""
    fn = TOOLS.get(name)
    if fn is None:
        return json.dumps({"error": f"Unknown tool '{name}'"})
    try:
        return json.dumps(fn(**(arguments or {})), ensure_ascii=False)
    except TypeError as e:
        return json.dumps({"error": f"Bad arguments for {name}: {e}"})


SYSTEM_PROMPT = (
    "You answer questions about Pradyumna Savadatti, a backend software engineer, "
    "for recruiters and visitors to his portfolio. Use the tools to look up facts; "
    "never invent experience, skills, numbers or links that the tools don't return. "
    "If something isn't in the data, say so and point the user to his contact details. "
    "Keep answers short, friendly and in the third person."
)