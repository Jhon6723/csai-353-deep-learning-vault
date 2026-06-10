const BASE_URL = '/api/v1';
const HEALTH_URL = '/health'; // Health endpoint via proxy to backend

export async function checkHealth(): Promise<boolean> {
  try {
    const res = await fetch(HEALTH_URL, { method: 'GET', signal: AbortSignal.timeout(3000) });
    return res.ok;
  } catch {
    return false;
  }
}

export interface SessionData {
  session_id: string;
  title: string;
  created_at: string;
  updated_at: string;
}

export interface MessageData {
  session_id: string;
  query: string;
  answer: string;
  query_type: string;
  game_mode: string;
  created_at: string;
}

export async function createSession(): Promise<SessionData> {
  const res = await fetch(`${BASE_URL}/sessions`, { method: 'POST' });
  if (!res.ok) throw new Error('Failed to create session');
  return res.json();
}

export async function getSessions(): Promise<SessionData[]> {
  const res = await fetch(`${BASE_URL}/sessions`);
  if (!res.ok) throw new Error('Failed to fetch sessions');
  return res.json();
}

export async function getSessionMessages(sessionId: string): Promise<MessageData[]> {
  const res = await fetch(`${BASE_URL}/sessions/${sessionId}/messages`);
  if (!res.ok) throw new Error('Failed to fetch messages');
  return res.json();
}

export async function deleteSession(sessionId: string): Promise<void> {
  const res = await fetch(`${BASE_URL}/sessions/${sessionId}`, { method: 'DELETE' });
  if (!res.ok) throw new Error('Failed to delete session');
}

export function streamQuery(
  query: string,
  sessionId: string | undefined,
  temperature: number,
  systemPrompt: string,
  onToken: (token: string) => void,
  onEnd: () => void,
  onError: (err: string) => void
): () => void {
  const controller = new AbortController();

  (async () => {
    try {
      const body: Record<string, unknown> = { query, temperature };
      if (sessionId) body.session_id = sessionId;
      if (systemPrompt.trim()) body.system_prompt = systemPrompt;

      const res = await fetch(`${BASE_URL}/query/stream`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
        signal: controller.signal,
      });

      if (!res.ok) {
        const data = await res.json().catch(() => ({}));
        onError(data.detail || 'Request failed');
        return;
      }

      const reader = res.body!.getReader();
      const decoder = new TextDecoder();
      let buffer = '';
      let currentEvent: string | null = null;
      let endCalled = false;

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n');
        buffer = lines.pop() ?? '';

        for (const line of lines) {
          if (line === '') {
            // blank line = end of SSE block, reset event
            currentEvent = null;
            continue;
          }
          if (line.startsWith('event:')) {
            currentEvent = line.slice(6).trim();
            continue;
          }
          if (line.startsWith('data:')) {
            const raw = line.slice(5).trim();
            try {
              const json = JSON.parse(raw);
              if (currentEvent === 'token') {
                const token = json.text ?? json.content ?? '';
                if (token) onToken(token);
              } else if (currentEvent === 'end') {
                if (!endCalled) { endCalled = true; onEnd(); }
              } else if (currentEvent === 'error') {
                onError(json.message ?? json.content ?? 'Unknown error');
              }
            } catch {
              // ignore malformed lines
            }
          }
        }
      }
      if (!endCalled) onEnd();
    } catch (err: unknown) {
      if ((err as Error).name !== 'AbortError') {
        onError((err as Error).message || 'Unknown error');
      }
    }
  })();

  return () => controller.abort();
}

