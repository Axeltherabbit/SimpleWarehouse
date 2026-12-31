import { type ReactNode } from "react";
import {
  Box,
  Truck,
  Search,
  Plus,
  Minus,
  Pencil,
  RefreshCw,
  History,
} from "lucide-react";
import type { Product, EditorState } from "./types";
import { totalNetStockValue } from "./stockValue";
export const initialFilters = { query: "", filter: "All" };
interface Props {
  filters: typeof initialFilters;
  setFilters: (filters: typeof initialFilters) => void;
  items: Product[];
  busy: boolean;
  notice: string;
  error: ReactNode;
  openDelivery: () => void;
  openAudit: () => void;
  openEditor: (state: EditorState) => void;
  refresh: () => void;
}
export function Inventory({
  filters,
  setFilters,
  items,
  busy,
  notice,
  error,
  openDelivery,
  openAudit,
  openEditor,
  refresh,
}: Props) {
  const { query, filter } = filters;
  const active = items.filter((p) => p.is_active);
  const visible = items.filter(
    (p) =>
      p.name.toLowerCase().includes(query.trim().toLowerCase()) &&
      (filter === "All" ||
        (filter === "Inactive" ? !p.is_active : p.is_active)),
  );

  return (
    <main className="wrap">
      <div className="row inventory-title">
        <h1 style={{ marginRight: "auto" }}>Inventory</h1>
        <button className="outline" disabled={busy} onClick={openAudit}>
          <History />
          Stock audit
        </button>
        <button className="outline" disabled={busy} onClick={openDelivery}>
          <Truck />
          Receive delivery
        </button>
        <button disabled={busy} onClick={() => openEditor({})}>
          <Plus />
          New product
        </button>
      </div>
      <section className="inventory-summary">
        <span className="active-count">
          <Box /> {active.length} active products
        </span>
        <span className="inventory-total">
          Total net stock value (all products)
          <strong>€{totalNetStockValue(items)}</strong>
        </span>
      </section>
      {notice && <section role="status">{notice}</section>}
      {error}
      <div className="panel">
        <div className="tools">
          <label>
            <Search />
            <input
              type="search"
              aria-label="Search products"
              placeholder="Search products"
              value={query}
              onChange={(e) =>
                setFilters({ ...filters, query: e.target.value })
              }
            />
          </label>
          <select
            aria-label="Product filter"
            value={filter}
            onChange={(e) => setFilters({ ...filters, filter: e.target.value })}
          >
            {["All", "Active", "Inactive"].map((f) => (
              <option key={f}>{f}</option>
            ))}
          </select>
          <button
            className="outline"
            aria-label="Refresh"
            disabled={busy}
            onClick={refresh}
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
          <span>Net stock value</span>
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
            <span className="stock-value">
              <i>Net stock value </i>€{p.net_stock_value}
            </span>
            <div className="actions">
              <button
                className="outline"
                disabled={busy || !p.is_active}
                onClick={() => openEditor({ product: p, direction: 1 })}
              >
                <Plus />
                Add
              </button>
              <button
                className="outline"
                disabled={busy || !p.is_active || !p.quantity}
                onClick={() => openEditor({ product: p, direction: -1 })}
              >
                <Minus />
                Remove
              </button>
              <button
                className="plain"
                aria-label={"Edit " + p.name}
                title="Edit product"
                disabled={busy}
                onClick={() => openEditor({ product: p })}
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
  );
}
