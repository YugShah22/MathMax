const PROTECTED_PREFIXES = ['/teacher/dashboard', '/student/dashboard'];

/**
 * Pure server-side route protection evaluator used by Next.js middleware.
 * Validates the HttpOnly `mm_access_token` cookie against FastAPI `/api/v1/auth/me`.
 */
export async function evaluateRouteProtection({
  pathname,
  authCookie,
  fastApiBase = 'http://127.0.0.1:8000',
  fetchFn = fetch,
}) {
  const isProtected = PROTECTED_PREFIXES.some((prefix) =>
    pathname.startsWith(prefix)
  );
  if (!isProtected) {
    return { action: 'next' };
  }

  if (!authCookie) {
    return { action: 'redirect', pathname: '/auth', clearCookies: false };
  }

  try {
    const authRes = await fetchFn(`${fastApiBase}/api/v1/auth/me`, {
      method: 'GET',
      headers: {
        Cookie: `mm_access_token=${authCookie}`,
      },
      cache: 'no-store',
    });

    if (!authRes.ok) {
      return { action: 'redirect', pathname: '/auth', clearCookies: true };
    }

    const data = await authRes.json();
    const role = data?.user?.role;

    if (pathname.startsWith('/teacher/dashboard') && role !== 'teacher') {
      if (role === 'student') {
        return { action: 'redirect', pathname: '/student/dashboard', clearCookies: false };
      }
      return { action: 'redirect', pathname: '/auth', clearCookies: true };
    }

    if (pathname.startsWith('/student/dashboard') && role !== 'student') {
      if (role === 'teacher') {
        return { action: 'redirect', pathname: '/teacher/dashboard', clearCookies: false };
      }
      return { action: 'redirect', pathname: '/auth', clearCookies: true };
    }

    return { action: 'next' };
  } catch {
    return { action: 'redirect', pathname: '/auth', clearCookies: false };
  }
}
