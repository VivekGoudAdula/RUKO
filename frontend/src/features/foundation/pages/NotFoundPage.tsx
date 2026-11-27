/**
 * RUKO Frontend — 404 Not Found page.
 *
 * Lightweight, accessible page shown for unrecognized routes.
 */

import type { ReactElement } from 'react';
import { Link } from 'react-router-dom';

export function NotFoundPage(): ReactElement {
  return (
    <div
      className="min-h-screen flex flex-col items-center justify-center px-4 text-center"
      style={{ backgroundColor: '#F8FAFC' }}
    >
      <h1
        className="text-6xl font-bold mb-4"
        style={{ color: '#087F6D' }}
        aria-label="Error 404 — Page not found"
      >
        404
      </h1>
      <h2 className="text-xl font-semibold mb-2" style={{ color: '#172B36' }}>
        Page not found
      </h2>
      <p className="mb-8 max-w-sm" style={{ color: '#526471' }}>
        The page you are looking for does not exist. It may have been moved or
        is not yet implemented.
      </p>
      <Link
        to="/"
        className="inline-flex items-center justify-center rounded-lg px-6 py-3 text-base font-medium text-white transition-opacity hover:opacity-90 focus-visible:ring-2"
        style={{ backgroundColor: '#087F6D' }}
      >
        Return home
      </Link>
    </div>
  );
}
