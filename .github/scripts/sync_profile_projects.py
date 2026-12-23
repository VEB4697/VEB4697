import html
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


SOURCE_URL = (
    "https://raw.githubusercontent.com/VEB4697/"
    "VEB4697.github.io/main/repositories.json"
)
START_MARKER = "<!-- portfolio-projects:start -->"
END_MARKER = "<!-- portfolio-projects:end -->"
MAX_PROJECTS = 6
MAX_DESCRIPTION_LENGTH = 120
ROOT = Path(__file__).resolve().parents[2]
README_PATH = ROOT / "README.md"
REPOSITORY_NAME_PATTERN = re.compile(r"^[A-Za-z0-9._-]+$")
MARKDOWN_SPECIAL_PATTERN = re.compile(r"([\\`*_{}\[\]()#+\-.!|<>])")


def fetch_projects():
    request = Request(
        SOURCE_URL,
        headers={"User-Agent": "VEB4697-profile-project-sync"},
    )
    try:
        with urlopen(request, timeout=30) as response:
            projects = json.load(response)
    except (HTTPError, URLError, TimeoutError, json.JSONDecodeError) as error:
        raise RuntimeError(
            f"Could not read the portfolio project list: {error}"
        ) from error

    if not isinstance(projects, list):
        raise RuntimeError("The portfolio project list must be a JSON array.")
    return projects


def markdown_cell(value, fallback):
    text = " ".join(str(value or "").split()) or fallback
    if len(text) > MAX_DESCRIPTION_LENGTH:
        text = f"{text[:MAX_DESCRIPTION_LENGTH - 3].rstrip()}..."
    text = html.escape(text, quote=False)
    return MARKDOWN_SPECIAL_PATTERN.sub(r"\\\1", text)


def valid_project(project):
    if not isinstance(project, dict):
        return None

    name = project.get("name")
    if not isinstance(name, str) or not REPOSITORY_NAME_PATTERN.fullmatch(name):
        return None
    if name.casefold() in {"veb4697", "veb4697.github.io"}:
        return None

    expected_url = f"https://github.com/VEB4697/{name}"
    if project.get("html_url") != expected_url:
        return None

    updated_at = project.get("updated_at")
    if not isinstance(updated_at, str):
        return None
    try:
        updated = datetime.fromisoformat(updated_at.replace("Z", "+00:00"))
    except ValueError:
        return None
    if updated.tzinfo is None:
        return None

    stars = project.get("stargazers_count", 0)
    if not isinstance(stars, int) or stars < 0:
        stars = 0

    return {
        "name": name,
        "url": expected_url,
        "description": project.get("description", ""),
        "language": project.get("language", ""),
        "stars": stars,
        "updated": updated.astimezone(timezone.utc),
    }


def render_projects(projects):
    valid_projects = [
        item
        for item in (valid_project(project) for project in projects)
        if item is not None
    ]
    valid_projects.sort(key=lambda project: project["updated"], reverse=True)
    selected = valid_projects[:MAX_PROJECTS]

    if not selected:
        raise RuntimeError("No valid public projects were found in the source list.")

    lines = [
        "| Project | Project brief | Primary language | Stars | Updated (UTC) |",
        "|---|---|---:|---:|---|",
    ]
    for project in selected:
        name = markdown_cell(project["name"], "Project")
        description = markdown_cell(
            project["description"], "No description published yet."
        )
        language = markdown_cell(project["language"], "Not specified")
        updated = project["updated"].date().isoformat()
        lines.append(
            f"| [{name}]({project['url']}) | {description} | "
            f"{language} | {project['stars']} | {updated} |"
        )
    return "\n".join(lines)


def update_readme(readme, project_table):
    if readme.count(START_MARKER) != 1 or readme.count(END_MARKER) != 1:
        raise RuntimeError("README must contain exactly one pair of project markers.")

    start = readme.index(START_MARKER) + len(START_MARKER)
    end = readme.index(END_MARKER)
    if start >= end:
        raise RuntimeError("README project markers are out of order.")

    return f"{readme[:start]}\n{project_table}\n{readme[end:]}"


def main():
    readme = README_PATH.read_text(encoding="utf-8")
    project_table = render_projects(fetch_projects())
    updated_readme = update_readme(readme, project_table)
    if updated_readme == readme:
        print("The profile project board is already up to date.")
        return

    README_PATH.write_text(updated_readme, encoding="utf-8")
    print("Updated the profile project board.")


if __name__ == "__main__":
    main()
