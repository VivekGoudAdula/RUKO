import { render, screen } from '@testing-library/react';
import { MemoryRouter, Routes, Route } from 'react-router-dom';
import { describe, it, expect } from 'vitest';
import { AccessibilityProvider } from '@/features/accessibility/context/AccessibilityContext';
import { NotFoundPage } from '@/features/foundation/pages/NotFoundPage';

function renderNotFound() {
  return render(
    <AccessibilityProvider>
      <MemoryRouter initialEntries={['/unknown-route']}>
        <Routes>
          <Route path="*" element={<NotFoundPage />} />
        </Routes>
      </MemoryRouter>
    </AccessibilityProvider>,
  );
}

describe('NotFoundPage', () => {
  it('renders a 404 heading', () => {
    renderNotFound();
    expect(screen.getByText('404')).toBeInTheDocument();
  });

  it('displays a helpful message', () => {
    renderNotFound();
    expect(screen.getByText(/page not found/i)).toBeInTheDocument();
  });

  it('provides a link back to home', () => {
    renderNotFound();
    const link = screen.getByRole('link', { name: /return home/i });
    expect(link).toHaveAttribute('href', '/');
  });
});
