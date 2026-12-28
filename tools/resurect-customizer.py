from pathlib import Path
from html import escape
from urllib.request import Request, urlopen
import json
import re

p = Path("index.html")
s = p.read_text(encoding="utf-8")

username = "resurect63"
profile = f"https://github.com/{username}"

# Fetch public repositories to find real project links
repos = {}
try:
    req = Request(
        f"https://api.github.com/users/{username}/repos?per_page=100",
        headers={"User-Agent": "Resurect-Portfolio"}
    )
    data = json.loads(urlopen(req, timeout=12).read())
    repos = {
        re.sub(r"[^a-z0-9]", "", r["name"].lower()): r["html_url"]
        for r in data
    }
except Exception as e:
    print("GitHub repository lookup unavailable:", e)

def project_url(*names):
    for name in names:
        key = re.sub(r"[^a-z0-9]", "", name.lower())
        if key in repos:
            return repos[key]
    return profile

# Identity
s = re.sub(
    r'(<h1 class="hero-title" id="hero-title">).*?(</h1>)',
    r'\1Resurect\2', s, count=1
)
s = s.replace('alt="resurect63 GitHub avatar"', 'alt="Resurect GitHub avatar"')
s = s.replace('aria-label="resurect63, back to top"', 'aria-label="Resurect, back to top"')

# Introduction
s = s.replace(
    "Developer building software, tools and digital projects. I work with <strong>Java, JavaScript, PHP and C#</strong>, alongside HTML and CSS.",
    "I'm Resurect, a developer interested in building software, digital products and useful tools. I work with Java, JavaScript, PHP, C#, HTML and CSS."
)
s = s.replace(
    "I enjoy turning ideas into working software, exploring different technologies and building projects across game development, desktop tools and the web.",
    "I enjoy turning ideas into practical software, exploring new technologies and contributing to projects across web development, desktop software and gaming communities."
)
s = s.replace(
    "A selection of projects I'm building or contributing to.",
    "Selected projects, independent work and development team contributions."
)
s = s.replace(
    "Find my work and projects on GitHub.",
    "For projects, collaboration and development related inquiries, find me on GitHub."
)

# Projects with real repository URLs when available
projects = [
    (
        "MineDex",
        "A project in my software development portfolio.",
        "Project",
        project_url("MineDex")
    ),
    (
        "NodeDrop",
        "A project focused on software and development.",
        "Project",
        project_url("NodeDrop")
    ),
    (
        "LiveVc",
        "An independent voice and social platform built around voice rooms, communication and community.",
        "Independent project",
        project_url("LiveVc", "LiveVC")
    ),
    (
        "Legacy Launcher",
        "Contributing as a member of the development team.",
        "Development team",
        project_url("Legacy Launcher", "LegacyLauncher")
    )
]

items = []
for name, desc, status, url in projects:
    items.append(f"""
          <li class="repo">
            <h3 class="repo-name"><a href="{escape(url, quote=True)}" target="_blank" rel="noopener">{escape(name)}</a></h3>
            <p class="repo-desc">{escape(desc)}</p>
            <p class="repo-meta"><span>{escape(status)}</span></p>
          </li>""")

project_html = '<ol class="repo-list reveal">\n' + "\n".join(items) + '\n        </ol>'

s, count = re.subn(
    r'<ol class="repo-list reveal">.*?</ol>',
    lambda m: project_html,
    s,
    count=1,
    flags=re.S
)

if count == 0:
    print("Could not locate project list. No project section replaced.")

# Languages
s = re.sub(
    r'(<h3 class="sub-title">Languages</h3>\s*<ul class="tags">).*?(</ul>)',
    r'\1\n              <li>Java</li><li>JavaScript</li><li>PHP</li><li>C#</li><li>HTML</li><li>CSS</li>\n            \2',
    s, count=1, flags=re.S
)

# Tools
s = re.sub(
    r'(<h3 class="sub-title">Tools &amp; environment</h3>\s*<ul class="tags">).*?(</ul>)',
    r'\1\n              <li>IntelliJ IDEA</li><li>Git</li><li>Maven</li><li>Gradle</li><li>MariaDB</li><li>Windows</li><li>Termux</li>\n            \2',
    s, count=1, flags=re.S
)

# Footer
s = s.replace(
    "Personal portfolio of resurect63.",
    "Personal developer portfolio of Resurect."
)

# Page title and description
s = re.sub(
    r'<title>.*?</title>',
    '<title>Resurect | Developer Portfolio</title>',
    s, count=1, flags=re.S
)

if 'name="description"' in s:
    s = re.sub(
        r'<meta name="description" content=".*?">',
        '<meta name="description" content="Resurect is a developer working with Java, JavaScript, PHP, C# and web technologies. Explore projects and development work.">',
        s, count=1
    )

p.write_text(s, encoding="utf-8")

print("Portfolio customization completed.")
print("Brand: resurect63")
print("Display name: Resurect")
print("Projects: MineDex, NodeDrop, LiveVc, Legacy Launcher")
print("Languages and tools updated.")
print("Original CSS, animations and visual assets preserved.")
print("\nProject links:")
for name, _, _, url in projects:
    print(f"{name}: {url}")
