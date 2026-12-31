import type { FormProps, Product, Lines } from "./types";
import { useState, type SubmitEvent } from "react";
import { ArrowLeft, Truck } from "lucide-react";
import { delivery, request } from "./api";

export default function Delivery({
  products,
  busy,
  run,
  cancel,
  error,
}: FormProps & { products: Product[]; cancel: () => void }) {
  const [lines, setLines] = useState<Lines>({});
  const [search, setSearch] = useState("");
  const selected = products.filter((p) => p.id in lines);
  const amounts = Object.values(lines).map(Number);
  const canSave = amounts.length > 0 && amounts.every(
    (amount) => Number.isInteger(amount) && amount !== 0,
  );
  const hasWaste = amounts.some((amount) => amount < 0);
  const defaultReason = !hasWaste
    ? "Delivery"
    : amounts.some((amount) => amount > 0)
      ? "Delivery and wastage"
      : "Wastage";
  const [reason, setReason] = useState<string | null>(null);
  const available = products.filter(
    (p) =>
      !(p.id in lines) &&
      p.name.toLowerCase().includes(search.trim().toLowerCase()),
  );

  function submit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    const reference = reason ?? defaultReason;
    run(() => request("/api/stocks/", "POST", delivery(lines, reference)));
  }

  return (
    <main className="wrap">
      <button className="plain" disabled={busy} onClick={cancel}>
        <ArrowLeft />
        Inventory
      </button>
      <h1>Receive delivery</h1>
      <form className="delivery" onSubmit={submit}>
        <fieldset disabled={busy}>
          <label>
            Find products
            <input
              type="search"
              placeholder="Search active products"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </label>
          <div className="choices">
            {available.map((p) => (
              <label className="check" key={p.id}>
                <input
                  type="checkbox"
                  onChange={() => setLines({ ...lines, [p.id]: "0" })}
                />
                {p.name}
              </label>
            ))}
            {!available.length && <p>No more matching products.</p>}
          </div>
        </fieldset>
        <fieldset disabled={busy}>
          <h2>Selected ({selected.length})</h2>
          <span>
            Enter positive quantities for deliveries and negative quantities for
            wastage. Every selected product needs a non-zero whole quantity.
          </span>
          {selected.map((p) => (
            <div key={p.id} className="row line">
              <label className="check">
                <input
                  type="checkbox"
                  checked
                  onChange={() => {
                    const next = { ...lines };
                    delete next[p.id];
                    setLines(next);
                  }}
                />
                <span>
                  {p.name} ({p.quantity} on hand)
                </span>
              </label>
              <label>
                {Number(lines[p.id]) < 0 ? "Wastage" : "Delivery"}
                <input
                  aria-label={"Change for " + p.name}
                  type="number"
                  min={-p.quantity}
                  max={2147483647 - p.quantity}
                  required
                  value={lines[p.id]}
                  onChange={(e) =>
                    setLines({ ...lines, [p.id]: e.target.value })
                  }
                />
              </label>
            </div>
          ))}
          <label>
            Reason or delivery reference
            <input
              name="reason"
              required
              maxLength={50}
              pattern=".*\S.*"
              value={reason ?? defaultReason}
              onChange={(e) => setReason(e.target.value)}
            />
          </label>
          {error}
          <button disabled={!canSave}>
            <Truck /> {busy ? "Saving…" : "Save stock changes"}
          </button>
        </fieldset>
      </form>
    </main>
  );
}
