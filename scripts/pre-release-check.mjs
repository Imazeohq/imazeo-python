#!/usr/bin/env node
/** Local pre-release checks. Verify release metadata and run the offline test suite. */
import { spawnSync } from 'node:child_process';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');

function fail(message) {
  console.error(`pre-release-check: ${message}`);
  process.exit(1);
}

function run(command, args) {
  const result = spawnSync(command, args, {
    cwd: root,
    stdio: 'inherit',
    shell: false,
    env: process.env,
  });
  if (result.error) fail(`failed to start ${command}: ${result.error.message}`);
  if (result.status !== 0) process.exit(result.status ?? 1);
}

run('python', ['scripts/check-release.py']);

const deps = spawnSync('python', ['-c', 'import pytest, httpx'], {
  cwd: root,
  encoding: 'utf8',
  shell: false,
  env: process.env,
});

if (deps.error || deps.status !== 0) {
  fail('pytest and httpx are required to verify the SDK');
}

run('python', ['-m', 'pytest']);
