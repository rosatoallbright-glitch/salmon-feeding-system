import { ApiError, type ErrorBody, NetworkError, type TokenResponse, type User } from '../types';

const BASE = import.meta.env.VITE_API_BASE_URL || '/api';

let access_token: string | null = null;
let refresh_token: string | null = null;

type Headers = Record<string, string>;

const authListeners = new Set<(access: string | null) => void>();

export function onAuthChange(listener: (access: string | null) => void): () => void {
  authListeners.add(listener);
  listener(access_token);
  return () => authListeners.delete(listener);
}

export function getAccessToken(): string | null {
  return access_token;
}

export function setTokens(access: string, refresh: string): void {
  access_token = access;
  refresh_token = refresh;
  Object.values(authListeners).forEach((fn) => fn && fn(access_token));
}

export function clearTokens(): void {
  access_token = null;
  refresh_token = null;
  Object.values(authListeners).forEach((fn) => fn && fn(null));
}

async function parseError(response: Response): Promise<ApiError> {
  let body: ErrorBody;
  try {
    body = (await response.json()) as ErrorBody;
  } catch {
    body = {
      title: 'ERROR',
      status: response.status,
      detail: response.statusText,
      request_id: '',
    };
  }
  return new ApiError(response.status, body);
}

async function doFetch<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers: Headers = { ...(init.headers as Headers) };
  if (access_token) headers.Authorization = `Bearer ${access_token}`;
  if (init.body) headers['Content-Type'] = headers['Content-Type'] || 'application/json';

  let response: Response;
  try {
    response = await fetch(`${BASE}${path}`, { ...init, headers, credentials: 'include' });
  } catch (cause) {
    throw new NetworkError((cause as Error)?.message);
  }

  if (response.status === 401 && access_token && path !== '/auth/refresh') {
    const refreshed = await refresh();
    if (refreshed) return doFetch<T>(path, init);
  }

  if (!response.ok) throw await parseError(response);
  return (await response.json()) as T;
}

let refreshInFlight: Promise<boolean> | null = null;

export async function refresh(): Promise<boolean> {
  if (!refresh_token) return false;
  if (refreshInFlight) return refreshInFlight;

  refreshInFlight = (async () => {
    try {
      const response = await fetch(`${BASE}/auth/refresh`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ refresh_token }),
      });
      if (!response.ok) {
        clearTokens();
        return false;
      }
      const data = (await response.json()) as TokenResponse;
      setTokens(data.access_token, data.refresh_token);
      return true;
    } catch {
      clearTokens();
      return false;
    } finally {
      refreshInFlight = null;
    }
  })();

  return refreshInFlight;
}

export const apiClient = {
  get<T>(path: string): Promise<T> {
    return doFetch<T>(path, { method: 'GET' });
  },
  post<T>(path: string, data: unknown): Promise<T> {
    return doFetch<T>(path, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
  },
  put<T>(path: string, data: unknown): Promise<T> {
    return doFetch<T>(path, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
  },
  delete<T>(path: string): Promise<T> {
    return doFetch<T>(path, { method: 'DELETE' });
  },
  patch<T>(path: string, data: unknown): Promise<T> {
    return doFetch<T>(path, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    });
  },
  login(username: string, password: string): Promise<TokenResponse> {
    return apiClient.post<TokenResponse>('/auth/login', { username, password }).then((data) => {
      setTokens(data.access_token, data.refresh_token);
      return data;
    });
  },
  register(data: {
    username: string;
    password: string;
    display_name: string;
  }): Promise<TokenResponse> {
    return apiClient.post<TokenResponse>('/auth/register', data).then((res) => {
      setTokens(res.access_token, res.refresh_token);
      return res;
    });
  },
  getMe(): Promise<User> {
    return apiClient.get<User>('/auth/me');
  },
  getUsers() {
    return apiClient.get<import('../types').UserManage[]>('/auth/users');
  },
  updateUserRole(id: string, role: string) {
    return apiClient.patch<import('../types').UserManage>(`/auth/users/${id}/role`, { role });
  },
  updateUserActive(id: string, is_active: boolean) {
    return apiClient.patch<import('../types').UserManage>(`/auth/users/${id}/active`, {
      is_active,
    });
  },
};
