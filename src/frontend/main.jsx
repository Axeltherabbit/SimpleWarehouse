import React, { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  Truck,
  Boxes,
  Box,
  Plus,
  Minus,
  Pencil,
  LogOut,
  Search,
  X,
  RefreshCw,
} from "lucide-react";
import {
  inventory,
  login,
  logout,
  request,
  movement,
  SessionExpired,
} from "./api";
import Delivery from "./Delivery";
import "./style.css";

const brand = (
  <strong className="brand">
    <Boxes />
    SimpleWarehouse
  </strong>
);

function Editor({ product, direction, close, run, busy, error }) {
  const dialog = useRef(null);
  const [quantity, setQuantity] = useState("1");
  useEffect(() => {
    dialog.current.showModal();
  }, []);
  const title = direction
    ? direction > 0
      ? "Add stock"
      : "Remove stock"
    : product
      ? "Edit product"
      : "New product";

  function submit(event) {
    event.preventDefault();
    const fields = Object.fromEntries(new FormData(event.currentTarget));
    if (direction) {
      run(() =>
        request(
          "/api/stocks/",
          "POST",
          movement(product.id, quantity, direction, fields.reason),
        ),
      );
    } else if (product) {
      run(() =>
        request("/api/products/" + product.id + "/", "PATCH", {
          ...fields,
          is_active: Boolean(fields.is_active),
        }),
      );
    } else {
      run(() =>
        request("/api/products/", "POST", {
          ...fields,
          name: fields.name.trim(),
        }),
      );
    }
  }

  return (
    <dialog
      ref={dialog}
      aria-labelledby="title"
      onCancel={(e) => {
        e.preventDefault();
        if (!busy) close();
      }}
    >
      <form onSubmit={submit}>
        <div className="row">
          <h2 id="title">{title}</h2>
          <button
            className="plain"
            type="button"
            aria-label="Close"
            disabled={busy}
            onClick={close}
          >
            <X />
          </button>
        </div>
        {direction ? (
          <>
            <strong>{product.name}</strong>
            <label>
              Quantity
              <input
                autoFocus
                type="number"
                required
                min="1"
                max={
                  direction < 0
                    ? product.quantity
                    : 2147483647 - product.quantity
                }
                value={quantity}
                onChange={(e) => setQuantity(e.target.value)}
              />
            </label>
            <label>
              Reason
              <input
                name="reason"
                required
                pattern=".*\S.*"
                maxLength="50"
                placeholder={
                  direction > 0 ? "e.g. Delivery" : "e.g. Damaged goods"
                }
              />
            </label>
          </>
        ) : (
          <>
            <label>
              Product name
              <input
                name="name"
                disabled={!!product}
                defaultValue={product?.name}
                required
                pattern=".*\S.*"
                maxLength="255"
              />
            </label>
            <div className="row">
              <label>
                Net price (€)
                <input
                  name="price"
                  type="number"
                  required
                  min="0"
                  max="99999999.99"
                  step=".01"
                  defaultValue={product?.price}
                />
              </label>
              <label>
                VAT (%)
                <input
                  name="vat"
                  type="number"
                  required
                  min="0"
                  max="999.99"
                  step=".01"
                  defaultValue={product?.vat}
                />
              </label>
            </div>
            {product && (
              <label className="check">
                <input
                  type="checkbox"
                  name="is_active"
                  defaultChecked={product.is_active}
                />
                Active product
              </label>
            )}
          </>
        )}
        {error}
        <button disabled={busy}>
          {busy ? "Saving…" : direction ? title : "Save product"}
        </button>
      </form>
    </dialog>
  );
}

// A failed login must not silently restore a different session from a DRF tab.
// This flag only suppresses automatic loading. Django still authenticates every request.
const loginPending = "warehouse.loginPending";

async function signIn(data) {
  sessionStorage.setItem(loginPending, "1");
  await login(data);
  sessionStorage.removeItem(loginPending);
}

