#!/usr/bin/env node
/*
 * Collects everything the page shows into data/site.json.
 *
 * GitHub Actions runs this before every deploy and every two hours (.github/workflows/deploy.yml).
 * Locally: `node scripts/build-data.mjs` (Node 20+, no dependencies).
 *
 * The page loads the repos, contributions and AUR packages itself on every visit (assets/scripts/resurect-app.js);
 * `github` and `aur` here are the copy it paints first and keeps when one of those live calls fails.
 *
 * Sources
 *   github   GitHub REST API + the public contributions calendar on github.com
 *   aur      AUR RPC, every package Resurect maintains
 *
 * When a source fails, its previous value is kept (from the last local run, or from the live
 * site in CI), so one flaky service can't blank a section.
 */
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { dirname } from 'node:path';

const GITHUB_USER = 'resurect63';
const env = process.env;
const OUT = process.argv[2] ?? 'data/site.json';
const SITE_URL = (env.SITE_URL || 'https://resurect63.github.io').replace(/\/?$/, '/');
const UA = 'Resurect site data (+https://resurect63.github.io)';

/* ---------- http ---------- */

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

async function request(url, { headers = {}, method = 'GET', body, tries = 3, timeout = 30_000 } = {}) {
  let error;
  for (let attempt = 1; attempt <= tries; attempt++) {
    try {
      const res = await fetch(url, { method, body, headers: { 'User-Agent': UA, ...headers }, signal: AbortSignal.timeout(timeout) });
      if (res.ok) return res;
      error = new Error(`${method} ${url} → HTTP ${res.status}`);
      if (res.status < 500 && res.status !== 429) break; // retrying won't change a 404
    } catch (err) {
      error = err;
    }
    if (attempt < tries) await sleep(2000 * attempt);
  }
  throw error;
}

const getJson = async (url, options) => (await request(url, options)).json();
const getText = async (url, options) => (await request(url, options)).text();

const decodeEntities = (s) => s.replace(/&(#x[0-9a-f]+|#\d+|[a-z]+);/gi, (match, e) => {
  if (e[0] === '#') return String.fromCodePoint(e[1] === 'x' || e[1] === 'X' ? parseInt(e.slice(2), 16) : parseInt(e.slice(1), 10));
  return { amp: '&', lt: '<', gt: '>', quot: '"', apos: "'", nbsp: '\u00a0' }[e.toLowerCase()] ?? match;
});

const ghHeaders = {
  Accept: 'application/vnd.github+json',
  'X-GitHub-Api-Version': '2022-11-28',
  ...(env.GITHUB_TOKEN ? { Authorization: `Bearer ${env.GITHUB_TOKEN}` } : {}),
};
const gh = (path) => getJson(`https://api.github.com/${path}`, { headers: ghHeaders });

/* ---------- GitHub ---------- */

async function github() {
  const [user, repos, readme, calendar] = await Promise.all([
    gh(`users/${GITHUB_USER}`),
    gh(`users/${GITHUB_USER}/repos?per_page=100&type=owner&sort=pushed`),
    getText(`https://api.github.com/repos/${GITHUB_USER}/${GITHUB_USER}/readme`, { headers: { ...ghHeaders, Accept: 'application/vnd.github.raw' } }).catch(() => ''),
    contributionsPage(),
  ]);

  // everything public and non-fork that has code, minus the profile README and site repos
  const shown = repos
    .filter((r) => !r.fork && !r.archived && r.language && r.name !== GITHUB_USER && !r.name.endsWith('.github.io'))
    .sort((a, b) => b.stargazers_count - a.stargazers_count || Date.parse(b.pushed_at) - Date.parse(a.pushed_at));

  const firstYear = new Date(user.created_at).getUTCFullYear();
  const thisYear = new Date().getUTCFullYear();
  const years = await Promise.all(
    Array.from({ length: thisYear - firstYear + 1 }, (_, i) => firstYear + i).map(async (year) => ({
      year,
      total: parseContributionTotal(await contributionsPage(`?from=${year}-01-01&to=${year}-12-31`)),
    })),
  );

  return {
    user: {
      login: user.login,
      name: user.name,
      url: user.html_url,
      avatar: user.avatar_url,
      location: user.location,
      createdAt: user.created_at,
      publicRepos: user.public_repos,
      followers: user.followers,
    },
    repos: await Promise.all(shown.map(async (r) => ({
      name: r.name,
      url: r.html_url,
      description: r.description,
      language: r.language,
      topics: r.topics ?? [],
      stars: r.stargazers_count,
      forks: r.forks_count,
      pushedAt: r.pushed_at,
      version: await latestTag(r.full_name),
    }))),
    skills: readmeSkills(readme),
    contributions: {
      total: years.reduce((sum, y) => sum + y.total, 0),
      since: firstYear,
      years,
      lastYear: parseContributionTotal(calendar),
      calendar: parseCalendar(calendar),
    },
  };
}

