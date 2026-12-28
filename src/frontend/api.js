export class SessionExpired extends Error {}

function csrf() {
  const token = document.cookie
    .split("; ")
    .find((c) => c.startsWith("csrftoken="));
  if (!token) throw new SessionExpired("Please sign in again.");
  return token.split("=")[1];
}

export async function login(form) {
  const url = "/api-auth/login/";
  const page = await fetch(url);
  if (!page.ok) throw Error("Cannot reach the login page.");
  form.set("next", "/");
  const response = await fetch(url, {
    method: "POST",
    body: new URLSearchParams(form),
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

function describe(value) {
  if (Array.isArray(value)) return value.map(describe).join(" ");
  if (value && typeof value === "object") {
    return Object.entries(value)
      .map(([key, error]) => key + ": " + describe(error))
      .join(" ");
  }
  return String(value);
}

export async function request(url, method = "GET", body) {
  const headers = { Accept: "application/json" };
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

export function movement(id, quantity, direction, reason) {
  return {
    products: [{ id, amount: direction * Number(quantity) }],
    reason: reason.trim(),
  };
}

export async function inventory() {
  const products = await request("/api/products/");
  return products.sort((a, b) => a.name.localeCompare(b.name));
}

export function delivery(lines, reason) {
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
