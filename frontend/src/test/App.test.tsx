import { render, screen } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import App from '../App';

vi.mock('../services/api', () => ({
  api: {
    get: vi.fn().mockResolvedValue({ data: [] }),
    post: vi.fn().mockResolvedValue({ data: {} }),
    put: vi.fn().mockResolvedValue({ data: {} }),
    delete: vi.fn().mockResolvedValue({ data: {} }),
    interceptors: { request: { use: vi.fn() } },
  },
  formatINR: (val?: number | null) => (val ? `₹${val}` : '—'),
  getWebSocketUrl: (id: number) => `ws://localhost/ws/negotiations/${id}`,
}));

describe('Yujit Frontend App', () => {
  it('renders landing page hero and navigation links', () => {
    render(<App />);
    expect(screen.getByText(/Negotiate smarter/i)).toBeInTheDocument();
    expect(screen.getByText(/Explore Marketplace/i)).toBeInTheDocument();
    expect(screen.getByText(/Log in/i)).toBeInTheDocument();
  });
});
