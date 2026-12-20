// Build from the five public cards, export, mount in a second home and replay.
// Default mode never writes inside the checkout.
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import {
  copyFileSync, existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync,
} from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { withReader } from './reader.mjs';

const root = fileURLToPath(new URL('../', import.meta.url));
const saved = join(root, 'evidence');
const generate = process.argv[2] === '--export-new';
if (generate && existsSync(saved)) throw new Error('Refusing to overwrite existing evidence');
const work = mkdtempSync(join(tmpdir(), 'round-ledger-'));
const pub = join(work, 'publisher');
const viewer = join(work, 'viewer');
const out = join(work, 'export');
const boxes = join(pub, '.knolo', 'box');
const config = join(pub, 'box.json');
const mount = join(viewer, 'mount.json');
const box = join(root, 'node_modules/@knolo/box/bin/knolo-box.mjs');
const cli = join(root, 'node_modules/@knolo/cli/bin/knolo.mjs');
const mcp = join(root, 'node_modules/@knolo/mcp/bin/knolo-mcp.mjs');
const questions = [
  ['replay', 'inclusive rewind', 'The second ruling voids b4'],
  ['identity', 'reused kill identifiers', 'Only (c3, ace)'],
  ['sides', 'side swaps', 'hold on side 0 goes to amber'],
  ['finality', 'score reconciliation', 'amber 2, blue 3'],
  ['input', 'event contract', 'Reject duplicate JSON keys'],
];

const json = path => JSON.parse(readFileSync(path, 'utf8'));
const put = (path, data) => writeFileSync(path, JSON.stringify(data, null, 2) + '\n', { flag: 'wx' });
function isolated(home) {
  return { HOME: home, USERPROFILE: home, PATH: process.env.PATH,
    ...(process.env.SystemRoot && { SystemRoot: process.env.SystemRoot }),
    TMPDIR: home, TEMP: home, TMP: home };
}
function run(home, program, ...args) {
  return execFileSync(process.execPath, [program, ...args], {
    cwd: home, env: isolated(home), encoding: 'utf8', timeout: 30000, windowsHide: true,
  });
}
const knolo = (...args) => run(viewer, cli, ...args);

function build() {
  mkdirSync(join(pub, 'managed'), { recursive: true });
  mkdirSync(viewer);
  run(pub, box, 'init', '--config', config, '--skills', join(root, 'skills'),
    '--managed-skills', join(pub, 'managed'), '--agent', 'publisher');
  const scopes = json(config).scopes;
  for (const name of ['memory', 'transcripts', 'files']) assert.deepEqual(scopes[name].roots, []);
  run(pub, box, 'build', '--config', config);
  const report = JSON.parse(run(pub, box, 'export', '--config', config, '--out', out,
    '--license', 'Apache-2.0'));
  assert.equal(report.ok, true);
  assert.deepEqual(report.findings, []);
  assert.deepEqual(report.images.map(i => i.scope), ['skills']);
  const { sha256, stateRoot, chunks } = report.images[0];
  assert.equal(chunks, questions.length);
  const pin = { sha256, stateRoot };
  if (generate) {
    mkdirSync(saved);
    put(join(saved, 'pin.json'), pin);
    copyFileSync(join(out, 'skills.v5'), join(saved, 'skills.v5'));
    copyFileSync(join(boxes, 'policy.json'), join(saved, 'policy.json'));
  }
  assert.deepEqual(json(join(saved, 'pin.json')), pin);
  assert.deepEqual(readFileSync(join(out, 'skills.v5')), readFileSync(join(saved, 'skills.v5')));
  assert.deepEqual(json(join(boxes, 'policy.json')), json(join(saved, 'policy.json')));
  return pin;
}

function checkReceipt(bundle, image, pin, query, objectId) {
  const record = json(bundle).receipt;
  assert.equal(record.query, query);
  assert.equal(record.match, 'all');
  assert.deepEqual(record.returned.map(r => r.objectId), [objectId]);
  const verify = JSON.parse(knolo('receipt', 'verify', bundle, '--pack', image));
  assert.equal(verify.ok, true);
  assert.equal(verify.decision, 'allow');
  assert.equal(verify.integrity, 'record-and-replay');
  assert.equal(verify.byteSha256, pin.sha256);
  assert.equal(verify.stateRoot, pin.stateRoot);
  return verify;
}

async function replay(pin) {
  const image = join(saved, 'skills.v5');
  knolo('verify', image);
  const installed = JSON.parse(knolo('mount', 'add', 'sha256:' + pin.sha256, '--path', image,
    '--policy', join(saved, 'policy.json'), '--config', mount, '--id', 'skills',
    '--agent', 'reviewer', '--audit-dir', join(viewer, 'audit')));
  assert.equal(installed.stateRoot, pin.stateRoot);
  await withReader(mcp, mount, isolated(viewer), async call => {
    for (const [card, query, answer] of questions) {
      const result = await call('knolo_search', { query, limit: 5, imageIds: ['skills'] });
      const hit = result.hits[0];
      assert.ok(hit, query);
      const { imageId, objectId, stateRoot, receiptId } = hit;
      assert.equal(stateRoot, pin.stateRoot);
      const page = await call('knolo_get', { imageId, objectId, stateRoot });
      assert.ok(page.content.includes('skills/' + card + '/SKILL.md'), query);
      assert.ok(page.content.includes(answer), query);
      const fresh = join(viewer, card + '.json');
      knolo('receipt', 'export', receiptId, '--config', mount, '--out', fresh);
      checkReceipt(fresh, image, pin, query, objectId);
      const bundle = join(saved, card + '.receipt.json');
      if (generate) copyFileSync(fresh, bundle);
      const verified = checkReceipt(bundle, image, pin, query, objectId);
      const citation = JSON.parse(knolo('receipt', 'cite', bundle, '--pack', image));
      assert.equal(citation.pack.stateRoot, pin.stateRoot);
      for (const [action, data] of [['verify', verified], ['cite', citation]]) {
        const record = join(saved, card + '.' + action + '.json');
        if (generate) put(record, data);
        assert.deepEqual(json(record), data);
      }
      console.log('PASS', card, query, verified.receiptId);
    }
  });
}

try {
  const pin = build();
  console.log('Image matches', pin.sha256, pin.stateRoot);
  await replay(pin);
} finally {
  // Only the directory returned by mkdtempSync above belongs to this run.
  rmSync(work, { recursive: true, force: true });
}
