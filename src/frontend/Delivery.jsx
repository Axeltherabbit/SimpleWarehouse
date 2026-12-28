import React, { useState } from "react";
import { ArrowLeft, Truck } from "lucide-react";
import { delivery, request } from "./api";

export default function Delivery({ products, busy, run, cancel, error }) {
  const [lines, setLines] = useState({});
  const [search, setSearch] = useState("");
  const selected = products.filter((p) => p.id in lines);
  const available = products.filter(
    (p) =>
      !(p.id in lines) &&
      p.name.toLowerCase().includes(search.trim().toLowerCase()),
  );

  function submit(event) {
    event.preventDefault();
    const reason = new FormData(event.currentTarget).get("reason");
    run(() => request("/api/stocks/", "POST", delivery(lines, reason)));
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
                  onChange={() => setLines({ ...lines, [p.id]: "1" })}
                />
                {p.name}
              </label>
            ))}
            {!available.length && <p>No more matching products.</p>}
          </div>
        </fieldset>
        <fieldset disabled={busy}>
          <h2>Selected ({selected.length})</h2>
          {!selected.length && (
            <span>Select products to enter received quantities.</span>
          )}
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
                {p.name}
              </label>
              <label>
                Received
                <input
                  aria-label={"Received " + p.name}
                  type="number"
                  min="1"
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
              defaultValue="Delivery"
            />
          </label>
          {error}
          <button disabled={!selected.length}>
            <Truck /> {busy ? "Saving…" : "Receive delivery"}
          </button>
        </fieldset>
      </form>
    </main>
  );
}
