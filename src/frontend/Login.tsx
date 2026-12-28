import { Brand } from "./Brand";
import type { FormProps } from "./types";
import { login } from "./api";
// A failed login must not silently restore a different session from a DRF tab.
// This flag only suppresses automatic loading. Django still authenticates every request.
export const loginPending = "warehouse.loginPending";

async function signIn(data: FormData) {
  sessionStorage.setItem(loginPending, "1");
  await login(data);
  sessionStorage.removeItem(loginPending);
}

export function Login({ busy, error, run }: FormProps) {
  return (
    <main className="login">
      <form
        onSubmit={(e) => {
          e.preventDefault();
          const data = new FormData(e.currentTarget);
          run(() => signIn(data));
        }}
      >
        <Brand />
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
        {error}
        <button disabled={busy}>{busy ? "Connecting…" : "Sign in"}</button>
      </form>
    </main>
  );
}
