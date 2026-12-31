import type { ReactNode } from "react";

export interface Product {
  id: number;
  name: string;
  price: string;
  vat: string;
  gross_price: string;
  net_stock_value: string;
  quantity: number;
  is_active: boolean;
}

export type Direction = 1 | -1;
export type EditorState =
  | { product?: Product; direction?: never }
  | { product: Product; direction: Direction };

export type Lines = Record<number, string>;
export interface StockRequest {
  products: { id: number; amount: number }[];
  reason: string;
}

export interface StockMovement {
  id: number;
  product: number;
  amount: number;
}

export interface StockMovementRequest {
  id: number;
  reason: string;
  created_at: string;
  created_by: string;
  movements: StockMovement[];
}

export interface StockMovementPage {
  count: number;
  next: string | null;
  previous: string | null;
  results: StockMovementRequest[];
}

export type Action = () => Promise<unknown>;
export interface FormProps {
  busy: boolean;
  error: ReactNode;
  run: (action: Action) => Promise<void>;
}
