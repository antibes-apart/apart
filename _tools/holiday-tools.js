import {budget, evidenceCurrent, itinerary} from './model.mjs';

const byId = id => document.getElementById(id);
const {version, tool, locale, copy, costs, routes} = JSON.parse(byId('tool-data').textContent);
const controls = byId('controls');
const status = byId('tool-status');
const output = byId('output');
const result = byId('result');
const fallback = byId('tool-fallback');
const jump = byId('customize-jump');

function element(tag, text) {
  const node = document.createElement(tag);
  node.textContent = text;
  return node;
}

function show(children) {
  output.replaceChildren(...children);
  result.hidden = false;
  status.textContent = '';
  byId('result-title').focus();
}

function discardResult() {
  result.hidden = true;
  output.replaceChildren();
  status.textContent = '';
}

const dayDisplay = new Intl.DateTimeFormat(locale === 'fr' ? 'fr-FR' : 'en-GB', {
  timeZone: 'UTC', dateStyle: 'long'
});

function readyToPlan() {
  const starter = byId('starter');
  if (starter && evidenceCurrent(starter.dataset.reviewUntil, new Date())) return true;
  if (starter) starter.hidden = true;
  if (fallback) fallback.hidden = true;
  if (jump) jump.hidden = true;
  controls.hidden = true;
  discardResult();
  status.textContent = copy.unavailable;
  return false;
}

function plan() {
  if (!readyToPlan()) return;
  const date = byId('first-day');
  date.removeAttribute('aria-invalid');
  date.setAttribute('aria-describedby', 'date-help');
  const errorMessage = byId('first-day-error');
  errorMessage.hidden = true;
  let trip;
  try {
    if (!date.validity.valid) throw new RangeError('first-day');
    trip = itinerary({days: Number(byId('days').value), pace: byId('pace').value,
      party: byId('party').value, firstDay: date.value}, routes);
  } catch (error) {
    if (!(error instanceof RangeError)) throw error;
    discardResult();
    errorMessage.textContent = copy.date_error;
    errorMessage.hidden = false;
    date.setAttribute('aria-invalid', 'true');
    date.setAttribute('aria-describedby', 'date-help first-day-error');
    date.focus();
    return;
  }
  const days = trip.days.map(day => {
    const label = copy.day + ' ' + day.number +
      (day.civilDate ? ' · ' + dayDisplay.format(new Date(day.civilDate + 'T00:00:00Z')) : '');
    const section = element('section', '');
    section.className = 'tool-day';
    section.append(element('h3', label));
    if (day.route) {
      const card = byId(day.route);
      section.append(element('h4', card.querySelector('h3').textContent));
      section.append(...Array.from(card.querySelectorAll('p'), p => p.cloneNode(true)));
    } else {
      section.append(element('p', copy.open_day));
    }
    return section;
  });
  const notes = [element('p', copy.confirm)];
  if (trip.allowBreaks) notes.push(element('p', copy.break));
  if (trip.familyChecks) notes.push(element('p', copy.family));
  show([...days, ...notes]);
}

const euros = new Intl.NumberFormat(locale === 'fr' ? 'fr-FR' : 'en-IE', {
  style: 'currency', currency: 'EUR'
});

function price(cents, missing) {
  return cents === null ? missing : euros.format(cents / 100);
}

function estimate() {
  const amounts = budget(Object.fromEntries(costs.map(key => [key, byId(key).value])));
  const invalid = amounts.invalid ?? [];
  for (const key of costs) {
    const field = byId(key);
    const error = byId(key + '-error');
    const bad = invalid.includes(key);
    field.setAttribute('aria-invalid', String(bad));
    error.textContent = bad ? copy.money_error : '';
    error.hidden = !bad;
  }
  if (invalid.length) {
    discardResult();
    status.textContent = copy.money_status;
    byId(invalid[0]).focus();
    return;
  }
  const list = element('dl', '');
  for (const key of costs) {
    list.append(element('dt', copy.costs[key]), element('dd', price(amounts.costs[key], copy.unknown)));
  }
  list.append(element('dt', copy.subtotal), element('dd', price(amounts.subtotal, copy.unknown)),
    element('dt', copy.total), element('dd', price(amounts.total, copy.total_unknown)));
  show([list]);
}

if (version === 1 && controls && (tool === 'budget' || readyToPlan())) {
  for (const key of costs) {
    const field = byId(key);
    if (field) field.disabled = false;
  }
  controls.hidden = false;
  fallback.hidden = true;
  if (jump) jump.hidden = false;
  byId('calculate').addEventListener('click', tool === 'plan' ? plan : estimate);
  byId('print').addEventListener('click', () => {
    if (tool !== 'plan' || readyToPlan()) window.print();
  });
  document.querySelector('main').addEventListener('input', event => {
    if (!event.target.matches('input, select')) return;
    event.target.removeAttribute('aria-invalid');
    const error = byId(event.target.id + '-error');
    if (error) {
      error.hidden = true;
      error.textContent = '';
    }
    if (event.target.id === 'first-day') event.target.setAttribute('aria-describedby', 'date-help');
    if (!result.hidden) {
      discardResult();
      status.textContent = copy.changed;
    }
  });
  if (tool === 'plan') window.addEventListener('beforeprint', readyToPlan);
  // Browsers may restore form control values when revisiting a page; never persist our own.
  window.addEventListener('pageshow', event => {
    if (event.persisted) discardResult();
    if (tool === 'plan') readyToPlan();
  });
}
