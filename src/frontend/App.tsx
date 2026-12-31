import { useCallback, useEffect, useState } from "react";
import { LogOut } from "lucide-react";
import { inventory, logout, SessionExpired } from "./api";
import type { Action, Product, EditorState } from "./types";
import { Brand } from "./Brand";
import { Login, loginPending } from "./Login";
import { Inventory, initialFilters } from "./Inventory";
import { Editor } from "./Editor";
import Delivery from "./Delivery";
import { StockAudit, StockAuditDetails } from "./StockAudit";
import { auditRoute } from "./audit";

export function App() {
  const [filters, setFilters] = useState(initialFilters);
  const [receiving, setReceiving] = useState(false);
  const [route, setRoute] = useState(() => auditRoute(window.location.hash));
  const [notice, setNotice] = useState("");
  const [items, setItems] = useState<Product[] | null>(null);
  const [busy, setBusy] = useState(true);
  const [error, setError] = useState("");
  const [editor, setEditor] = useState<EditorState | null>(null);
  const alert = error && <div role="alert">{error}</div>;

  const reset = useCallback(() => {
    setReceiving(false);
    setItems(null);
    setFilters(initialFilters);
    setEditor(null);
    setRoute(null);
    if (auditRoute(window.location.hash)) {
      window.history.replaceState(null, "", window.location.pathname + window.location.search);
    }
  }, []);

  const auditSessionExpired = useCallback(() => {
    reset();
    setError("Please sign in again.");
  }, [reset]);

  useEffect(() => {
    function handleHashChange() {
      const next = auditRoute(window.location.hash);
      setRoute(next);
      if (next) {
        setReceiving(false);
        setEditor(null);
        setNotice("");
        setError("");
      }
    }
    window.addEventListener("hashchange", handleHashChange);
    return () => window.removeEventListener("hashchange", handleHashChange);
  }, []);

  async function run(action?: Action | null, initial = false) {
    setNotice("");
    setBusy(true);
    setError("");
    let saved = false;
    try {
      if (action) await action();
      if (action === logout) return reset();
      saved = Boolean(editor || receiving);
      if (receiving) {
        setReceiving(false);
        setNotice("Stock changes saved.");
      }
      setEditor(null);
      if (saved) setFilters(initialFilters);
      setItems(await inventory());
    } catch (e) {
      if (e instanceof SessionExpired) {
        reset();
        if (initial) return;
      }
      setError(
        (saved ? "Saved. Refresh to see updated stock. " : "") +
          (e instanceof Error ? e.message : "Request failed."),
      );
    } finally {
      setBusy(false);
    }
  }

  useEffect(() => {
    if (sessionStorage.getItem(loginPending)) setBusy(false);
    else run(null, true);
  }, []);

  if (!items) return <Login busy={busy} run={run} error={alert} />;
  return (
    <>
      <header>
        <div className="row wrap">
          <Brand />
          <button className="plain" disabled={busy} onClick={() => run(logout)}>
            <LogOut />
            Sign out
          </button>
        </div>
      </header>
      {route && alert}
      {route ? (
        route.id === null ? (
          <StockAudit
            key={route.page}
            page={route.page}
            onSessionExpired={auditSessionExpired}
          />
        ) : (
          <StockAuditDetails
            key={route.id}
            id={route.id}
            page={route.page}
            products={items}
            onSessionExpired={auditSessionExpired}
          />
        )
      ) : receiving ? (
        <Delivery
          products={items.filter((p) => p.is_active)}
          busy={busy}
          run={run}
          error={alert}
          cancel={() => {
            setReceiving(false);
            setError("");
          }}
        />
      ) : (
        <Inventory
          filters={filters}
          setFilters={setFilters}
          items={items}
          busy={busy}
          notice={notice}
          error={!editor && alert}
          openAudit={() => {
            window.location.hash = "/audit";
          }}
          openDelivery={() => {
            setReceiving(true);
            setError("");
            setNotice("");
          }}
          openEditor={setEditor}
          refresh={() => run()}
        />
      )}
      {editor && (
        <Editor
          {...editor}
          busy={busy}
          run={run}
          error={alert}
          close={() => {
            setEditor(null);
            setError("");
          }}
        />
      )}
    </>
  );
}
