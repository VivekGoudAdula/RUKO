import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactElement,
  type ReactNode,
} from 'react';
import { useTranslation } from 'react-i18next';
import {
  apiGet,
  apiPost,
  clearCsrfToken,
  refreshCsrfToken,
  setUnauthorizedHandler,
} from '@/services/apiClient';
import { isSupportedLocale } from '@/i18n/languageRegistry';
import type { ApiResult, LogoutResponse, UserPublic, UserRole } from '@/types/api';

export interface RegisterPayload {
  username: string;
  display_name: string;
  password: string;
  role: UserRole;
  preferred_locale: string;
}

export interface LoginPayload {
  username: string;
  password: string;
}

export interface AuthContextValue {
  user: UserPublic | null;
  loading: boolean;
  refreshUser: () => Promise<UserPublic | null>;
  setUser: (user: UserPublic | null) => void;
  login: (payload: LoginPayload) => Promise<ApiResult<UserPublic>>;
  register: (payload: RegisterPayload) => Promise<ApiResult<UserPublic>>;
  logout: () => Promise<void>;
  logoutAll: () => Promise<ApiResult<LogoutResponse>>;
}

const GUEST_AUTH_CONTEXT: AuthContextValue = {
  user: null,
  loading: false,
  refreshUser: () => Promise.resolve(null),
  setUser: () => undefined,
  login: () => Promise.resolve({ ok: false, error: 'AuthProvider not mounted' }),
  register: () => Promise.resolve({ ok: false, error: 'AuthProvider not mounted' }),
  logout: () => Promise.resolve(),
  logoutAll: () => Promise.resolve({ ok: false, error: 'AuthProvider not mounted' }),
};

const AuthContext = createContext<AuthContextValue>(GUEST_AUTH_CONTEXT);

/**
 * Provides server-verified authentication state backed by HttpOnly session cookies.
 * Never persists auth tokens in localStorage or sessionStorage.
 */
export function AuthProvider({ children }: { children: ReactNode }): ReactElement {
  const [user, setUser] = useState<UserPublic | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const { i18n } = useTranslation();

  const applyLocale = useCallback(
    (locale: string) => {
      if (isSupportedLocale(locale) && i18n.language !== locale) {
        void i18n.changeLanguage(locale);
      }
    },
    [i18n],
  );

  const refreshUser = useCallback(async (): Promise<UserPublic | null> => {
    const result = await apiGet<UserPublic>('/auth/me');
    if (result.ok) {
      setUser(result.data);
      return result.data;
    }
    setUser(null);
    return null;
  }, []);

  useEffect(() => {
    setUnauthorizedHandler(() => {
      setUser(null);
    });
    return () => {
      setUnauthorizedHandler(null);
    };
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    void (async () => {
      const result = await apiGet<UserPublic>('/auth/me', { signal: controller.signal });
      if (controller.signal.aborted) return;
      if (result.ok) {
        setUser(result.data);
        await refreshCsrfToken();
      } else {
        setUser(null);
      }
      setLoading(false);
    })();
    return () => {
      controller.abort();
    };
  }, []);

  const login = useCallback(
    async (payload: LoginPayload): Promise<ApiResult<UserPublic>> => {
      clearCsrfToken();
      const result = await apiPost<UserPublic>('/auth/login', payload, { skipCsrf: true });
      if (result.ok) {
        setUser(result.data);
        applyLocale(result.data.preferred_locale);
        await refreshCsrfToken();
      }
      return result;
    },
    [applyLocale],
  );

  const register = useCallback(
    async (payload: RegisterPayload): Promise<ApiResult<UserPublic>> => {
      const result = await apiPost<UserPublic>('/auth/register', payload, { skipCsrf: true });
      if (result.ok) {
        const loginResult = await login({
          username: payload.username,
          password: payload.password,
        });
        if (loginResult.ok) {
          return loginResult;
        }
      }
      return result;
    },
    [login],
  );

  const logout = useCallback(async (): Promise<void> => {
    await apiPost<LogoutResponse>('/auth/logout');
    clearCsrfToken();
    setUser(null);
  }, []);

  const logoutAll = useCallback(async (): Promise<ApiResult<LogoutResponse>> => {
    const result = await apiPost<LogoutResponse>('/auth/logout-all');
    if (result.ok) {
      clearCsrfToken();
      setUser(null);
    }
    return result;
  }, []);

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      loading,
      refreshUser,
      setUser,
      login,
      register,
      logout,
      logoutAll,
    }),
    [user, loading, refreshUser, login, register, logout, logoutAll],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

/** Access current authenticated user and session actions. */
// eslint-disable-next-line react-refresh/only-export-components
export function useAuth(): AuthContextValue {
  return useContext(AuthContext);
}