function App() {
  const [receiving, setReceiving] = useState(false);
  const [notice, setNotice] = useState("");
  const [items, setItems] = useState(null);
  const [busy, setBusy] = useState(true);
  const [error, setError] = useState("");
  const [editor, setEditor] = useState(null);
  const [query, setQuery] = useState("");
  const [filter, setFilter] = useState("All");
  const alert = error && <div role="alert">{error}</div>;

  function reset() {
    setReceiving(false);
    setItems(null);
    setEditor(null);
    setFilter("All");
    setQuery("");
  }

  async function run(action, initial = false) {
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
      if (saved) {
        setQuery("");
        setFilter("All");
      }
      setItems(await inventory());
    } catch (e) {
      if (e instanceof SessionExpired) {
        reset();
        if (initial) return;
      }
      setError(
        (saved ? "Saved. Refresh to see updated stock. " : "") + e.message,
      );
    } finally {
      setBusy(false);
    }
  }

  useEffect(() => {
    if (sessionStorage.getItem(loginPending)) setBusy(false);
    else run(null, true);
  }, []);

  if (!items)
    return (
      <main className="login">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            const data = new FormData(e.currentTarget);
            run(() => signIn(data));
          }}
        >
          {brand}
          <h1>Sign in</h1>
          <label>
            Username
            <input name="username" required autoComplete="username" />
          </label>
          <label>
            Password
            <input
              name="password"
              type="password"
              required
              autoComplete="current-password"
            />
          </label>
          {alert}
          <button disabled={busy}>{busy ? "Connecting…" : "Sign in"}</button>
        </form>
      </main>
    );

  const active = items.filter((p) => p.is_active);
  const visible = items.filter(
    (p) =>
      p.name.toLowerCase().includes(query.trim().toLowerCase()) &&
      (filter === "All" ||
        (filter === "Inactive" ? !p.is_active : p.is_active)),
  );

  return (
    <>
      <header>
        <div className="row wrap">
          {brand}
          <button className="plain" disabled={busy} onClick={() => run(logout)}>
            <LogOut />
            Sign out
          </button>
        </div>
      </header>
      {receiving ? (
        <Delivery
          products={active}
          busy={busy}
          run={run}
          error={alert}
          cancel={() => {
            setReceiving(false);
            setError("");
          }}
        />
      ) : (
        <main className="wrap">
          <div className="row inventory-title">
            <h1 style={{ marginRight: "auto" }}>Inventory</h1>
            <button
              className="outline"
              disabled={busy}
              onClick={() => {
                setReceiving(true);
                setError("");
                setNotice("");
              }}
            >
              <Truck />
              Receive delivery
            </button>
            <button disabled={busy} onClick={() => setEditor({})}>
              <Plus />
              New product
            </button>
          </div>
          <section>
            <Box /> {active.length} active products
          </section>
          {notice && <section role="status">{notice}</section>}
          {!editor && alert}
          <div className="panel">
            <div className="tools">
              <label>
                <Search />
                <input
                  type="search"
                  aria-label="Search products"
                  placeholder="Search products"
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                />
              </label>
              <select
                aria-label="Product filter"
                value={filter}
                onChange={(e) => setFilter(e.target.value)}
              >
                {["All", "Active", "Inactive"].map((f) => (
                  <option key={f}>{f}</option>
                ))}
              </select>
              <button
                className="outline"
                aria-label="Refresh"
                disabled={busy}
                onClick={() => run()}
              >
                <RefreshCw />
              </button>
            </div>
            <div className="grid heading">
              <span>Product</span>
              <span>Net price</span>
              <span>VAT</span>
              <span>Gross price</span>
              <span>On hand</span>
              <span>Actions</span>
            </div>
            {visible.map((p) => (
              <div className="grid" key={p.id}>
                <strong>
                  {p.name}
                  {!p.is_active && <small>Inactive</small>}
                </strong>
                <span>
                  <i>Net </i>€{p.price}
                </span>
                <span>
                  {Number(p.vat)}%<i> VAT</i>
                </span>
                <span className="gross">
                  <i>Gross </i>€{p.gross_price}
                </span>
                <b className="stock">{p.quantity} units</b>
                <div className="actions">
                  <button
                    className="outline"
                    disabled={busy || !p.is_active}
                    onClick={() => setEditor({ product: p, direction: 1 })}
                  >
                    <Plus />
                    Add
                  </button>
                  <button
                    className="outline"
                    disabled={busy || !p.is_active || !p.quantity}
                    onClick={() => setEditor({ product: p, direction: -1 })}
                  >
                    <Minus />
                    Remove
                  </button>
                  <button
                    className="plain"
                    aria-label={"Edit " + p.name}
                    title="Edit product"
                    disabled={busy}
                    onClick={() => setEditor({ product: p })}
                  >
                    <Pencil />
                  </button>
                </div>
              </div>
            ))}
            {!visible.length && (
              <p>
                {items.length
                  ? "No matching products."
                  : "Create your first product to start tracking stock."}
              </p>
            )}
          </div>
        </main>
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

createRoot(document.getElementById("root")).render(<App />);