const contributionsPage = (query = '') => getText(`https://github.com/users/${GITHUB_USER}/contributions${query}`);

// newest tag rather than newest release: not every version gets a GitHub release
async function latestTag(fullName) {
  const tags = await gh(`repos/${fullName}/tags?per_page=100`);
  const [newest] = tags.map((t) => t.name).sort((a, b) => b.localeCompare(a, 'en', { numeric: true }));
  return newest ? { tag: newest, url: `https://github.com/${fullName}/releases/tag/${encodeURIComponent(newest)}` } : null;
}

function parseContributionTotal(html) {
  const text = html.replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ');
  const match = text.match(/([\d,]+|No) contributions? in (the last year|\d{4})/i);
  if (!match) throw new Error('the contributions page has no total any more');
  return match[1].toLowerCase() === 'no' ? 0 : Number(match[1].replace(/,/g, ''));
}

// daily counts for the last year, oldest first, as one contiguous run starting at `start`
function parseCalendar(html) {
  const counts = new Map();
  for (const [, id, label] of html.matchAll(/<tool-tip[^>]*\bfor="([^"]+)"[^>]*>([^<]*)<\/tool-tip>/g)) {
    const n = label.match(/^([\d,]+) contributions?/);
    counts.set(id, n ? Number(n[1].replace(/,/g, '')) : 0);
  }
  const days = [];
  for (const [tag] of html.matchAll(/<td\b[^>]*\bdata-date="[^"]+"[^>]*>/g)) {
    const attr = (name) => tag.match(new RegExp(`\\b${name}="([^"]*)"`))?.[1];
    days.push({ date: attr('data-date'), level: Number(attr('data-level') ?? 0), count: counts.get(attr('id')) ?? 0 });
  }
  if (!days.length) throw new Error('the contributions calendar has no days any more');
  days.sort((a, b) => a.date.localeCompare(b.date));
  return { start: days[0].date, counts: days.map((d) => d.count), levels: days.map((d) => d.level) };
}

// the badges under "## Skills" in the profile README, by their alt text
function readmeSkills(readme) {
  const section = readme.split(/^##\s+/m).find((part) => /^skills\b/i.test(part)) ?? '';
  return [...section.matchAll(/<img[^>]*\balt="([^"]+)"/gi)].map((m) => decodeEntities(m[1]).trim());
}

/* ---------- AUR ---------- */



/* ---------- main ---------- */

const sources = { github };

const log = (level, message) => {
  if (env.GITHUB_ACTIONS && level !== 'notice') console.log(`::${level}::${message}`);
  else console.log(`${level === 'notice' ? '·' : '!'} ${message}`);
};

// what to fall back on: the last local run, or (in CI, where there is none) the live site
const previous = await readFile(OUT, 'utf8').then(JSON.parse)
  .catch(() => getJson(new URL('data/site.json', SITE_URL), { tries: 1, timeout: 10_000 }))
  .catch(() => ({}));
const data = { generatedAt: new Date().toISOString() };
let failed = 0;

await Promise.all(Object.entries(sources).map(async ([key, load]) => {
  const started = Date.now();
  try {
    data[key] = await load(previous[key]);
    log('notice', `${key}: ok in ${((Date.now() - started) / 1000).toFixed(1)}s${data[key] === null ? ' (not configured)' : ''}`);
  } catch (err) {
    failed++;
    data[key] = previous[key] ?? null;
    log('warning', `${key}: ${err.message}${previous[key] ? ', kept the previous data' : ''}`);
  }
}));

await mkdir(dirname(OUT), { recursive: true });
await writeFile(OUT, JSON.stringify(data));
log('notice', `wrote ${OUT}`);

if (failed === Object.keys(sources).length) process.exit(1);
