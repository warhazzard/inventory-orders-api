# Requirements acceptance — docs/requirements.md

## Project / plan version: 
- Project 4 - Inventory and Order Management API v1.0
- Accepted on: 2026-12-11

## Problem statement:
To develop an API that allows the store to sell its product while keeping track of it's product inventory. It allows public users to register to customer and place orders from available products. 

## Invariants:
- No stock below zero, even during concurrent buying. New stocks can be added by application actor(Admin)
- Failed orders restore stock quantities as before.
- Only complete orders successfully registers changes in stock, anything less is not allowed - any change occured is rollbacked
- Historical pricing, current pricing, product ownership cannot be changed by clients. Clients cannot access others account details
- Every successful stock change has explaining movements and logs.
- Retrying an accepted order request with the same `Idempotency-Key` and payload does not create a second order or deduct stock again.

## Actors:
- Public: unautheticated caller/user. can register(become authenticated user), cannot place order without registration
- Customer: authenticated user, can browse store, place orders, access past orders, cancel orders
- Admin: Manages the store stocks, have access to order details of customers, can change pricing and stock details
    - Admin-sys: CLI opertor who bootstraps the first admin
    

## Products:
- RAM, SSD, HDD, office-chairs, Display monitors, keyboard, mouse

## State Transitions
- placed -> fulfilled: No stock change
- placed -> cancelled: restore stock once - with audit movement
- cancelled -> cancelled: HTTP 200 code does no stock change
- fulfilled -> cancelled: HTTP 409 code conflict
- cancelled -> fulfilled: HTTP 409 code conflict

## Permission Matrix

| Action | Public | Customer | Admin |
| --- | --- | --- | --- |
| Register / Login | allowed | N/A | N/A |
| Browse active products | 401 | allowed | allowed |
| View inactive products | 401 | 404 | allowed |
| Create / edit product | 401 | 403 | allowed |
| Adjust product stock | 401 | 403 | allowed |
| Place order | 401 | allowed | 403 |
| View / cancel OWN order | 401 | allowed | 403 |
| View / cancel ANOTHER customer's order | 401 | 404 | allowed |
| Fulfill an order | 401 | 403 | allowed |

## Limits
- Currency: INR
- price format: Integer paise
- Max distinct products per order: 20
- quantity range per line: 1-100
- duplicate product id rule: reject the request - HTTP 422 code
- pagination: default-20, max size-100

## Non-goals
- payments, shipping integration, refunds/returns, discounts, warehouses, server-side shopping cart, queues and UI

## Defaults accepted and changed
- Defaults accepted

## Delivery environment and budget
- Rs0 budget
- Free hosting envs if possible like Neon, supabase
- fallabck to docker if no suitable alternatives found

## Acceptance Examples

1. **Valid multi-item order (happy path + server-derived pricing):**
   - **Given** RAM (`unit_price_minor = 100000`, stock `5`) and SSD (`unit_price_minor = 50000`, stock `2`), both active.
   - **When** Customer 1 calls `POST /api/v1/orders` with `Idempotency-Key: order-k1` and items `RAM: 3, SSD: 1`.
   - **Then** API returns `201`, server calculates `total_minor = 350000` (INR) and freezes unit prices on the order lines; DB has RAM stock `2`, SSD stock `1`, `1` Order (`placed`), `2` OrderItems, and `2` StockMovements (`-3` RAM, `-1` SSD).

2. **Price snapshot immutability:**
   - **Given** Customer 1's placed order from Example 1 (RAM line recorded at `100000` paise).
   - **When** Admin updates RAM price to `120000` paise via `PATCH /api/v1/products/{ram_id}`.
   - **Then** API returns `200`, future orders use `120000`, and Customer 1's existing order still shows `unit_price_minor = 100000` and `total_minor = 350000`.

3. **Role boundary enforcement (`403`):**
   - **Given** an authenticated Customer token.
   - **When** Customer calls `POST /api/v1/products` or `POST /api/v1/products/{id}/stock-adjustments`.
   - **Then** API returns `403 Forbidden`; no product or stock row is created or modified.

