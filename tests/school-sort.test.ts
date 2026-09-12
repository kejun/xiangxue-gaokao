import { describe, it, expect } from 'vitest';
import { compareSchools, type SchoolResult } from '../src/school-sort';
import data from '../public/data/core.json';
import { DataSchema } from '../src/model';
const parsed = DataSchema.parse(data);
const rows: SchoolResult[] = parsed.schools.map(school => ({ school, groups: parsed.groups.filter(g => g.school_id === school.id) }));
describe('Beijing-first ordering with real school data', () => {
  for (const target of [500,550,600]) it(`keeps all Beijing schools before other regions at ${target}`, () => {
    const sorted = [...rows].sort((a,b) => compareSchools(a,b,'beijing',2026,target));
    const count = rows.filter(x => x.school.province === '北京').length;
    expect(count).toBeGreaterThan(60);
    expect(sorted.slice(0,count).every(x => x.school.province === '北京')).toBe(true);
    expect(sorted.slice(count).every(x => x.school.province !== '北京')).toBe(true);
  });
  it('keeps missing cutoffs after scored groups in ascending and descending modes', () => {
    const empty = {...rows[0],groups:[]};
    const scored = rows.find(x=>x.groups.some(g=>g.history.some(h=>h.year===2026&&h.score!==null)))!;
    for (const mode of ['low','high','fit']) expect(compareSchools(empty,scored,mode,2026,560)).toBeGreaterThan(0);
  });
});
