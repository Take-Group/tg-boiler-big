// Forwards a browser request for /api/* to the backend. Thanks to it the browser talks to one origin only:
// no CORS, cookies stay first-party, and the backend port is never public.
import { apiInternalUrl } from './api';

// Hop-by-hop headers (RFC 9110) end at this server; the rest, cookies included, reaches the API unchanged.
const HOP = new Set(['connection', 'keep-alive', 'proxy-connection', 'te', 'trailer', 'transfer-encoding', 'upgrade']);

function copyHeaders(from: Headers): Headers {
  const out = new Headers();
  for (const [name, value] of from) {
    if (!HOP.has(name.toLowerCase()) && name.toLowerCase() !== 'set-cookie') out.set(name, value);
  }
  for (const cookie of from.getSetCookie()) out.append('set-cookie', cookie);
  return out;
}

export async function proxyApi(request: Request, url: URL): Promise<Response> {
  const headers = copyHeaders(request.headers);
  headers.set('x-forwarded-host', request.headers.get('host') ?? url.host);
  const hasBody = request.method !== 'GET' && request.method !== 'HEAD';
  try {
    const answer = await fetch(`${apiInternalUrl()}${url.pathname}${url.search}`, {
      method: request.method,
      headers,
      body: hasBody ? request.body : undefined,
      redirect: 'manual',
      // Pass the body as the API encoded it, with its Content-Encoding.
      decompress: false,
      ...(hasBody ? { duplex: 'half' } : {}),
    } as RequestInit);
    return new Response(answer.body, {
      status: answer.status,
      statusText: answer.statusText,
      headers: copyHeaders(answer.headers),
    });
  } catch (error) {
    console.error(`[api-proxy] ${request.method} ${url.pathname}: ${(error as Error).message}`);
    return Response.json({ detail: 'API unavailable' }, { status: 502 });
  }
}