4. **Trust boundary on client-supplied protected fields (`422`):**
   - **Given** a Public caller registering at `POST /api/v1/auth/register` with `{"email": "a@example.com", "password": "...", "role": "admin"}` (or a Customer submitting `unit_price_minor` / `total_minor` on `POST /api/v1/orders`).
   - **When** the request is validated.
   - **Then** API rejects the extra/protected field with `422 Unprocessable Content`; no admin user or tampered order is created.

5. **Negative stock prevented (`409`):**
   - **Given** Keyboard has stock `3`.
   - **When** Admin calls `POST /api/v1/products/{keyboard_id}/stock-adjustments` to remove `5` units with a valid reason.
   - **Then** API returns `409 Conflict`; Keyboard stock remains `3` and `0` new StockMovements are written.

6. **Inactive product hidden and unorderable (`404` / `409`):**
   - **Given** Admin deactivates Mouse (`active = false`, stock `10`).
   - **When** Customer calls `GET /api/v1/products/{mouse_id}` or tries to include Mouse in `POST /api/v1/orders`.
   - **Then** `GET` returns `404 Not Found` (Admin can still view it with `200`), and `POST /api/v1/orders` rejects the order (`409 Conflict`) with no stock change.

7. **Atomic rollback on partial stock failure (`409`):**
   - **Given** RAM stock `2`, SSD stock `1` (after Example 1: `1` Order, `2` OrderItems, `2` StockMovements exist).
   - **When** Customer 1 calls `POST /api/v1/orders` for `RAM: 1, SSD: 3` (RAM has enough stock, SSD does not).
   - **Then** API returns `409 Conflict`; transaction rolls back completely so RAM stock stays `2`, SSD stock stays `1`, and `0` new Orders, OrderItems, or StockMovements are added (totals stay `1, 2, 2`).

8. **Duplicate product ID in a single order (`422`):**
   - **Given** RAM is active with stock `5`.
   - **When** Customer 1 calls `POST /api/v1/orders` with `[{"product_id": ram_id, "quantity": 1}, {"product_id": ram_id, "quantity": 2}]`.
   - **Then** API returns `422 Unprocessable Content`; RAM stock remains `5` and `0` Orders are created.

9. **Cross-customer ownership isolation (`404`):**
   - **Given** Order #1 belongs to Customer 1.
   - **When** Customer 2 calls `GET /api/v1/orders/1` or `POST /api/v1/orders/1/cancel`.
   - **Then** API returns `404 Not Found` (not `403`, preventing order ID enumeration); Order #1 and stock remain unchanged.

10. **Order cancellation, idempotent repeat cancel, and fulfilled conflict (`200` / `200` / `409`):**
    - **Given** Order #1 (`placed`, `RAM: 3, SSD: 1`) while RAM stock is `2`, SSD stock is `1`.
    - **When** Customer 1 calls `POST /api/v1/orders/1/cancel` once, then calls `POST /api/v1/orders/1/cancel` a second time.
    - **Then** the first call returns `200` (`status = cancelled`), restores RAM to `5` and SSD to `2`, and writes `2` restock StockMovements; the second call also returns `200` (`status = cancelled`) with **no** additional stock change or movements.
    - **And given** Order #2 has status `fulfilled`, when Customer 1 or Admin calls `POST /api/v1/orders/2/cancel`, API returns `409 Conflict` and stock does not change.

11. **Concurrency (last unit) & Idempotency-Key replay:**
    - **Given** Display Monitor has stock `1`.
    - **When** Customer 1 and Customer 2 concurrently call `POST /api/v1/orders` for `Display Monitor: 1` (with distinct idempotency keys).
    - **Then** exactly one request returns `201` and one returns `409 Conflict`; DB has Monitor stock `0`, `1` Order, `1` OrderItem, and `1` StockMovement (`-1`).
    - **And when** the winning customer retries `POST /api/v1/orders` with the **same** `Idempotency-Key` and identical payload, API returns the original `201` order without creating a second order; if sent with the **same** `Idempotency-Key` and a **different** payload, API returns `409 Conflict`.

## Phase 0 Decision
- **Status:** accepted!