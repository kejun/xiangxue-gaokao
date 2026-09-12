import type { Group, School } from './model';
export interface SchoolResult { school: School; groups: Group[] }
export function compareSchools(a: SchoolResult, b: SchoolResult, mode: string, year: number, target: number): number {
  if (mode === 'beijing') {
    const region = Number(b.school.province === '北京') - Number(a.school.province === '北京');
    if (region) return region;
  }
  const minimum = (row: SchoolResult) => {
    const values = row.groups.map(g => g.history.find(h => h.year === year)?.score).filter((v): v is number => v != null);
    return values.length ? Math.min(...values) : null;
  };
  const av = minimum(a), bv = minimum(b);
  if (av === null || bv === null) return av === bv ? a.school.id.localeCompare(b.school.id) : av === null ? 1 : -1;
  const difference = mode === 'low' ? av - bv : mode === 'high' ? bv - av : Math.abs(av - target) - Math.abs(bv - target);
  return difference || a.school.id.localeCompare(b.school.id);
}
