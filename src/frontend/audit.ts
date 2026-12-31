export interface AuditRoute {
  page: number;
  id: number | null;
}

function positiveInteger(value: string | null): number | null {
  if (!value || !/^\d+$/.test(value)) return null;
  const number = Number(value);
  return Number.isSafeInteger(number) && number > 0 ? number : null;
}

export function auditRoute(hash: string): AuditRoute | null {
  const [path, query] = hash.split("?");
  const match = /^#\/audit(?:\/(\d+))?$/.exec(path);
  if (!match) return null;
  const id = match[1] ? positiveInteger(match[1]) : null;
  if (match[1] && id === null) return null;
  return { page: positiveInteger(new URLSearchParams(query).get("page")) ?? 1, id };
}

export function auditHref(page: number, id?: number): string {
  return "#/audit" + (id === undefined ? "" : "/" + id) +
    (page === 1 ? "" : "?page=" + page);
}