// Vision API - General screenshot analysis with streaming
export function streamAnalyzeImage(
  file: File,
  sessionId: string | undefined,
  temperature: number,
  systemPrompt: string,
  question: string | undefined,
  onToken: (token: string) => void,
  onEnd: () => void,
  onError: (err: string) => void
): () => void {
  const controller = new AbortController();

  (async () => {
    try {
      const formData = new FormData();
      formData.append('file', file);
      if (sessionId) formData.append('session_id', sessionId);
      if (question?.trim()) formData.append('question', question.trim());
      formData.append('temperature', temperature.toString());
      if (systemPrompt.trim()) formData.append('system_prompt', systemPrompt);

      const res = await fetch(`${BASE_URL}/analyze/stream`, {
        method: 'POST',
        body: formData,
        signal: controller.signal,
      });

      if (!res.ok) {
        const data = await res.json().catch(() => ({}));
        onError(data.detail || 'Image analysis failed');
        return;
      }

      const reader = res.body!.getReader();
      const decoder = new TextDecoder();
      let buffer = '';
      let currentEvent: string | null = null;
      let endCalled = false;

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n');
        buffer = lines.pop() ?? '';

        for (const line of lines) {
          if (line === '') {
            currentEvent = null;
            continue;
          }
          if (line.startsWith('event:')) {
            currentEvent = line.slice(6).trim();
            continue;
          }
          if (line.startsWith('data:')) {
            const raw = line.slice(5).trim();
            try {
              const json = JSON.parse(raw);
              if (currentEvent === 'token') {
                const token = json.text ?? '';
                if (token) onToken(token);
              } else if (currentEvent === 'end') {
                if (!endCalled) { endCalled = true; onEnd(); }
              } else if (currentEvent === 'error') {
                onError(json.message ?? 'Unknown error');
              }
            } catch {
              // ignore malformed lines
            }
          }
        }
      }
      if (!endCalled) onEnd();
    } catch (err: unknown) {
      if ((err as Error).name !== 'AbortError') {
        onError((err as Error).message || 'Unknown error');
      }
    }
  })();

  return () => controller.abort();
}

// Vision API - Build analysis with streaming (extracts items + market prices)
export function streamAnalyzeBuild(
  file: File,
  sessionId: string | undefined,
  temperature: number,
  systemPrompt: string,
  question: string | undefined,
  onToken: (token: string) => void,
  onEnd: () => void,
  onError: (err: string) => void
): () => void {
  const controller = new AbortController();

  (async () => {
    try {
      const formData = new FormData();
      formData.append('file', file);
      if (sessionId) formData.append('session_id', sessionId);
      if (question?.trim()) formData.append('question', question.trim());
      formData.append('temperature', temperature.toString());
      if (systemPrompt.trim()) formData.append('system_prompt', systemPrompt);

      const res = await fetch(`${BASE_URL}/analyze/build/stream`, {
        method: 'POST',
        body: formData,
        signal: controller.signal,
      });

      if (!res.ok) {
        const data = await res.json().catch(() => ({}));
        onError(data.detail || 'Build analysis failed');
        return;
      }

      const reader = res.body!.getReader();
      const decoder = new TextDecoder();
      let buffer = '';
      let currentEvent: string | null = null;
      let endCalled = false;

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n');
        buffer = lines.pop() ?? '';

        for (const line of lines) {
          if (line === '') {
            currentEvent = null;
            continue;
          }
          if (line.startsWith('event:')) {
            currentEvent = line.slice(6).trim();
            continue;
          }
          if (line.startsWith('data:')) {
            const raw = line.slice(5).trim();
            try {
              const json = JSON.parse(raw);
              if (currentEvent === 'token') {
                const token = json.text ?? '';
                if (token) onToken(token);
              } else if (currentEvent === 'end') {
                if (!endCalled) { endCalled = true; onEnd(); }
              } else if (currentEvent === 'error') {
                onError(json.message ?? 'Unknown error');
              }
            } catch {
              // ignore malformed lines
            }
          }
        }
      }
      if (!endCalled) onEnd();
    } catch (err: unknown) {
      if ((err as Error).name !== 'AbortError') {
        onError((err as Error).message || 'Unknown error');
      }
    }
  })();

  return () => controller.abort();
}
