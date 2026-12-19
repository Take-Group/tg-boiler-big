# Skill: New page

## What it does
Adds a page to the admin panel. A file in `src/pages/` is a URL.

## Files involved
- `src/pages/<route>.astro`: the page (`src/pages/users/[id].astro` gives `/users/42`)
- `src/layouts/AdminLayout.astro`: the panel shell every page uses
- `src/components/Sidebar.astro`: menu entries (`items`)

## Flow
1. Create the page. The frontmatter runs on the server for every request: fetch data there.
   ```astro
   ---
   import AdminLayout from '@/layouts/AdminLayout.astro';
   import { apiFetch } from '@/lib/api';

   type User = { id: number; name: string };
   const users = await apiFetch<User[]>('/users');
   ---

   <AdminLayout title="Users">
     <h1 class="text-2xl font-bold tracking-tight">Users</h1>
     <ul>{users.map((user) => <li>{user.name}</li>)}</ul>
   </AdminLayout>
   ```
2. Add the menu entry in `Sidebar.astro`: `{ title: 'Users', href: '/users', icon: Users }`
   (icon from `@lucide/astro`).
3. URL parameters: `const { id } = Astro.params;`. Query string: `Astro.url.searchParams.get('page')`.
4. Not found: `return Astro.redirect('/404')` or `new Response(null, { status: 404 })` in the frontmatter.

## How to extend
- A page with no data (help, about) may add `export const prerender = true` and is built once.
- Interaction in the browser: a React island, see `new-component.md`.
- Never put a page under `src/pages/api/`: that path belongs to the backend.
