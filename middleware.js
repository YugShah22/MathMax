/**
 * Next.js Edge Middleware — Phase 3.3 Server-Side Route Protection
 *
 * Delegates authentication & role verification to FastAPI `/api/v1/auth/me`
 * using the HttpOnly `mm_access_token` cookie before serving protected dashboards.
 */

import { NextResponse } from 'next/server';
import { evaluateRouteProtection } from '@/app/lib/routeGuard';

export async function middleware(request) {
  const decision = await evaluateRouteProtection({
    pathname: request.nextUrl.pathname,
    authCookie: request.cookies.get('mm_access_token')?.value,
    fastApiBase: process.env.FASTAPI_URL || 'http://127.0.0.1:8000',
    fetchFn: fetch,
  });

  if (decision.action === 'redirect') {
    const targetUrl = request.nextUrl.clone();
    targetUrl.pathname = decision.pathname;
    const res = NextResponse.redirect(targetUrl);
    if (decision.clearCookies) {
      res.cookies.delete('mm_access_token');
      res.cookies.delete('mm_csrf_token');
    }
    return res;
  }

  return NextResponse.next();
}

export const config = {
  matcher: ['/teacher/dashboard/:path*', '/student/dashboard/:path*'],
};
