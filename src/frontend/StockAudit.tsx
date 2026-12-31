import { useCallback, useEffect, useState } from "react";
import { ArrowLeft, ChevronLeft, ChevronRight, RefreshCw } from "lucide-react";
import { SessionExpired, stockMovementRequest, stockMovementRequests } from "./api";
import { auditHref } from "./audit";
import type { Product } from "./types";

function useAuditData<T>(load: () => Promise<T>, onSessionExpired: () => void) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState("");
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let current = true;
    setData(null);
    setError("");
    load().then(
      (result) => {
        if (current) setData(result);
      },
      (e: unknown) => {
        if (!current) return;
        if (e instanceof SessionExpired) onSessionExpired();
        else setError(e instanceof Error ? e.message : "Request failed.");
      },
    );
    return () => { current = false; };
  }, [load, onSessionExpired, attempt]);

  return { data, error, retry: () => setAttempt((n) => n + 1) };
}

function AuditDate({ value }: { value: string }) {
  return <time dateTime={value}>{new Date(value).toLocaleString()}</time>;
}

function AuditError({ error, retry }: { error: string; retry: () => void }) {
  return (
    <>
      <div role="alert">{error}</div>
      <button className="outline" onClick={retry}><RefreshCw /> Retry</button>
    </>
  );
}

interface AuditProps {
  page: number;
  onSessionExpired: () => void;
}

export function StockAudit({ page, onSessionExpired }: AuditProps) {
  const load = useCallback(() => stockMovementRequests(page), [page]);
  const { data, error, retry } = useAuditData(load, onSessionExpired);

  return (
    <main className="wrap">
      <a className="audit-link" href="#"><ArrowLeft /> Inventory</a>
      <h1>Stock audit</h1>
      <section>Stock movement requests, newest first</section>
      {error ? <AuditError error={error} retry={retry} /> : !data ? (
        <p role="status">Loading stock movement requests…</p>
      ) : (
        <div className="panel">
          <div className="audit-table-scroll">
            <table className="audit-table">
              <thead>
                <tr>
                  <th scope="col">Request</th>
                  <th scope="col">Reason</th>
                  <th scope="col">Created by</th>
                  <th scope="col">Created at</th>
                </tr>
              </thead>
              <tbody>
                {data.results.map((item) => (
                  <tr key={item.id}>
                    <td><a href={auditHref(page, item.id)}>#{item.id}</a></td>
                    <td>{item.reason}</td>
                    <td>{item.created_by}</td>
                    <td><AuditDate value={item.created_at} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {!data.results.length && <p>No stock movement requests yet.</p>}
          <nav className="audit-pagination row" aria-label="Stock audit pagination">
            <span>Page {page} · {data.count} {data.count === 1 ? "request" : "requests"}</span>
            <div className="audit-page-links">
              {data.previous ? (
                <a className="audit-link outline" href={auditHref(page - 1)}><ChevronLeft /> Previous</a>
              ) : (
                <button className="outline" disabled><ChevronLeft /> Previous</button>
              )}
              {data.next ? (
                <a className="audit-link outline" href={auditHref(page + 1)}>Next <ChevronRight /></a>
              ) : (
                <button className="outline" disabled>Next <ChevronRight /></button>
              )}
            </div>
          </nav>
        </div>
      )}
    </main>
  );
}

export function StockAuditDetails({
  page,
  id,
  products,
  onSessionExpired,
}: AuditProps & { id: number; products: Product[] }) {
  const load = useCallback(() => stockMovementRequest(id), [id]);
  const { data, error, retry } = useAuditData(load, onSessionExpired);

  return (
    <main className="wrap">
      <a className="audit-link" href={auditHref(page)}><ArrowLeft /> Stock audit</a>
      <h1>Stock request #{id}</h1>
      {error ? <AuditError error={error} retry={retry} /> : !data ? (
        <p role="status">Loading stock movement request…</p>
      ) : (
        <>
          <dl className="panel audit-metadata">
            <div><dt>Reason</dt><dd>{data.reason}</dd></div>
            <div><dt>Created by</dt><dd>{data.created_by}</dd></div>
            <div><dt>Created at</dt><dd><AuditDate value={data.created_at} /></dd></div>
          </dl>
          <h2>Stock movements ({data.movements.length})</h2>
          <div className="panel audit-table-scroll">
            <table className="audit-table">
              <thead>
                <tr>
                  <th scope="col">Product</th>
                  <th scope="col">Change</th>
                </tr>
              </thead>
              <tbody>
                {data.movements.map((movement) => {
                  const product = products.find((p) => p.id === movement.product);
                  return (
                    <tr key={movement.id}>
                      <td>{product?.name ?? "Product #" + movement.product}</td>
                      <td className={movement.amount > 0 ? "audit-add" : "audit-remove"}>
                        {movement.amount > 0 ? "+" : ""}{movement.amount}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
            {!data.movements.length && <p>No stock movements for this request.</p>}
          </div>
        </>
      )}
    </main>
  );
}
