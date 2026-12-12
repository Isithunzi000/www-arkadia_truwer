// Straznik artefaktow Firefox: make_release_zip.py ma produkowac obok zipa
// deterministyczny XPI (te same bajty, inne rozszerzenie). Powtorny build =
// identyczny SHA-256. XPI to wejscie dla podpisu AMO i publisha na Pages.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';

const REPO = path.dirname(path.dirname(fileURLToPath(import.meta.url)));
const PKG = 'arkadia_truwer';

function makeFixture() {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'tru-xpi-'));
  fs.mkdirSync(path.join(root, 'scripts'), { recursive: true });
  for (const s of ['make_release_zip.py']) {
    fs.copyFileSync(path.join(REPO, 'scripts', s), path.join(root, 'scripts', s));
  }
  fs.mkdirSync(path.join(root, PKG), { recursive: true });
  for (const f of ['truwer.js', 'manifest.json']) {
    fs.copyFileSync(path.join(REPO, 'src', PKG, f), path.join(root, PKG, f));
  }
  return root;
}

function runMakeZip(root, version) {
  const r = spawnSync('python3',
    [path.join(root, 'scripts', 'make_release_zip.py'), root, version],
    { encoding: 'utf8' });
  return { status: r.status ?? 1, stdout: r.stdout ?? '', stderr: r.stderr ?? '' };
}

function sha256(p) {
  return crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex');
}

test('XPI: make_release_zip produkuje arkadia_truwer_X_Y_Z.xpi obok zipa', () => {
  const root = makeFixture();
  const r = runMakeZip(root, '1.2.3');
  assert.equal(r.status, 0, r.stderr);
  const zip = path.join(root, 'releases', PKG + '_1_2_3.zip');
  const xpi = path.join(root, 'releases', PKG + '_1_2_3.xpi');
  assert.ok(fs.existsSync(zip), 'zip istnieje');
  assert.ok(fs.existsSync(xpi), 'XPI istnieje obok zipa');
  assert.equal(sha256(zip), sha256(xpi), 'XPI ma byc bajtowo identyczny z zipa');
});

test('XPI: powtorny build = identyczny SHA-256 (determinizm)', () => {
  const root = makeFixture();
  assert.equal(runMakeZip(root, '1.2.3').status, 0);
  const xpi = path.join(root, 'releases', PKG + '_1_2_3.xpi');
  const h1 = sha256(xpi);
  fs.rmSync(xpi);
  assert.equal(runMakeZip(root, '1.2.3').status, 0);
  assert.equal(sha256(xpi), h1, 'rebuild zmienil SHA-256 XPI');
});
