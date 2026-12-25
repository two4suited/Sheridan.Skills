// Generates the site's pages from the repository, so they can't drift from it: a page per skill from its
// SKILL.md, a page per plugin from the marketplace manifest, the install page from the root README and the
// release notes from the git history of the skills.
import { execFileSync } from 'node:child_process';
import { existsSync, mkdirSync, readdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = join(dirname(fileURLToPath(import.meta.url)), '..', '..');
const content = join(root, 'docs', 'src', 'content', 'docs');
const BASE = '/Sheridan.Skills';
const REPO = 'https://github.com/two4suited/Sheridan.Skills';

// The folder of each plugin's skills. A new plugin needs an entry here: the build fails without one.
const skillFolders = { 'sheridan-aspire': 'plugins/sheridan-aspire/skills', 'sheridan-workflow': 'skills' };

const read = (path) => readFileSync(join(root, path), 'utf8').replace(/^\uFEFF/, '').replace(/\r\n/g, '\n');
// The log with its file names passes Node's default limit of 1 MiB in time.
const git = (...args) => execFileSync('git', ['-C', root, ...args], { encoding: 'utf8', maxBuffer: 64 * 1024 * 1024 });
const yaml = (s) => JSON.stringify(s);
// A plain description as Markdown: code spans stay, options go in code, and the rest is escaped.
const prose = (s) => s.split(/(`[^`]*`|--[A-Za-z][\w-]*(?: <\w+>)?)/)
  .map((part, i) => (i % 2 ? (part.startsWith('`') ? part : `\`${part}\``) : part.replace(/[\\*_[\]<>]/g, '\\$&'))).join('');
const write = (path, lines) => {
  mkdirSync(dirname(join(content, path)), { recursive: true });
  writeFileSync(join(content, path), `${lines.join('\n').trimEnd()}\n`);
};

const marketplace = JSON.parse(read('.claude-plugin/marketplace.json'));
const names = marketplace.plugins.map((p) => p.name);
const unknown = names.filter((n) => !skillFolders[n]);
const gone = Object.keys(skillFolders).filter((n) => !names.includes(n));
if (unknown.length || gone.length) {
  throw new Error(`Update "skillFolders" in docs/scripts/sync-skills.mjs. Not listed: ${unknown.join(', ') || 'none'}. No such plugin: ${gone.join(', ') || 'none'}.`);
}

// The frontmatter's name and description. A description is one line or a ">-" block (README, "Changing a skill").
const parseSkill = (path) => {
  const [, front, body] = read(path).match(/^---\n([\s\S]*?)\n---\n([\s\S]*)$/) ?? [];
  const field = (key) => {
    const [, first, rest] = front?.match(new RegExp(`^${key}:[ \\t]*(.*)((?:\\n[ \\t]+.*)*)`, 'm')) ?? [];
    const value = /^>-?$/.test(first ?? '') ? rest : `${first ?? ''}${rest ?? ''}`;
    return value.replace(/\s+/g, ' ').trim().replace(/^(["'])(.*)\1$/, '$2');
  };
  const skill = { name: field('name'), description: field('description'), body };
  if (!skill.name || !skill.description) throw new Error(`No name and description in ${path}.`);
  return skill;
};

const plugins = marketplace.plugins.map((plugin) => ({
  ...plugin,
  skills: readdirSync(join(root, skillFolders[plugin.name]), { withFileTypes: true })
    .filter((d) => d.isDirectory() && existsSync(join(root, skillFolders[plugin.name], d.name, 'SKILL.md')))
    .map((d) => d.name)
    .sort()
    .map((folder) => {
      const dir = `${skillFolders[plugin.name]}/${folder}`;
      return { ...parseSkill(`${dir}/SKILL.md`), folder, dir, url: `${BASE}/plugins/${plugin.name}/${folder}/` };
    }),
}));
const skills = plugins.flatMap((p) => p.skills);

// Changes a Markdown text outside its fenced code blocks.
const outsideCode = (markdown, change) => {
  let fence;
  return markdown.split('\n').map((line) => {
    const marker = line.match(/^\s*(`{3,}|~{3,})/)?.[1];
    if (marker) {
      if (!fence) fence = marker;
      else if (marker[0] === fence[0] && marker.length >= fence.length && line.trim() === marker) fence = undefined;
      return line;
    }
    return fence ? line : change(line);
  }).join('\n');
};

// Points a relative link at the site page of a skill, or at GitHub. `dir` is the folder of the linking file.
// Links in `inline code` are examples and stay as they are.
const rewriteLinks = (markdown, dir) => outsideCode(markdown, (line) => line.split(/(`[^`]*`)/).map((part, i) => (i % 2 ? part
  : part.replace(/\]\((?!https?:|mailto:|#)([^)\s]+)\)/g, (_, link) => {
    const [path, anchor] = link.split('#');
    const target = new URL(path, `file:///${dir ? `${dir}/` : ''}`).pathname.slice(1).replace(/\/$/, '');
    const skill = skills.find((s) => target === s.dir || target === `${s.dir}/SKILL.md`);
    const hash = anchor ? `#${anchor}` : '';
    return skill ? `](${skill.url}${hash})` : `](${REPO}/blob/main/${target}${hash})`;
  }))).join(''));

// The history of the skills, newest first. It needs a full clone.
if (git('rev-parse', '--is-shallow-repository').trim() === 'true') {
  throw new Error('The release notes need the whole git history: fetch it with "git fetch --unshallow" (in Actions, fetch-depth: 0).');
}
// Skills have moved between these folders, so a change is matched to a skill by its folder's name.
const commits = git('log', '--first-parent', '--diff-merges=first-parent', '--name-only', '--format=%x01%H%x00%cI%x00%s%x00%b%x00', 'HEAD', '--', 'skills', 'plugins')
  .split('\x01').filter(Boolean).map((entry) => {
    const [hash, time, rawSubject, body, files] = entry.split('\0');
    const folders = new Set(files.split('\n').map((f) => f.match(/^(?:plugins\/[^/]+\/)?skills\/([^/]+)\//)?.[1]));
    // A merge commit keeps the pull request's title in its body.
    const merge = rawSubject.match(/^Merge pull request #(\d+) /);
    const subject = merge && body.trim() ? `${body.trim().split('\n')[0]} (#${merge[1]})` : rawSubject;
    return { hash, date: new Date(time).toISOString().slice(0, 10), subject, skills: skills.filter((s) => folders.has(s.folder)) };
  });

// A commit's title as Markdown, with its pull request linked.
const title = (commit) => {
  const [, text, pull] = commit.subject.match(/^(.*?)(?: \(#(\d+)\))?$/);
  const escape = (part) => part.replace(/[\\`*_[\]<>]/g, '\\$&').replace(/@/g, '&#64;');
  // Command line options go in code, or their "--" would be shown as a dash.
  const safe = text.split(/(--[A-Za-z][\w-]*)/).map((part, i) => (i % 2 ? `\`${part}\`` : escape(part))).join('');
  return pull ? `${safe} ([#${pull}](${REPO}/pull/${pull}))` : `${safe} ([${commit.hash.slice(0, 7)}](${REPO}/commit/${commit.hash}))`;
};

for (const dir of ['get-started', 'plugins', 'reference']) rmSync(join(content, dir), { recursive: true, force: true });

for (const plugin of plugins) {
  for (const skill of plugin.skills) {
    const changes = commits.filter((c) => c.skills.includes(skill));
    // The page has its own title, and the sample markers are only for scripts/check-samples.py.
    const body = rewriteLinks(skill.body.replace(/^\s*# .+\n+/, '').replace(/^[ \t]*<!-- sample: .*-->\n/gm, ''), skill.dir);
    write(`plugins/${plugin.name}/${skill.folder}.md`, [
      '---',
      `title: ${yaml(skill.name)}`,
      `description: ${yaml(skill.description)}`,
      `editUrl: ${REPO}/edit/main/${skill.dir}/SKILL.md`,
      '---',
      '',
      `[Source](${REPO}/blob/main/${skill.dir}/SKILL.md) · [Recent changes](#recent-changes)`,
      '',
      `In the \`${plugin.name}\` plugin. ${prose(skill.description)}`,
      '',
      body.trim(),
      '',
      '## Recent changes',
      '',
      ...changes.slice(0, 10).map((c) => `- ${c.date}: ${title(c)}`),
      '',
      `All changes to all skills are in the [release notes](${BASE}/reference/release-notes/).`,
    ]);
  }
  write(`plugins/${plugin.name}/index.md`, [
    '---',
    `title: ${yaml(plugin.name)}`,
    `description: ${yaml(plugin.description)}`,
    'sidebar:',
    '  label: Overview',
    '  order: 0',
    'editUrl: false',
    '---',
    '',
    plugin.description,
    '',
    '```bash',
    'claude plugin marketplace add two4suited/Sheridan.Skills',
    `claude plugin install ${plugin.name}@${marketplace.name}`,
    '```',
    '',
    ...plugin.skills.flatMap((s) => [`## [${s.name}](${s.url})`, '', prose(s.description), '']),
  ]);
}

// The install page is the root README's introduction and the sections about using the plugins.
const readme = read('README.md').replace(/^# .+\n+/, '');
const sections = readme.split(/^(?=## )/m);
const section = (heading) => {
  const found = sections.find((s) => s.startsWith(`## ${heading}\n`));
  if (!found) throw new Error(`The root README has no "## ${heading}" section (docs/scripts/sync-skills.mjs).`);
  return found.trim();
};
write('get-started/install.md', [
  '---',
  'title: Install',
  'description: Add the marketplace, install a plugin and keep it up to date.',
  `editUrl: ${REPO}/edit/main/README.md`,
  '---',
  '',
  rewriteLinks([sections[0].replace(/^\[Documentation site\].*\n\n?/m, '').trim(), section('Install'), section('Updates'), section('Official Aspire skills')].join('\n\n'), ''),
]);

const notes = [
  '---',
  'title: Release notes',
  'description: What changed in the skills, by date.',
  'editUrl: false',
  'tableOfContents:',
  '  maxHeadingLevel: 2',
  '---',
  '',
  `The plugins have no version numbers: every merge to \`main\` is an update ([how to update](${BASE}/get-started/install/#updates)). Installs through Sheridan.Aspire.Platform get a change when it moves its pin.`,
  '',
];
for (const date of new Set(commits.map((c) => c.date))) {
  notes.push(`## ${date}`, '');
  for (const c of commits.filter((commit) => commit.date === date)) {
    const changed = c.skills.length > 3 ? `${c.skills.length} skills` : c.skills.map((s) => `[${s.name}](${s.url})`).join(', ');
    notes.push(`- ${title(c)}${changed ? `. _${changed}_` : ''}`);
  }
  notes.push('');
}
write('reference/release-notes.md', notes);
console.log(`Synced ${skills.length} skill pages and ${commits.length} changes.`);
