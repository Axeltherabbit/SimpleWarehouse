import type {
  Product,
  Direction,
  Lines,
  StockRequest,
  StockMovementPage,
  StockMovementRequest,
} from "./types";
export class SessionExpired extends Error {}

function csrf() {
  const token = document.cookie
    .split("; ")
    .find((c) => c.startsWith("csrftoken="));
  if (!token) throw new SessionExpired("Please sign in again.");
  return token.split("=")[1];
}

export async function login(form: FormData) {
  const url = "/api-auth/login/";
  const page = await fetch(url);
  if (!page.ok) throw Error("Cannot reach the login page.");
  const credentials = new URLSearchParams({ next: "/" });
  for (const [name, value] of form) {
    if (typeof value === "string") credentials.set(name, value);
  }
  const response = await fetch(url, {
    method: "POST",
    body: credentials,
    redirect: "manual",
    headers: { "X-CSRFToken": csrf() },
  });
  if (response.type !== "opaqueredirect") {
    throw Error(
      response.ok
        ? "Check your username and password."
        : "Sign-in failed. Try again.",
    );
  }
}

export async function logout() {
  const response = await fetch("/api-auth/logout/", {
    method: "POST",
    headers: { "X-CSRFToken": csrf() },
    body: new URLSearchParams({ next: "/" }),
    redirect: "manual",
  });
  if (!response.ok && response.type !== "opaqueredirect")
    throw Error("Sign-out failed.");
}

function describe(value: unknown): string {
  if (Array.isArray(value)) return value.map(describe).join(" ");
  if (value && typeof value === "object") {
    return Object.entries(value)
      .map(([key, error]) => key + ": " + describe(error))
      .join(" ");
  }
  return String(value);
}

type Pricing = Pick<Product, "price" | "vat">;
type ApiRequest =
  | [url: "/api/products/"]
  | [
      url: "/api/products/",
      method: "POST",
      body: Pricing & Pick<Product, "name">,
    ]
  | [
      url: `/api/products/${number}/`,
      method: "PATCH",
      body: Pricing & Pick<Product, "is_active">,
    ]
  | [url: `/api/stocks/?page=${number}`]
  | [url: `/api/stocks/${number}/`]
  | [url: "/api/stocks/", method: "POST", body: StockRequest];

export async function request(
  ...[url, method, body]: ApiRequest
): Promise<unknown> {
  const headers: Record<string, string> = { Accept: "application/json" };
  if (body) {
    headers["Content-Type"] = "application/json";
    headers["X-CSRFToken"] = csrf();
  }
  const response = await fetch(url, {
    method,
    headers,
    body: JSON.stringify(body),
  });
  if ([401, 403].includes(response.status))
    throw new SessionExpired("Please sign in again.");
  const data = await response.json().catch(() => null);
  if (!response.ok || !data)
    throw Error(data ? describe(data) : "Warehouse API unavailable.");
  return data;
}

export function movement(
  id: number,
  quantity: string,
  direction: Direction,
  reason: string,
): StockRequest {
  return {
    products: [{ id, amount: direction * Number(quantity) }],
    reason: reason.trim(),
  };
}

export async function inventory(): Promise<Product[]> {
  const products = (await request("/api/products/")) as Product[];
  return products.sort((a, b) => a.name.localeCompare(b.name));
}

export async function stockMovementRequests(page: number): Promise<StockMovementPage> {
  return (await request(`/api/stocks/?page=${page}`)) as StockMovementPage;
}

export async function stockMovementRequest(id: number): Promise<StockMovementRequest> {
  return (await request(`/api/stocks/${id}/`)) as StockMovementRequest;
}

export function delivery(lines: Lines, reason: string): StockRequest {
  const products = Object.entries(lines).map(([id, value]) => ({
    id: Number(id),
    amount: Number(value),
  }));
  if (
    !products.length ||
    products.some(({ amount }) => !Number.isInteger(amount) || amount === 0)
  )
    throw Error("Select products and enter non-zero whole quantities.");
  return { products, reason: reason.trim() };
}
