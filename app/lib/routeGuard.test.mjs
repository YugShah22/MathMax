import test from 'node:test';
import assert from 'node:assert/strict';
import { evaluateRouteProtection } from './routeGuard.js';

test('redirects unauthenticated requests to /auth', async () => {
  const tRes = await evaluateRouteProtection({
    pathname: '/teacher/dashboard',
    authCookie: undefined,
  });
  assert.deepEqual(tRes, { action: 'redirect', pathname: '/auth', clearCookies: false });

  const sRes = await evaluateRouteProtection({
    pathname: '/student/dashboard',
    authCookie: '',
  });
  assert.deepEqual(sRes, { action: 'redirect', pathname: '/auth', clearCookies: false });
});

test('redirects invalid or expired sessions to /auth and clears cookies', async () => {
  const res = await evaluateRouteProtection({
    pathname: '/teacher/dashboard',
    authCookie: 'expired.jwt.token',
    fetchFn: async () => new Response(JSON.stringify({ detail: 'Invalid' }), { status: 401 }),
  });
  assert.deepEqual(res, { action: 'redirect', pathname: '/auth', clearCookies: true });
});

test('enforces teacher/student role isolation without redirect loops', async () => {
  const studentFetch = async () =>
    new Response(JSON.stringify({ user: { id: 's1', role: 'student' } }), { status: 200 });
  const teacherFetch = async () =>
    new Response(JSON.stringify({ user: { id: 't1', role: 'teacher' } }), { status: 200 });

  // Student hitting teacher dashboard -> redirected to student dashboard
  assert.deepEqual(
    await evaluateRouteProtection({
      pathname: '/teacher/dashboard',
      authCookie: 'valid-student-jwt',
      fetchFn: studentFetch,
    }),
    { action: 'redirect', pathname: '/student/dashboard', clearCookies: false }
  );

  // Teacher hitting student dashboard -> redirected to teacher dashboard
  assert.deepEqual(
    await evaluateRouteProtection({
      pathname: '/student/dashboard',
      authCookie: 'valid-teacher-jwt',
      fetchFn: teacherFetch,
    }),
    { action: 'redirect', pathname: '/teacher/dashboard', clearCookies: false }
  );

  // Matching roles -> allowed
  assert.deepEqual(
    await evaluateRouteProtection({
      pathname: '/teacher/dashboard',
      authCookie: 'valid-teacher-jwt',
      fetchFn: teacherFetch,
    }),
    { action: 'next' }
  );
  assert.deepEqual(
    await evaluateRouteProtection({
      pathname: '/student/dashboard',
      authCookie: 'valid-student-jwt',
      fetchFn: studentFetch,
    }),
    { action: 'next' }
  );
});

test('fails closed to /auth if FastAPI is unreachable', async () => {
  const res = await evaluateRouteProtection({
    pathname: '/student/dashboard',
    authCookie: 'some-jwt',
    fetchFn: async () => {
      throw new Error('ECONNREFUSED');
    },
  });
  assert.deepEqual(res, { action: 'redirect', pathname: '/auth', clearCookies: false });
});
