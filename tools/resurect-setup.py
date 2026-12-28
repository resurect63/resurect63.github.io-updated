from pathlib import Path
from urllib.request import Request, urlopen
import json
import re
import html

root = Path(".")
p = root / "index.html"
s = p.read_text(encoding="utf-8")

username = "resurect63"
profile = f"https://github.com/{username}"

# Find actual public repositories. Never invent project URLs.
repos = {}
try:
    req = Request(
        f"https://api.github.com/users/{username}/repos?per_page=100",
        headers={"User-Agent": "Resurect-Portfolio"}
    )
    data = json.loads(urlopen(req, timeout=15).read())
    repos = {
        re.sub(r"[^a-z0-9]", "", r["name"].lower()): r["html_url"]
        for r in data
    }
except Exception as e:
    print("GitHub lookup unavailable:", e)

def repo_url(*names):
    for name in names:
        key = re.sub(r"[^a-z0-9]", "", name.lower())
        if key in repos:
            return repos[key]
    return profile

def project(name, description, status, url):
    return f"""
          <li class="plugin">
            <h3 class="plugin-name"><a href="{html.escape(url, quote=True)}" target="_blank" rel="noopener">{html.escape(name)}</a></h3>
            <p class="plugin-desc">{html.escape(description)}</p>
            <p class="repo-meta"><span>{html.escape(status)}</span></p>
          </li>"""

# Restore identity and branding
s = s.replace('<span class="brand-name">Resurect</span>',
              '<span class="brand-name">resurect63</span>')
s = s.replace('aria-label="Resurect, back to top"',
              'aria-label="resurect63, back to top"')

s = re.sub(
    r'<p class="hero-hello">.*?</p>',
    '<p class="hero-hello">Hello, I am</p>',
    s, count=1
)
s = re.sub(
    r'(<h1 class="hero-title" id="hero-title">).*?(</h1>)',
    r'\1Resurect\2', s, count=1
)
s = re.sub(
    r'<p class="hero-lead">.*?</p>',
    '<p class="hero-lead">Developer building software, digital products and useful tools. I work with <strong>Java, JavaScript, PHP and C#</strong>, alongside HTML and CSS.</p>',
    s, count=1
)

s = re.sub(
    r'<img class="avatar"[^>]*>',
    '<img class="avatar" src="https://github.com/resurect63.png" width="316" height="316" alt="Resurect GitHub avatar" fetchpriority="high">',
    s, count=1
)

# Add a Telegram SVG icon, retaining all original SVG symbols.
telegram_symbol = '''
    <symbol id="i-telegram" viewBox="0 0 24 24" fill="currentColor">
      <path d="M21.8 3.2 18.6 20c-.2 1.2-.9 1.5-1.9.9l-5.3-3.9-2.6 2.5c-.3.3-.6.6-1.2.6l.4-5.4 9.8-8.9c.4-.4-.1-.6-.6-.2L5.1 13.2.1 11.6c-1.1-.4-1.1-1.1.2-1.6L19.9 2.4c.9-.3 1.8.2 1.9.8z"/>
    </symbol>'''

if 'id="i-telegram"' not in s:
    s = s.replace('</svg>\n  <canvas id="petals"',
                  telegram_symbol + '\n  </svg>\n  <canvas id="petals"', 1)

# Hero social buttons
hero_social = '''
          <div class="hero-actions">
            <a class="btn btn-primary" href="https://github.com/resurect63" target="_blank" rel="noopener">
              <svg class="i" aria-hidden="true"><use href="#i-github"/></svg>GitHub
            </a>
            <ul class="socials" aria-label="Elsewhere">
              <li>
                <button class="icon-btn" type="button" data-copy="resurect63"
                  aria-label="Copy Discord username: resurect63" data-tip="Discord: resurect63">
                  <svg class="i" aria-hidden="true"><use href="#i-discord"/></svg>
                </button>
              </li>
              <li>
                <a class="icon-btn" href="https://t.me/resurect63" target="_blank" rel="noopener"
                  aria-label="Telegram: @resurect63" data-tip="Telegram: @resurect63">
                  <svg class="i" aria-hidden="true"><use href="#i-telegram"/></svg>
                </a>
              </li>
            </ul>
          </div>'''

