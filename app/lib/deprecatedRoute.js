/**
 * Helper for retired legacy Next.js API routes (Phase 3.2).
 * Returns HTTP 410 Gone with a clear redirection message to FastAPI /api/v1/*.
 */
export function goneResponse() {
  return Response.json(
    {
      error: 'Gone',
      detail: 'This legacy Next.js API route has been retired as part of Phase 3.2. All business logic and database access have been unified in FastAPI under /api/v1/*. Please update your client.',
    },
    { status: 410 }
  );
}

