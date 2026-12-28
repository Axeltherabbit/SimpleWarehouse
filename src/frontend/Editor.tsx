import { useEffect, useRef, useState, type SubmitEvent } from "react";
import { X } from "lucide-react";
import { movement, request } from "./api";
import type { FormProps, EditorState } from "./types";
type Props = FormProps & EditorState & { close: () => void };
export function Editor({ product, direction, close, run, busy, error }: Props) {
  const dialog = useRef<HTMLDialogElement>(null);
  const [quantity, setQuantity] = useState("1");
  useEffect(() => {
    dialog.current?.showModal();
  }, []);
  const title = direction
    ? direction > 0
      ? "Add stock"
      : "Remove stock"
    : product
      ? "Edit product"
      : "New product";

  function submit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();

    const fields = new FormData(event.currentTarget);
    const text = (key: string) => String(fields.get(key) ?? "").trim();
    if (direction) {
      const body = movement(product.id, quantity, direction, text("reason"));
      run(() => request("/api/stocks/", "POST", body));
      return;
    }
    const pricing = { price: text("price"), vat: text("vat") };
    if (product) {
      run(() =>
        request(`/api/products/${product.id}/`, "PATCH", {
          ...pricing,
          is_active: fields.has("is_active"),
        }),
      );
    } else {
      run(() =>
        request("/api/products/", "POST", { ...pricing, name: text("name") }),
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
                maxLength={50}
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
                maxLength={255}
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
