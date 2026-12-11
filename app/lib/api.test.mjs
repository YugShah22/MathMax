import test from 'node:test';
import assert from 'node:assert/strict';
import { login, register } from './api.js';

test('login and register preserve Content-Type: application/json alongside X-Auth-Mode: cookie', async () => {
  const calls = [];
  const origFetch = globalThis.fetch;
  globalThis.fetch = async (url, opts) => {
    calls.push({ url, opts });
    return new Response(
      JSON.stringify({ user: { id: 'u1', name: 'Ada', email: 'ada@mathmax.io', role: 'student' } }),
      { status: 200, headers: { 'content-type': 'application/json' } }
    );
  };

  try {
    await register({ name: 'Ada', email: 'ada@mathmax.io', password: 'Password123!', role: 'student' });
    await login({ email: 'ada@mathmax.io', password: 'Password123!', role: 'student' });

    assert.equal(calls.length, 2);
    for (const c of calls) {
      assert.equal(c.opts.credentials, 'include');
      assert.equal(c.opts.headers['Content-Type'], 'application/json');
      assert.equal(c.opts.headers['X-Auth-Mode'], 'cookie');
    }
  } finally {
    globalThis.fetch = origFetch;
  }
});
