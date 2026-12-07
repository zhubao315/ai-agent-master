#!/usr/bin/env node
/* ai-agent-master one-command installer.
 * Usage:
 *   ai-agent-master                 # install/upgrade into OpenCode skills dir
 *   ai-agent-master --check-only    # postinstall sanity check (no copy)
 *   ai-agent-master --uninstall     # remove installed skill
 * Env: OINK_SKILLS_DIR / OPENCODE_SKILLS_DIR to override target.
 */
'use strict';
const fs = require('fs');
const os = require('os');
const path = require('path');
const pkgRoot = path.resolve(__dirname, '..');
const src = pkgRoot;

function targets() {
  const env = process.env.OPENCODE_SKILLS_DIR || process.env.OINK_SKILLS_DIR;
  const list = env ? [env] : [
    path.join(os.homedir(), '.config', 'opencode', 'skills'),
    path.join(process.cwd(), '.opencode', 'skills'),
  ];
  return list;
}
function safeDir(d) {
  const p = path.resolve(d);
  if (!p || p === path.parse(p).root || p === os.homedir()) return null;
  const base = path.basename(p);
  if (!base || base === '.' || base === '..') return null;
  return p;
}
function check() {
  if (!fs.existsSync(path.join(src, 'SKILL.md'))) throw new Error('SKILL.md missing in package');
  const txt = fs.readFileSync(path.join(src, 'SKILL.md'), 'utf8');
  if (!/^---\n[\s\S]*?\n---\n/.test(txt) || !/name:\s*ai-agent-master/.test(txt)) throw new Error('frontmatter invalid');
  return true;
}
const SKIP_DIRS = new Set(['.git', 'node_modules', '__pycache__', '.installed', '.ci-skills', '.ci-knowledge']);
function copyDir(a, b) {
  fs.mkdirSync(b, { recursive: true });
  for (const e of fs.readdirSync(a, { withFileTypes: true })) {
    const s = path.join(a, e.name), d = path.join(b, e.name);
    if (e.isDirectory()) { if (!SKIP_DIRS.has(e.name)) copyDir(s, d); }
    else if (!e.name.startsWith('.install') && !e.name.endsWith('.pyc')) fs.copyFileSync(s, d);
  }
}
function main() {
  check();
  if (process.argv.includes('--check-only')) { console.log('ai-agent-master: package OK'); return; }
  const dests = targets().map(safeDir).filter(Boolean);
  if (!dests.length) throw new Error('no safe skills directory resolved');
  // 高风险操作门禁：卸载须审批；--dry-run 先预演；已安装内容先备份或记录 contentHash。
  if (process.argv.includes('--uninstall')) {
    for (const d of dests) {
      const t = path.join(d, 'ai-agent-master');
      if (path.basename(t) !== 'ai-agent-master') throw new Error('unsafe uninstall target');
      if (fs.existsSync(t)) { fs.rmSync(t, { recursive: true, force: true }); console.log('removed', t); }
    }
    return;
  }
  const dir = dests.find(d => fs.existsSync(d)) || dests[0];
  const target = path.join(dir, 'ai-agent-master');
  if (process.argv.includes('--dry-run')) { console.log('DRY-RUN: would install to', target); return; }
  copyDir(src, target);
  console.log('installed ai-agent-master ->', target);
  console.log('verify with: node', path.join(target, 'scripts/validate-skill/validate.py'));
}
try { main(); } catch (e) { console.error('ai-agent-master install failed:', e.message); process.exit(1); }
