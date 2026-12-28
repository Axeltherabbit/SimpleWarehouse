import test from "node:test";
import assert from "node:assert/strict";
import { delivery, movement, inventory } from "./api.ts";

for (const direction of [1, -1] as const) {
  test("stock adjustment with direction " + direction, () => {
    assert.deepEqual(movement(4, "3", direction, " count "), {
      products: [{ id: 4, amount: 3 * direction }],
      reason: "count",
    });
  });
}
test("inventory returns the quantity and gross price supplied by the API", async (t) => {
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
      },
    ]);
  });
  const [item] = await inventory();
  assert.equal(item.quantity, 7);
  assert.equal(item.gross_price, "12.20");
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

test("inventory rejects incomplete product responses", async (t) => {
  t.mock.method(globalThis, "fetch", async () => Response.json([{ id: 1 }]));
  await assert.rejects(inventory(), /Invalid product response/);
});
