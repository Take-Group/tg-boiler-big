# Skill: New component

## What it does
Adds a UI piece. Choose the kind first:

| Need | Kind | Where |
|---|---|---|
| markup, no state (card, badge, table) | `.astro` component | `src/components/` |
| small toggle (menu, collapse) | `.astro` with a `<script>` | `src/components/` |
| form with live state, polling, dialog | React island | `src/components/islands/` |

An `.astro` component sends no JavaScript to the browser. An island sends React (~70 KB gzip
on the first island of a page), so use one only for real interaction.

## Example: `.astro` component
```astro
---
// src/components/Badge.astro
interface Props {
  variant?: 'default' | 'muted' | 'danger';
}
const { variant = 'default' } = Astro.props;
const styles = {
  default: 'bg-primary text-primary-foreground',
  muted: 'bg-muted text-muted-foreground',
  danger: 'bg-destructive text-white',
};
---

<span class:list={['inline-flex rounded-md px-2 py-0.5 text-xs font-semibold', styles[variant]]}><slot /></span>
```

## Example: React island
```tsx
// src/components/islands/Counter.tsx
import { useState } from 'react';

export default function Counter({ start }: { start: number }) {
  const [count, setCount] = useState(start);
  return <button onClick={() => setCount(count + 1)} className="rounded-md bg-primary px-3 py-1">{count}</button>;
}
```
Used in a page: `<Counter client:load start={1} />`. Props must be serializable (no functions).
`client:visible` loads the island when it scrolls into view.

## Rules
- Colours only through theme tokens (`bg-primary`, `text-muted-foreground`, `border-border`), see `src/styles/global.css`.
- Props interface always explicitly typed, no `any`.
- Past ~200 lines, split into smaller components.
