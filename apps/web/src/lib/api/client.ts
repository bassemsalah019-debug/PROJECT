/**
 * Typed fetch wrapper for the FaultLens API.
 *
 * Attaches the access token, transparently refreshes it once on a 401, and
 * exposes helpers for JSON, binary (ArrayBuffer), and FormData payloads.
 * Run `npm run gen:api` to regenerate strict types from the live OpenAPI schema.
 */

import { tokens } from "./tokens";

const API_BASE = "/api/v1";

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
    public body?: unknown,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

function authHeaders(extra?: HeadersInit): Headers {
  const h = new Headers(extra);
  const access = tokens.access;
  if (access) h.set("Authorization", `Bearer ${access}`);
  return h;
}

async function tryRefresh(): Promise<boolean> {
  const refresh = tokens.refresh;
  if (!refresh) return false;
  const res = await fetch(`${API_BASE}/auth/refresh`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ refresh_token: refresh }),
  });
  if (!res.ok) return false;
  const data = (await res.json()) as { access_token: string; refresh_token: string };
  tokens.set(data.access_token, data.refresh_token);
  return true;
}

async function request(path: string, init: RequestInit, retry = true): Promise<Response> {
  const res = await fetch(`${API_BASE}${path}`, { ...init, headers: authHeaders(init.headers) });
  if (res.status === 401 && retry) {
    if (await tryRefresh()) return request(path, init, false);
    tokens.clear();
  }
  return res;
}

async function parseError(res: Response, path: string): Promise<never> {
  let body: unknown;
  try {
    body = await res.json();
  } catch {
    body = await res.text();
  }
  const detail =
    typeof body === "object" && body && "detail" in body
      ? String((body as { detail: unknown }).detail)
      : `API ${res.status}`;
  throw new ApiError(res.status, detail, body);
}

export const api = {
  async get<T>(path: string): Promise<T> {
    const res = await request(path, { method: "GET" });
    if (!res.ok) await parseError(res, path);
    return (await res.json()) as T;
  },

  async post<T>(path: string, body?: unknown): Promise<T> {
    const res = await request(path, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
    if (!res.ok) await parseError(res, path);
    return (await res.json()) as T;
  },

  async postForm<T>(path: string, form: FormData): Promise<T> {
    const res = await request(path, { method: "POST", body: form });
    if (!res.ok) await parseError(res, path);
    return (await res.json()) as T;
  },

  async del(path: string): Promise<void> {
    const res = await request(path, { method: "DELETE" });
    if (!res.ok && res.status !== 204) await parseError(res, path);
  },

  /** Fetch a binary artifact (slice PNG, 3D cube) with auth + 401 refresh. */
  async raw(path: string): Promise<Response> {
    const res = await request(path, { method: "GET" });
    if (!res.ok) await parseError(res, path);
    return res;
  },
};

/** Public (no-auth) login call. */
export async function login(email: string, password: string) {
  const res = await fetch(`${API_BASE}/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
  });
  if (!res.ok) await parseError(res, "/auth/login");
  return (await res.json()) as { access_token: string; refresh_token: string };
}
