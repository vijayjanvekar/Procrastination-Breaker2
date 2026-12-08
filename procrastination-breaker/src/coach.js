import rules from './rules.json';

const numbers = {one:1, two:2, three:3, four:4, five:5, ten:10, fifteen:15, twenty:20, thirty:30, sixty:60};
const duration = new RegExp('\\b(\\d+(?:\\.\\d+)?|' + Object.keys(numbers).join('|') + ')[ -]*(hours?|hrs?|h|minutes?|mins?|m)\\b', 'gi');

function matchRule(group, message) {
  return group.find(([pattern]) => new RegExp(pattern, 'i').test(message))?.[1];
}

function plan(minutes, task) {
  if (minutes < 1) return 'How many minutes can you set aside?';
  if (minutes > 240) return 'Choose a first session of up to four hours. How long can you spend on it?';
  if (minutes < 5) return 'Open your materials for ' + task + ' and mark where to start.';
  const review = Math.min(5, Math.floor(minutes / 5));
  const steps = [review + ' min — Choose one small result.'];
  let remaining = minutes - 2 * review;
  while (remaining > 0) {
    const block = Math.min(25, remaining);
    steps.push(block + ' min — Work on ' + task + ' with distractions off.');
    remaining -= block;
    if (remaining > 1) {
      const pause = Math.min(5, remaining - 1);
      steps.push(pause + ' min — Take a break.');
      remaining -= pause;
    }
  }
  steps.push(review + ' min — Check your work and note the next step.');
  return 'Your ' + minutes + '-minute plan for ' + task + '\n' + steps.join('\n');
}

function reply(message, history) {
  const first = matchRule(rules.first, message);
  if (first) return first;
  const durations = [...message.matchAll(duration)];
  if (durations.length || /shorter/i.test(message)) {
    const prior = history.slice().reverse().find(row => row.role === 'assistant' && /^Your \d+-minute plan for /.test(row.content));
    const previous = prior?.content.match(/^Your (\d+)-minute plan for (.+)/);
    if (!durations.length && !previous) return 'How many minutes should the shorter session last?';
    const total = durations.reduce((sum, [, n, unit]) => sum + (numbers[n.toLowerCase()] ?? Number(n)) * (/^h/i.test(unit) ? 60 : 1), 0);
    const topic = message.match(/(?:study|revise|practice|work on)\s+(.+?)(?:\s+for\s+|[.!?]?$)/i);
    return plan(durations.length ? Math.floor(total) : Math.max(1, Math.floor(previous[1] / 2)), topic?.[1] || previous?.[2] || 'your priority task');
  }
  return matchRule(rules.other, message) || rules.fallback;
}

export async function api(path, body) {
  const [action, id] = path.split('/');
  const key = 'focusmate.chat.' + (id || body.session_id);
  if (action === 'reset') return sessionStorage.removeItem(key);
  const rows = JSON.parse(sessionStorage.getItem(key) || '[]');
  if (action === 'history') return rows;
  if (action === 'feedback') {
    const row = rows.find(item => item.message_id === body.message_id);
    if (row) row.rating = body.rating;
    sessionStorage.setItem(key, JSON.stringify(rows));
    return;
  }
  const message = body.message.trim();
  if (/[\w.+-]+@[\w.-]+\.\w+|\b(?:\+?91[- ]?)?[6-9]\d{9}\b|\b\d[A-Z]{2}\d{2}[A-Z]{2}\d{3}\b|\bsk-[\w-]+/i.test(message)) throw Error('Remove contact details or secrets before sending.');
  const start = performance.now();
  const content = reply(message, rows);
  const row = {role:'assistant', content, message_id:crypto.randomUUID(), latency_ms:Math.round(performance.now() - start)};
  rows.push({role:'user', content:message}, row);
  sessionStorage.setItem(key, JSON.stringify(rows));
  return {...row, reply:content};
}
