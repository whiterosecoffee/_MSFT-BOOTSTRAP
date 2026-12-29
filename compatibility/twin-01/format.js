// Parse the ordered instructions and suggestions in the upstream rental example.
// Text is assigned to DOM text nodes. Response data never becomes executable markup.
export function format(reply, rules) {
  const [open, close] = rules.questionMarkers;
  const [answer, ...suggestions] = reply.text.split(open);
  const lines = rules.list === 'ordered' ? answer.split(/^\d+\./m) : [answer];
  const citations = [];
  reply.text = lines.shift();
  reply.questions = suggestions.map(item => item.split(close)[0].trim()).filter(Boolean);
  reply.steps = lines.map(line => {
    const parts = [];
    const tokens = rules.citation === 'brackets' ? line.split(/\[([^\]]+)\]/g) : [line];
    for (const [i, value] of tokens.entries()) {
      if (i % 2 === 0) {
        parts.push({ text: value });
      } else {
        if (!citations.includes(value)) citations.push(value);
        parts.push({ ref: citations.indexOf(value) + 1 });
      }
    }
    return parts;
  });
  reply.citations = citations;
}

export function serialize(entry, separator) {
  const lines = (entry.steps || []).map((parts, index) =>
    (index + 1) + '.' + parts.map(part => part.text ?? '').join(''));
  return entry.text + separator + lines.join('\n');
}