s = re.sub(
    r'<div class="hero-actions">.*?</div>\s*</div>\s*<div class="hero-art">',
    hero_social + '\n        </div>\n        <div class="hero-art">',
    s, count=1, flags=re.S
)

# Featured projects section, using the original design classes.
featured = [
    project("MineDex", "A project in my development portfolio.",
            "Project", repo_url("MineDex")),
    project("NodeDrop", "A software and development project.",
            "Project", repo_url("NodeDrop")),
    project("LiveVc", "An independent voice and social platform built around voice rooms, communication and community.",
            "Independent project", repo_url("LiveVc", "LiveVC")),
    project("Legacy Launcher", "Contributing as a member of the development team.",
            "Development team", repo_url("Legacy Launcher", "LegacyLauncher"))
]

featured_section = '''
    <section class="section" id="featured" aria-labelledby="featured-title">
      <div class="container">
        <header class="section-head reveal">
          <h2 id="featured-title">Featured projects</h2>
          <p class="section-lead">Selected projects, independent work and development team contributions.</p>
        </header>
        <ol class="plugin-list reveal">
''' + "\n".join(featured) + '''
        </ol>
      </div>
    </section>
'''

s, n = re.subn(
    r'<!-- ───────────── Dumble Land ───────────── -->.*?</section>',
    featured_section,
    s, count=1, flags=re.S
)
if not n:
    raise RuntimeError("Could not locate original featured section.")

# Keep the original dynamic GitHub open source and contribution sections.
s = s.replace("Open source", "GitHub projects")
s = s.replace(
    "Things I built for my own Arch + Hyprland setup, then cleaned up enough to share.",
    "Explore my public repositories, development activity and open source work."
)
s = s.replace(
    "my GitHub",
    "my GitHub"
)
s = s.replace(
    'https://github.com/Resurect?tab=repositories',
    'https://github.com/resurect63?tab=repositories'
)

# Remove the unrelated AUR panel, replace it with a toolbox.
toolbox = '''
        <div class="toolbox reveal">
          <h3 class="sub-title">Languages &amp; tools</h3>
          <ul class="tags">
            <li>Java</li><li>JavaScript</li><li>PHP</li><li>C#</li>
            <li>HTML</li><li>CSS</li><li>IntelliJ IDEA</li>
            <li>Git</li><li>Maven</li><li>Gradle</li>
            <li>MariaDB</li><li>Windows</li><li>Termux</li>
          </ul>
        </div>
'''
s, n = re.subn(
    r'<div class="split">.*?</div>\s*</div>\s*</div>\s*</div>\s*</section>',
    toolbox + '\n      </div>\n    </section>',
    s, count=1, flags=re.S
)
if not n:
    print("Note: toolbox layout was not replaced automatically.")

# Replace Setup section with development interests.
setup = '''
    <section class="section" id="setup" aria-labelledby="setup-title">
      <div class="container">
        <header class="section-head reveal">
          <h2 id="setup-title">Development</h2>
          <p class="section-lead">Working across software development, web technologies, desktop tools and gaming communities.</p>
        </header>
        <div class="also reveal">
          <h3 class="sub-title">Currently interested in</h3>
          <dl class="also-list">
            <div><dt>Software development</dt><dd>Building practical applications and tools</dd></div>
            <div><dt>Web development</dt><dd>PHP, JavaScript, HTML and CSS</dd></div>
            <div><dt>Game communities</dt><dd>Projects and tools around gaming</dd></div>
            <div><dt>Open source</dt><dd>Learning, contributing and sharing work</dd></div>
          </dl>
        </div>
      </div>
    </section>
'''
s, n = re.subn(
    r'<!-- ───────────── Setup ───────────── -->.*?</section>',
    setup, s, count=1, flags=re.S
)
if not n:
    print("Note: original setup section was not found.")

