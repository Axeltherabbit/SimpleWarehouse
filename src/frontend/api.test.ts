import test from "node:test";
import assert from "node:assert/strict";
import {
  delivery,
  movement,
  inventory,
  stockMovementRequests,
  stockMovementRequest,
  SessionExpired,
} from "./api.ts";
import { auditHref, auditRoute } from "./audit.ts";
import { totalNetStockValue } from "./stockValue.ts";

for (const direction of [1, -1] as const) {
  test("stock adjustment with direction " + direction, () => {
    assert.deepEqual(movement(4, "3", direction, " count "), {
      products: [{ id: 4, amount: 3 * direction }],
      reason: "count",
    });
  });
}
test("inventory returns the quantity, gross price and net stock value supplied by the API", async (t) => {
  const fetchMock = t.mock.method(globalThis, "fetch", async (url: string) => {
    assert.equal(url, "/api/products/");
    return Response.json([
      {
        id: 1,
        name: "Tea",
        price: "10.00",
        vat: "22.00",
        is_active: true,
        quantity: 7,
        gross_price: "12.20",
        net_stock_value: "70.00",
      },
    ]);
  });
  const [item] = await inventory();
  assert.equal(item.quantity, 7);
  assert.equal(item.gross_price, "12.20");
  assert.equal(item.net_stock_value, "70.00");
  assert.equal(fetchMock.mock.callCount(), 1);
});
test("delivery combines selected products under one reference", () => {
  assert.deepEqual(delivery({ 3: "5", 7: "2" }, " D-10 "), {
    products: [
      { id: 3, amount: 5 },
      { id: 7, amount: 2 },
    ],
    reason: "D-10",
  });
});
test("delivery rejects empty and invalid lines", () => {
  assert.throws(() => delivery({}, "Delivery"));
  for (const lines of [{ 1: "0" }, { 1: "-0.5" }, { 1: "1.2" }, { 1: "" }])
    assert.throws(() => delivery(lines, "Delivery"));
});

test("delivery preserves mixed receipts and wastage in one request", () => {
  assert.deepEqual(delivery({ 3: "5", 7: "-2" }, "Delivery and wastage"), {
    products: [
      { id: 3, amount: 5 },
      { id: 7, amount: -2 },
    ],
    reason: "Delivery and wastage",
  });
});

const auditRequest = {
  id: 21,
  reason: "Delivery and wastage",
  created_at: "2026-12-30T12:00:00Z",
  created_by: "testuser",
  movements: [
    { id: 11, product: 3, amount: 5 },
    { id: 12, product: 7, amount: -2 },
  ],
};

test("stock audit retrieves only the requested page with pagination metadata", async (t) => {
  const page = {
    count: 42,
    previous: "http://localhost:8000/api/stocks/",
    next: "http://localhost:8000/api/stocks/?page=3",
    results: [auditRequest],
  };
  const fetchMock = t.mock.method(globalThis, "fetch", async (url: string, init?: RequestInit) => {
    assert.equal(url, "/api/stocks/?page=2");
    assert.equal(init?.method, undefined);
    return Response.json(page);
  });
  assert.deepEqual(await stockMovementRequests(2), page);
  assert.equal(fetchMock.mock.callCount(), 1);
});

test("stock audit preserves empty response and disabled pagination links", async (t) => {
  const page = { count: 0, previous: null, next: null, results: [] };
  t.mock.method(globalThis, "fetch", async () => Response.json(page));
  assert.deepEqual(await stockMovementRequests(1), page);
});

test("stock audit retrieves details with signed product movements", async (t) => {
  t.mock.method(globalThis, "fetch", async (url: string, init?: RequestInit) => {
    assert.equal(url, "/api/stocks/21/");
    assert.equal(init?.method, undefined);
    return Response.json(auditRequest);
  });
  assert.deepEqual(await stockMovementRequest(21), auditRequest);
});

test("stock audit handles missing requests and expired sessions", async (t) => {
  const fetchMock = t.mock.method(globalThis, "fetch", async () =>
    Response.json({ detail: "Not found." }, { status: 404 }),
  );
  await assert.rejects(stockMovementRequest(21), /Not found/);
  fetchMock.mock.mockImplementation(async () =>
    Response.json({ detail: "Authentication required." }, { status: 403 }),
  );
  await assert.rejects(stockMovementRequests(1), SessionExpired);
});

test("audit navigation preserves the page in request detail links", () => {
  assert.deepEqual(auditRoute(auditHref(2, 21)), { page: 2, id: 21 });
  assert.deepEqual(auditRoute(auditHref(2)), { page: 2, id: null });
  assert.deepEqual(auditRoute(auditHref(1)), { page: 1, id: null });
  assert.deepEqual(auditRoute("#/audit?page=0"), { page: 1, id: null });
  assert.equal(auditRoute("#/audit/0"), null);
  assert.equal(auditRoute("#/audit/invalid"), null);
  assert.equal(auditRoute("#"), null);
});

test("total net stock value sums the backend decimal strings exactly", () => {
  assert.equal(totalNetStockValue([]), "0.00");
  assert.equal(totalNetStockValue([
    { net_stock_value: "0.10" },
    { net_stock_value: "0.20" },
    { net_stock_value: "9.70" },
    { net_stock_value: "0.00" },
  ]), "10.00");
  assert.equal(totalNetStockValue([
    { net_stock_value: "90071992547409.91" },
    { net_stock_value: "0.02" },
  ]), "90071992547409.93");
});

test("delivery rejects a selected line still at its zero default", () => {
  assert.throws(() => delivery({ 3: "0", 7: "2" }, "Delivery"),
    /non-zero whole quantities/);
});
