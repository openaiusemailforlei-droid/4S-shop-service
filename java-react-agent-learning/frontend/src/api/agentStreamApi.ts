export interface AgentStreamResult {
  conversationId: string;
  answer: string;
  executionTrace: string[];
}

type TokenHandler = (token: string) => void;
type DoneHandler = (result: AgentStreamResult) => void;
type ErrorHandler = (message: string) => void;

/** Reads a POST-based Server-Sent Event stream and dispatches named application events. */
export async function streamAgentChat(
  conversationId: string | undefined,
  message: string,
  onToken: TokenHandler,
  onDone: DoneHandler,
  onError: ErrorHandler,
  signal?: AbortSignal,
): Promise<void> {
  const response = await fetch('/api/agent/chat/stream', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'Accept': 'text/event-stream' },
    body: JSON.stringify({ conversationId, message }),
    signal,
  });

  if (!response.ok) {
    let detail = 'Agent stream request failed';
    try {
      const problem = await response.json() as { detail?: string; message?: string };
      detail = problem.detail ?? problem.message ?? detail;
    } catch {
      // Keep the generic error when the server did not return JSON.
    }
    throw new Error(detail);
  }
  if (!response.body) {
    throw new Error('This browser does not support streaming responses.');
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = '';
  let completed = false;

  function dispatch(frame: string) {
    let eventName = 'message';
    const dataLines: string[] = [];
    for (const line of frame.split('\n')) {
      if (line.startsWith('event:')) eventName = line.slice(6).trim();
      if (line.startsWith('data:')) dataLines.push(line.slice(5).replace(/^ /, ''));
    }
    const data = dataLines.join('\n');
    if (eventName === 'token') {
      onToken(data);
    } else if (eventName === 'done') {
      onDone(JSON.parse(data) as AgentStreamResult);
      completed = true;
    } else if (eventName === 'error') {
      completed = true;
      let messageText = data;
      try {
        const errorData = JSON.parse(data) as { message?: string };
        messageText = errorData.message ?? data;
      } catch {
        // The event can also carry a plain-text error.
      }
      onError(messageText);
    }
  }

  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true }).replace(/\r\n/g, '\n');
    let boundary = buffer.indexOf('\n\n');
    while (boundary >= 0) {
      const frame = buffer.slice(0, boundary);
      buffer = buffer.slice(boundary + 2);
      if (frame.trim()) dispatch(frame);
      boundary = buffer.indexOf('\n\n');
    }
  }
  buffer += decoder.decode();
  if (buffer.trim()) dispatch(buffer);
  if (!completed) {
    throw new Error('Agent stream ended before the completion event was received.');
  }
}
