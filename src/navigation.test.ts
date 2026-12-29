import {describe, expect, it} from 'vitest';
import {pathForSection, sectionForPath} from './navigation';

describe('dashboard navigation', () => {
  it.each([
    ['/', 'map'],
    ['/services', 'services'],
    ['/analytics', 'analytics'],
    ['/security', 'security'],
    ['/security/', 'security'],
  ] as const)('resolves %s to %s', (path, expected) => {
    expect(sectionForPath(path)).toBe(expected);
  });

  it('falls back to the map for unknown paths', () => {
    expect(sectionForPath('/unknown')).toBe('map');
  });

  it.each([
    ['map', '/'],
    ['services', '/services'],
    ['analytics', '/analytics'],
    ['security', '/security'],
  ] as const)('maps section %s to %s', (section, expected) => {
    expect(pathForSection(section)).toBe(expected);
  });
});
