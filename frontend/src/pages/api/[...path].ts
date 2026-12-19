import type { APIRoute } from 'astro';
import { proxyApi } from '@/lib/api-proxy';

// Every /api/* request from the browser, any method, goes to the backend.
export const ALL: APIRoute = ({ request, url }) => proxyApi(request, url);
