// React island: queues the example background job through /api and polls its state. Delete it together
// with backend/app/api/example.py. Use an island only where a page needs interaction in the browser.
import { useState } from 'react';

type JobState = { status: string; last_greeting: string | null };

const FINAL = new Set(['succeeded', 'failed', 'cancelled', 'aborted']);

async function readState(jobId: number): Promise<JobState> {
  const response = await fetch(`/api/example/jobs/${jobId}`);
  if (!response.ok) throw new Error(`API answered ${response.status}`);
  return (await response.json()) as JobState;
}

export default function ExampleJob() {
  const [name, setName] = useState('World');
  const [state, setState] = useState<JobState | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function run(event: React.SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setState(null);
    try {
      const response = await fetch('/api/example/jobs', {
        method: 'POST',
        headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ name }),
      });
      if (!response.ok) throw new Error(`API answered ${response.status}`);
      const { job_id } = (await response.json()) as { job_id: number };
      for (let attempt = 0; attempt < 20; attempt++) {
        const current = await readState(job_id);
        setState(current);
        if (FINAL.has(current.status)) return;
        await new Promise((resolve) => setTimeout(resolve, 500));
      }
    } catch (caught) {
      setError((caught as Error).message);
    }
  }

  return (
    <form onSubmit={run} className="flex flex-col gap-3 rounded-lg border bg-card p-4">
      <p className="text-sm text-muted-foreground">Background job in the Postgres queue</p>
      <div className="flex gap-2">
        <input
          value={name}
          onChange={(event) => setName(event.target.value)}
          className="h-9 flex-1 rounded-md border border-input bg-transparent px-3 text-sm"
        />
        <button type="submit" className="h-9 rounded-md bg-primary px-4 text-sm font-medium text-primary-foreground">
          Run job
        </button>
      </div>
      {state && (
        <p className="text-sm">
          Status: <strong>{state.status}</strong>
          {state.last_greeting && <> · {state.last_greeting}</>}
        </p>
      )}
      {error && <p className="text-sm text-destructive">{error}</p>}
    </form>
  );
}
