export const sectionPaths = {
  map: '/',
  services: '/services',
  analytics: '/analytics',
  security: '/security',
} as const;

export type DashboardSection = keyof typeof sectionPaths;

export function sectionForPath(pathname: string): DashboardSection {
  const normalizedPath = pathname === '/' ? '/' : pathname.replace(/\/+$/, '');
  const entry = Object.entries(sectionPaths).find(([, path]) => path === normalizedPath);
  return (entry?.[0] as DashboardSection | undefined) ?? 'map';
}

export function pathForSection(section: DashboardSection): string {
  return sectionPaths[section];
}
