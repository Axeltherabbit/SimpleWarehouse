import type { Product } from "./types";

// Django returns non-negative decimal strings with exactly two decimal places.
// Sum cents as integers to avoid floating-point rounding and large-value overflow.
export function totalNetStockValue(
  products: readonly Pick<Product, "net_stock_value">[],
): string {
  const cents = products.reduce(
    (total, product) => total + BigInt(product.net_stock_value.replace(".", "")),
    0n,
  );
  const digits = cents.toString().padStart(3, "0");
  return digits.slice(0, -2) + "." + digits.slice(-2);
}
