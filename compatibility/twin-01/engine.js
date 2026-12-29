// Independent reconstruction of the streaming client surface defined in model.json.
import { format, serialize } from './format.js';
export function assemble(operations) {
  const { intake, history, request, stream, failure, reset } = operations;
  const [user, assistant] = history.roles;
  let thread = [];
  let prompts = true;
  let busy = false;

  function envelope(question) {
    const previous = thread.map(entry => ({ role: entry.role, content: serialize(entry, history.priorSuffix) }));
    return {
      messages: [...previous, { role: user, content: question }],
      context: request.context,
      stream: request.stream,
    };
  }

  function receive(line, reply) {
    const packet = JSON.parse(line);
    const part = packet.choices?.[stream.choice];
    const status = packet.error ? packet.statusCode || 500 :
      part?.finish_reason === stream.blockedReason ? 400 : null;
    if (status) {
      reply.error = failure.messages[status] || failure.messages.default;
      return;
    }
    reply.text += part.delta.content ?? '';
  }

  async function send(question, transport, draw) {
    if (busy) return;
    prompts = false;
    if (question === '' && intake.empty === 'skip-request') return draw();
    const payload = envelope(question);
    const reply = { role: assistant, text: '', error: '' };
    busy = true;
    thread.push({ role: user, text: question }, reply);
    draw();
    try {
      const response = await transport(request, payload);
      const text = response.body.pipeThrough(new TextDecoderStream());
      let pending = '';
      for await (const chunk of text) {
        const lines = (pending + chunk).split('\n');
        pending = lines.pop();
        for (const line of lines) {
          if (!line.trim()) continue;
          receive(line, reply);
          draw();
          if (reply.error) return;
        }
      }
      if (pending.trim()) receive(pending, reply);
    } catch {
      reply.error = failure.messages.default;
    } finally {
      format(reply, operations.format);
      busy = false;
      draw();
    }
  }

  function clear() {
    if (busy) return;
    if (reset.clearThread) thread = [];
    prompts = reset.restorePrompts;
  }

  return { send, clear, state: () => ({ thread, busy, prompts: prompts ? intake.prompts : [] }) };
}
