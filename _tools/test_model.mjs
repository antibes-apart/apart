import assert from 'node:assert/strict';
import {test} from 'node:test';
import {budget, evidenceCurrent, itinerary} from './model.mjs';

const routes = ['old-town-gravette', 'ponteil-salis', 'cannes-waterfront'];
const prefs = {days: 3, pace: 'varied', party: 'family', firstDay: ''};

test('different preferences choose grounded stops or leave an open day', () => {
  const relaxed = itinerary({...prefs, pace: 'gentle', party: 'general'}, routes);
  assert.deepEqual(relaxed.days.map(day => day.route), [routes[0], routes[1], null]);
  assert.ok(relaxed.allowBreaks);
  assert.ok(!relaxed.familyChecks);
  const regional = itinerary(prefs, routes);
  assert.deepEqual(regional.days.map(day => day.route), routes);
  assert.ok(regional.familyChecks);
  assert.ok(regional.days.every(day => day.civilDate === null));
  assert.equal(itinerary({...prefs, days: 1}, routes).days.length, 1);
});

test('civil dates survive leap, summer-time, month and year boundaries', () => {
  for (const [firstDay, lastDay] of [
    ['2028-02-28', '2028-03-01'], ['2027-03-27', '2027-03-29'],
    ['2026-12-31', '2027-01-02'], ['2099-12-29', '2099-12-31']
  ]) {
    const trip = itinerary({...prefs, firstDay}, routes);
    assert.equal(trip.days[0].civilDate, firstDay);
    assert.equal(trip.days[2].civilDate, lastDay);
  }
  for (const firstDay of ['2027-02-29', '2099-12-30', '03/01/2027', '2027-03-01T00:00Z']) {
    assert.throws(() => itinerary({...prefs, firstDay}, routes), RangeError);
  }
  assert.throws(() => itinerary({...prefs, days: 4}, routes), RangeError);
});

test('review window ends at local midnight in Antibes', () => {
  assert.equal(evidenceCurrent('2027-04-13', new Date('2027-04-13T21:59:59Z')), true);
  assert.equal(evidenceCurrent('2027-04-13', new Date('2027-04-13T22:00:00Z')), false);
});

test('euros use integer cents and distinguish zero from unknown', () => {
  assert.deepEqual(budget({lodging: '', transport: '  ', activities: ''}),
    {costs: {lodging: null, transport: null, activities: null}, subtotal: null, total: null});
  assert.deepEqual(budget({lodging: '', transport: '0', activities: '12,35'}),
    {costs: {lodging: null, transport: 0, activities: 1235}, subtotal: 1235, total: null});
  assert.deepEqual(budget({lodging: '0.10', transport: '0,20', activities: '0'}),
    {costs: {lodging: 10, transport: 20, activities: 0}, subtotal: 30, total: 30});
  assert.deepEqual(budget({lodging: '0'}), {costs: {lodging: 0}, subtotal: 0, total: 0});
});

test('rejects negative, fractional-cent and ambiguous formatted costs', () => {
  const costs = {lodging: '-1', transport: '1,000', activities: '1e3', meals: '1 000', extras: '1000000'};
  assert.deepEqual(budget(costs).invalid, Object.keys(costs));
});
