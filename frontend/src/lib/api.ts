// Calls to the backend API from the Astro server (page frontmatter, endpoints). The browser calls /api on
// the same host instead, and src/pages/api/[...path].ts forwards it here.
const API = (process.env.API_INTERNAL_URL ?? 'http://localhost:8000').replace(/\/$/, '');

export class ApiError extends Error {
  constructor(
    readonly path: string,
    readonly status: number,
  ) {
    super(`API ${path} answered ${status}`);
  }
}

export async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API}/api${path}`, {
    ...init,
    headers: { accept: 'application/json', 'content-type': 'application/json', ...init?.headers },
  });
  if (!response.ok) throw new ApiError(path, response.status);
  return (await response.json()) as T;
}

export function apiInternalUrl(): string {
  return API;
}
