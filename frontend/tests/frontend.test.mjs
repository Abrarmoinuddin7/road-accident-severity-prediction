import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { describe, it } from 'node:test';
import {
  deriveDateFeatures,
  formatDateTime,
  HOSPITAL_DISCLAIMER,
  isWithinPilotBounds,
  MODEL_DISCLAIMER,
  PILOT_BOUNDS,
} from '../src/utils/constants.ts';

const SRC_ROOT = path.resolve(import.meta.dirname, '..', 'src');

describe('OD-08 pilot boundary constants & checks', () => {
  it('locks the exact approved OD-08 Greater Hyderabad rectangle', () => {
    assert.deepEqual(PILOT_BOUNDS, {
      min_latitude: 17.18,
      max_latitude: 17.62,
      min_longitude: 78.22,
      max_longitude: 78.68,
    });
  });

  it('correctly classifies inside, edge, and outside coordinates', () => {
    assert.equal(isWithinPilotBounds(17.4065, 78.4772), true);
    assert.equal(isWithinPilotBounds(17.18, 78.22), true);
    assert.equal(isWithinPilotBounds(17.62, 78.68), true);
    assert.equal(isWithinPilotBounds(17.1799, 78.4772), false);
    assert.equal(isWithinPilotBounds(17.4065, 78.69), false);
    assert.equal(isWithinPilotBounds(51.5074, -0.1278), false);
  });
});

describe('STATS19 date feature derivation', () => {
  it('maps Sunday=1, Monday=2, Saturday=7 and sets is_weekend properly', () => {
    // 2022-01-02 was a Sunday
    assert.deepEqual(deriveDateFeatures('2022-01-02'), {
      month: 1,
      day_of_week: 1,
      is_weekend: 1,
    });
    // 2022-01-03 was a Monday
    assert.deepEqual(deriveDateFeatures('2022-01-03'), {
      month: 1,
      day_of_week: 2,
      is_weekend: 0,
    });
    // 2022-01-08 was a Saturday
    assert.deepEqual(deriveDateFeatures('2022-01-08'), {
      month: 1,
      day_of_week: 7,
      is_weekend: 1,
    });
  });

  it('handles leap day and rejects invalid calendar dates', () => {
    assert.deepEqual(deriveDateFeatures('2024-02-29'), {
      month: 2,
      day_of_week: 5, // Thursday
      is_weekend: 0,
    });
    assert.equal(deriveDateFeatures('2023-02-29'), null);
    assert.equal(deriveDateFeatures('invalid'), null);
    assert.equal(deriveDateFeatures('2022-13-01'), null);
  });
});

describe('Disclaimers & formatting helpers', () => {
  it('preserves mandatory UK STATS19 and hospital disclaimers', () => {
    assert.match(MODEL_DISCLAIMER, /STATS19 2022/i);
    assert.match(MODEL_DISCLAIMER, /NOT validated for India or Hyderabad/i);
    assert.match(HOSPITAL_DISCLAIMER, /Haversine/i);
    assert.match(HOSPITAL_DISCLAIMER, /108/);
    assert.match(HOSPITAL_DISCLAIMER, /112/);
    assert.match(HOSPITAL_DISCLAIMER, /does NOT reflect live bed/i);
  });

  it('formats null, undefined, and invalid timestamps safely', () => {
    assert.equal(formatDateTime(null), '—');
    assert.equal(formatDateTime(undefined), '—');
    assert.equal(formatDateTime('not-a-date'), 'not-a-date');
    assert.notEqual(formatDateTime('2026-05-01T10:30:00Z'), '—');
  });
});

describe('Security & integrity guards in frontend source', () => {
  it('does not include a role field in public registration', () => {
    const regSrc = fs.readFileSync(path.join(SRC_ROOT, 'pages', 'public', 'RegisterPage.tsx'), 'utf8');
    assert.equal(/name=["']role["']/.test(regSrc), false);
    assert.equal(/role\s*:/.test(regSrc), false);
  });

  it('handles 503 MODEL_NOT_READY explicitly in PredictPage', () => {
    const predSrc = fs.readFileSync(path.join(SRC_ROOT, 'pages', 'user', 'PredictPage.tsx'), 'utf8');
    assert.match(predSrc, /MODEL_NOT_READY/);
    assert.match(predSrc, /503/);
    assert.match(predSrc, /mph/i);
  });

  it('does not log tokens or passwords in API/auth modules', () => {
    const apiSrc = fs.readFileSync(path.join(SRC_ROOT, 'services', 'api.ts'), 'utf8');
    const authSrc = fs.readFileSync(path.join(SRC_ROOT, 'context', 'AuthContext.tsx'), 'utf8');
    assert.equal(/console\.(log|info|debug|warn|error)/.test(apiSrc), false);
    assert.equal(/console\.(log|info|debug|warn|error)/.test(authSrc), false);
  });
});
