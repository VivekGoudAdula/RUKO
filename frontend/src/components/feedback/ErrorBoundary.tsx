/**
 * RUKO Frontend — React Error Boundary.
 *
 * Catches uncaught render errors and displays a recovery screen
 * instead of a permanently blank page.
 *
 * Production: stack traces are intentionally hidden.
 * Development: Vite overlays errors separately.
 */

import { Component, type ErrorInfo, type ReactNode } from 'react';

interface ErrorBoundaryProps {
  children: ReactNode;
}

interface ErrorBoundaryState {
  hasError: boolean;
}

export class ErrorBoundary extends Component<
  ErrorBoundaryProps,
  ErrorBoundaryState
> {
  constructor(props: ErrorBoundaryProps) {
    super(props);
    this.state = { hasError: false };
  }

  static getDerivedStateFromError(): ErrorBoundaryState {
    return { hasError: true };
  }

  componentDidCatch(error: Error, info: ErrorInfo): void {
    // Log to console in development. Avoid logging in production.
    if (import.meta.env['DEV'] as boolean | undefined) {
      console.error('[RUKO ErrorBoundary]', error, info);
    }
  }

  handleReload = (): void => {
    window.location.reload();
  };

  render(): ReactNode {
    if (this.state.hasError) {
      return (
        <div
          role="alert"
          style={{
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'center',
            justifyContent: 'center',
            minHeight: '100vh',
            padding: '2rem',
            backgroundColor: '#F8FAFC',
            color: '#172B36',
            fontFamily: 'system-ui, sans-serif',
            textAlign: 'center',
          }}
        >
          <h1 style={{ fontSize: '1.5rem', fontWeight: 700, marginBottom: '1rem' }}>
            Something went wrong
          </h1>
          <p style={{ color: '#526471', marginBottom: '2rem', maxWidth: '36rem' }}>
            An unexpected error occurred. Please reload the page. If the
            problem continues, check the browser console for more information.
          </p>
          <button
            onClick={this.handleReload}
            style={{
              backgroundColor: '#087F6D',
              color: '#ffffff',
              border: 'none',
              borderRadius: '0.5rem',
              padding: '0.75rem 2rem',
              fontSize: '1rem',
              cursor: 'pointer',
              minHeight: '44px',
            }}
          >
            Reload page
          </button>
        </div>
      );
    }

    return this.props.children;
  }
}
