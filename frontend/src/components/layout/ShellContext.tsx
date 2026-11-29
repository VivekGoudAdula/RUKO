import { createContext, useContext } from 'react';

/**
 * Tracks whether a page is already rendered inside the persistent
 * AuthenticatedShell so nested layout wrappers avoid rendering duplicate
 * headers or sidebars.
 */
export const ShellContext = createContext<boolean>(false);

export function useIsInsideAuthenticatedShell(): boolean {
  return useContext(ShellContext);
}
