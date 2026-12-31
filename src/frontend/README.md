# SimpleWarehouse UI

With Django running on port 8000, run `npm ci` and `npm run dev` here using Node 24. Open the localhost URL printed by Vite and sign in with a Django account. Set DJANGO_URL to override the upstream server. In production serve dist and the Django routes /api/ and /api-auth/ on the same origin.

Run `npm run typecheck` for strict TypeScript checks, `npm test` for unit tests and `npm run build` for production.

Inventory shows quantity and gross_price from Django. Use Receive delivery to select active products and submit deliveries (positive) and wastage (negative) together with one shared reason. Product names are fixed after creation.

Open Stock audit from Inventory to browse stock movement requests in server-paginated order. Select a request ID to see its audit metadata and individual product changes. Use Previous/Next or the browser back button to navigate.

Inventory also shows the net stock value returned by Django for each product and a total across all products, regardless of inventory filters or active status. Newly selected products in a delivery start at zero; enter a non-zero whole quantity for each selected product before saving.
