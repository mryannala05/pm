export type SessionInfo = {
  authenticated: boolean;
  username: string | null;
};

async function requestJson<T>(path: string, body?: Record<string, string>): Promise<T> {
  const response = await fetch(path, {
    method: body ? "POST" : "GET",
    credentials: "same-origin",
    headers: body ? { "Content-Type": "application/json" } : undefined,
    body: body ? JSON.stringify(body) : undefined,
    cache: "no-store",
  });
  const result = await response.json();
  if (!response.ok) {
    throw new Error(result.detail ?? "Request failed.");
  }
  return result as T;
}

export const getSession = () => requestJson<SessionInfo>("/api/auth/me");

export const login = (username: string, password: string) =>
  requestJson<SessionInfo>("/api/auth/login", { username, password });

export const logout = () =>
  requestJson<{ authenticated: false }>("/api/auth/logout", {});
