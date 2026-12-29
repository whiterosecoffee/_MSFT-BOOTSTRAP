import { assemble } from './engine.js';
const { operations } = await (await fetch('model.json')).json();
const client = assemble(operations);
const pick = selector => document.querySelector(selector);
const input = pick('input');
const reset = pick('#reset');

function node(tag, content) {
  const element = document.createElement(tag);
  element.textContent = content;
  return element;
}

function draw() {
  const { thread, busy, prompts } = client.state();
  input.disabled = busy;
  reset.disabled = busy;
  reset.hidden = prompts.length > 0;
  pick('form button').disabled = busy;
  pick('#choices').replaceChildren(...prompts.map(text => {
    const button = node('button', text);
    button.dataset.testid = 'default-question';
    button.onclick = () => { input.value = text; input.focus(); };
    return button;
  }));
  pick('#thread').replaceChildren(...thread.map(entry => {
    const card = node('article', '');
    card.className = entry.role;
    const message = node('p', entry.text);
    const label = entry.role === 'user' ? 'You' : 'Assistant';
    card.append(node('strong', label), message);
    if (entry.steps?.length) {
      const steps = node('ol', '');
      for (const parts of entry.steps) {
        const li = node('li', '');
        for (const part of parts) li.append(part.ref ? node('sup', String(part.ref)) : part.text);
        steps.append(li);
      }
      card.append(steps);
    }
    for (const [index, name] of (entry.citations || []).entries()) {
      const source = node('p', (index + 1) + '. ' + name);
      source.dataset.testid = 'citation';
      card.append(source);
    }
    for (const text of entry.questions || []) {
      const button = node('button', text);
      button.dataset.testid = 'followUpQuestion';
      button.onclick = () => { input.value = text; input.focus(); };
      card.append(button);
    }
    if (entry.error) {
      const error = node('p', entry.error);
      error.className = 'error';
      card.append(error);
    }
    return card;
  }));
}

function transport(request, body) {
  return fetch('/fixture/' + request.resource, {
    method: request.method, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body)
  });
}

reset.onclick = () => { client.clear(); draw(); };
pick('form').onsubmit = async event => {
  event.preventDefault();
  await client.send(input.value, transport, draw);
  input.value = '';
  input.focus();
};
draw();
