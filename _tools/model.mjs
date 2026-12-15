// Trip dates are local civil labels. UTC arithmetic keeps date-only addition independent of DST.
const DAY_MS = 86_400_000;
const MIN_DAY = '2000-01-01';
const MAX_START = '2099-12-29';

function dayTimestamp(value) {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(value)) return NaN;
  const timestamp = Date.parse(value + 'T00:00:00Z');
  return Number.isFinite(timestamp) && new Date(timestamp).toISOString().slice(0, 10) === value
    ? timestamp : NaN;
}

export function itinerary({days, pace, party, firstDay}, routes) {
  if (!Number.isInteger(days) || days < 1 || days > 3 ||
      !['gentle', 'varied'].includes(pace) || !['general', 'family'].includes(party) ||
      !Array.isArray(routes) || routes.length !== 3) throw new RangeError('preferences');
  const start = firstDay === '' ? null : dayTimestamp(firstDay);
  if (start !== null && (!Number.isFinite(start) || firstDay < MIN_DAY || firstDay > MAX_START)) {
    throw new RangeError('first-day');
  }
  const suggestions = pace === 'varied' ? routes : [routes[0], routes[1], null];
  return {
    days: suggestions.slice(0, days).map((route, offset) => ({
      number: offset + 1,
      civilDate: start === null ? null : new Date(start + offset * DAY_MS).toISOString().slice(0, 10),
      route
    })),
    allowBreaks: pace === 'gentle',
    familyChecks: party === 'family'
  };
}

export function evidenceCurrent(validThrough, now) {
  const parts = new Intl.DateTimeFormat('en-GB', {
    timeZone: 'Europe/Paris', year: 'numeric', month: '2-digit', day: '2-digit'
  }).formatToParts(now);
  const component = type => parts.find(part => part.type === type).value;
  const today = [component('year'), component('month'), component('day')].join('-');
  return Number.isFinite(dayTimestamp(validThrough)) && today <= validThrough;
}

function euroCents(input) {
  const trimmed = input.trim();
  if (!trimmed) return null;
  const parts = /^(\d{1,6})(?:[.,](\d{1,2}))?$/.exec(trimmed);
  if (!parts) throw new RangeError('amount');
  return Number(parts[1]) * 100 + Number((parts[2] ?? '').padEnd(2, '0'));
}

export function budget(inputs) {
  const costs = {}, invalid = [];
  for (const [key, value] of Object.entries(inputs)) {
    try {
      costs[key] = euroCents(value);
    } catch (error) {
      if (!(error instanceof RangeError)) throw error;
      invalid.push(key);
    }
  }
  if (invalid.length) return {invalid};
  const values = Object.values(costs);
  const known = values.filter(value => value !== null);
  const subtotal = known.length ? known.reduce((sum, value) => sum + value, 0) : null;
  return {costs, subtotal, total: known.length === values.length ? subtotal : null};
}