# Contact section with original icon system and copy interaction.
contact = '''
    <section class="section section-last" id="contact" aria-labelledby="contact-title">
      <div class="container contact-grid">
        <header class="section-head reveal">
          <h2 id="contact-title">Contact</h2>
          <p class="section-lead">Get in touch or explore my work and projects.</p>
        </header>
        <ul class="links reveal">
          <li>
            <a class="link-row" href="https://github.com/resurect63" target="_blank" rel="noopener">
              <svg class="i" aria-hidden="true"><use href="#i-github"/></svg>
              <span class="link-name">GitHub</span>
              <span class="link-handle">@resurect63</span>
              <span class="link-action"><svg class="i" aria-hidden="true"><use href="#i-arrow-up-right"/></svg></span>
            </a>
          </li>
          <li>
            <button class="link-row" type="button" data-copy="resurect63" aria-label="Copy Discord username: resurect63">
              <svg class="i" aria-hidden="true"><use href="#i-discord"/></svg>
              <span class="link-name">Discord</span>
              <span class="link-handle">resurect63</span>
              <span class="link-action"><svg class="i" aria-hidden="true"><use href="#i-copy"/></svg><span class="copy-label">Copy</span></span>
            </button>
          </li>
          <li>
            <a class="link-row" href="https://t.me/resurect63" target="_blank" rel="noopener">
              <svg class="i" aria-hidden="true"><use href="#i-telegram"/></svg>
              <span class="link-name">Telegram</span>
              <span class="link-handle">@resurect63</span>
              <span class="link-action"><svg class="i" aria-hidden="true"><use href="#i-arrow-up-right"/></svg></span>
            </a>
          </li>
        </ul>
      </div>
    </section>
'''
s, n = re.subn(
    r'<!-- ───────────── Contact ───────────── -->.*?</section>',
    contact, s, count=1, flags=re.S
)
if not n:
    raise RuntimeError("Could not locate original contact section.")

# Footer and page metadata
s = s.replace('<span>Resurect</span>', '<span>resurect63</span>')
s = s.replace(
    'Repos, contributions and AUR packages load live.',
    'GitHub projects and contributions load live.'
)
s = s.replace(
    'No cookies here. Yuyuko ate them all. Saigyouji Yuyuko is from Touhou Project by ZUN.',
    'Personal developer portfolio of Resurect.'
)
s = re.sub(r'<title>.*?</title>',
           '<title>Resurect | Developer Portfolio</title>',
           s, count=1, flags=re.S)

s = re.sub(
    r'<meta name="description" content="[^"]*">',
    '<meta name="description" content="Resurect developer portfolio, projects, skills and open source work.">',
    s, count=1
)

p.write_text(s, encoding="utf-8")

# Update the data collector to use the correct GitHub account.
data_script = root / "scripts/build-data.mjs"
if data_script.exists():
    d = data_script.read_text(encoding="utf-8")
    d = d.replace("const GITHUB_USER = 'Resurect';",
                  "const GITHUB_USER = 'resurect63';")
    d = d.replace("Resurect site data", "Resurect site data")
    d = d.replace("https://github.com/Resurect",
                  "https://github.com/resurect63")
    data_script.write_text(d, encoding="utf-8")

print("\nPortfolio updated successfully.")
print("Brand: resurect63")
print("Display name: Resurect")
print("Projects: MineDex, NodeDrop, LiveVc, Legacy Launcher")
print("Socials: GitHub, Discord, Telegram")
print("\nProject destinations:")
for name in ("MineDex", "NodeDrop", "LiveVc", "Legacy Launcher"):
    print(name + ": " + repo_url(name))
