# Personal Q&A Agent

A command-line AI agent that answers questions about Pradyumna Savadatti's experience, skills, projects, education and achievements. It uses OpenAI's `gpt-4o-mini` with function calling: the model decides which tool to call, the tool reads from a local JSON profile, and the model writes the answer from that data instead of making things up.

## How it works

1. You ask a question in the terminal, for example "Does he know Kafka?"
2. `main.py` sends the question to the model along with the list of available tools.
3. The model picks a tool, such as `check_skill`, and `main.py` runs it against `tools/profile_data.json`.
4. The tool's result goes back to the model, which repeats steps 3 and 4 until it can answer.

## Project structure

```
.
├── main.py                  # Chat loop and OpenAI tool-calling logic
└── tools/
    ├── __init__.py          # Exports SYSTEM_PROMPT, TOOLS, to_openai_tools, call_tool
    ├── profile_tools.py     # Tool functions and their JSON schemas
    └── profile_data.json    # Profile data the tools read from
```

## Tools available to the agent

| Tool | What it returns |
| --- | --- |
| `get_profile_overview` | Name, headline, location, summary, current role and total experience |
| `get_contact_info` | Email, phone, portfolio, LinkedIn and GitHub |
| `get_total_experience` | Years and months of experience, calculated up to today |
| `get_experience` | Work history, optionally filtered by company or client |
| `get_skills` | Skills by category: languages, backend, databases, devops_cloud, ai, testing_practices or frontend |
| `check_skill` | Whether a technology is known, and where it was used |
| `list_projects` | Projects, optionally filtered by technology, category or featured |
| `get_project_details` | Full details and links for one project |
| `get_education` | Degrees and institutions |
| `get_achievements` | Awards and recognitions |
| `search_profile` | Keyword search across the whole profile (fallback) |

## Setup

You need Python 3 and an OpenAI API key.

```bash
# 1. Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# 2. Install dependencies
pip install openai python-dotenv

# 3. Add your API key
echo "OPENAI_API_KEY=your-key-here" > .env
```

`.env` is listed in `.gitignore`, so your key is never committed.

## Usage

Run the agent from the project root:

```bash
python main.py
```

Example session:

```
AGENT: Hi Im Pradyumna's agent, ask me any question I will answer on behalf of him!
YOU: How many years of experience does he have?
(Agent thinking...)
Agent:  Pradyumna has 3 years and 10 months of professional experience.
YOU: q
See you soon!
```

Type `q`, `quit` or `/q` to exit.

## Updating the profile

All of the agent's knowledge comes from `tools/profile_data.json`. Edit that file to add jobs, projects or skills; the code doesn't need to change.

To add a new tool:

1. Write the function in `tools/profile_tools.py`.
2. Add it to the `TOOLS` dictionary.
3. Add a matching entry to `TOOL_SCHEMAS` so the model knows when to call it.
