import json
import os
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
USER = "anshumanhq"
TOKEN = os.getenv("GITHUB_TOKEN")

README = ROOT / "README.md"
STATS = ROOT / "data" / "stats.json"


def github_api(url):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "AnshumanHQ-Profile-Updater",
        "X-GitHub-Api-Version": "2022-11-28",
    }

    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"

    request = urllib.request.Request(url, headers=headers)

    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


def get_repositories():
    repositories = []
    page = 1

    while True:
        url = (
            f"https://api.github.com/users/{USER}/repos"
            f"?per_page=100&page={page}&type=owner"
        )
        batch = github_api(url)

        if not batch:
            break

        repositories.extend(batch)

        if len(batch) < 100:
            break

        page += 1

    return repositories


def get_merged_prs():
    query = urllib.parse.quote(
        f"author:{USER} type:pr is:merged"
    )

    url = (
        "https://api.github.com/search/issues"
        f"?q={query}&sort=updated&order=desc&per_page=10"
    )

    result = github_api(url)

    return result.get("total_count", 0), result.get("items", [])


def replace_block(content, start, end, replacement):
    if start not in content or end not in content:
        raise ValueError(f"Missing README markers: {start}, {end}")

    before, remaining = content.split(start, 1)
    _, after = remaining.split(end, 1)

    return before + start + "\n" + replacement + "\n" + end + after


def main():
    print("Fetching GitHub repositories...")
    repos = get_repositories()

    print("Fetching merged pull requests...")
    merged_count, prs = get_merged_prs()

    stats = {
        "username": USER,
        "public_repositories": len(repos),
        "stars": sum(r["stargazers_count"] for r in repos),
        "forks": sum(r["forks_count"] for r in repos),
        "merged_pull_requests": merged_count,
        "updated": datetime.now(timezone.utc).isoformat(),
    }

    STATS.parent.mkdir(parents=True, exist_ok=True)
    STATS.write_text(
        json.dumps(stats, indent=2) + "\n",
        encoding="utf-8"
    )

    badges = f"""<div align="center">

<img src="https://img.shields.io/badge/Public%20Repositories-{stats['public_repositories']}-238636?style=for-the-badge&logo=github"/>
<img src="https://img.shields.io/badge/Stars-{stats['stars']}-e3b341?style=for-the-badge&logo=github"/>
<img src="https://img.shields.io/badge/Forks-{stats['forks']}-8957e5?style=for-the-badge&logo=github"/>
<img src="https://img.shields.io/badge/Merged%20PRs-{stats['merged_pull_requests']}-0EA5E9?style=for-the-badge&logo=github"/>

</div>"""

    pr_lines = []

    for pr in prs[:5]:
        repo = pr["repository_url"].split("/")[-2:]
        repo_name = "/".join(repo)
        title = pr["title"].replace("[", "(").replace("]", ")")
        url = pr["html_url"]

        pr_lines.append(
            f"- [{title}]({url}) — `{repo_name}`"
        )

    if not pr_lines:
        pr_lines.append("_No merged pull requests found._")

    pr_section = "\n".join(pr_lines)

    readme = README.read_text(encoding="utf-8")

    readme = replace_block(
        readme,
        "<!-- STATS:START -->",
        "<!-- STATS:END -->",
        badges
    )

    readme = replace_block(
        readme,
        "<!-- PRS:START -->",
        "<!-- PRS:END -->",
        pr_section
    )

    README.write_text(readme, encoding="utf-8")

    print("\nGitHub profile updated successfully!")
    print(json.dumps(stats, indent=2))
    print("README.md and data/stats.json updated.")


if __name__ == "__main__":
    import urllib.parse
    main()
