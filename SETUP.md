# FD Market — Setup Guide

A full-stack homeware e-commerce storefront built on plain HTML/CSS/JS with Supabase as the backend.

---

## 1. Create a Supabase Project

1. Go to [https://supabase.com](https://supabase.com) and create a new project
2. Wait for provisioning to complete (~2 minutes)
3. Go to **Settings → API** and copy:
   - **Project URL** → `SUPABASE_URL`
   - **anon / public key** → `SUPABASE_ANON_KEY`

---

## 2. Database Schema

Open the **SQL Editor** in your Supabase dashboard and run the full script below in one go.

```sql
-- ============================================================
-- FD MARKET — FULL DATABASE SCHEMA  (v2 — includes orders,
-- order_items, and wishlists tables)
-- Run this entire block in the Supabase SQL Editor
-- ============================================================


-- ── PRODUCTS ────────────────────────────────────────────────

CREATE TABLE public.products (
  id            UUID          DEFAULT gen_random_uuid() PRIMARY KEY,
  name          TEXT          NOT NULL,
  description   TEXT,
  price         DECIMAL(10,2) NOT NULL,
  category      TEXT          NOT NULL,
  image_url     TEXT,
  image_gallery JSONB         DEFAULT '[]',  -- array of extra image URLs (gallery slider)
  stock         INTEGER       DEFAULT 0,
  created_at    TIMESTAMPTZ   DEFAULT now()
);

ALTER TABLE public.products ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Public can read products"
  ON public.products FOR SELECT TO public USING (true);

CREATE POLICY "Authenticated can insert products"
  ON public.products FOR INSERT TO authenticated WITH CHECK (true);

CREATE POLICY "Authenticated can update products"
  ON public.products FOR UPDATE TO authenticated USING (true);

CREATE POLICY "Authenticated can delete products"
  ON public.products FOR DELETE TO authenticated USING (true);


-- ── REVIEWS ─────────────────────────────────────────────────

CREATE TABLE public.reviews (
  id         UUID          DEFAULT gen_random_uuid() PRIMARY KEY,
  product_id TEXT          NOT NULL,
  user_id    UUID          REFERENCES auth.users(id) ON DELETE SET NULL,
  user_name  TEXT          NOT NULL,
  rating     INTEGER       NOT NULL CHECK (rating BETWEEN 1 AND 5),
  title      TEXT,
  body       TEXT          NOT NULL,
  verified   BOOLEAN       DEFAULT false,
  created_at TIMESTAMPTZ   DEFAULT now()
);

ALTER TABLE public.reviews ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Public can read reviews"
  ON public.reviews FOR SELECT TO public USING (true);

CREATE POLICY "Authenticated users can post reviews"
  ON public.reviews FOR INSERT TO authenticated WITH CHECK (true);

CREATE POLICY "Users can delete their own reviews"
  ON public.reviews FOR DELETE TO authenticated USING (auth.uid() = user_id);


-- ── COUPONS ─────────────────────────────────────────────────

CREATE TABLE public.coupons (
  id          UUID          DEFAULT gen_random_uuid() PRIMARY KEY,
  code        TEXT          NOT NULL UNIQUE,
  type        TEXT          NOT NULL CHECK (type IN ('percent', 'fixed', 'shipping')),
  value       DECIMAL(10,2) NOT NULL DEFAULT 0,
  description TEXT,
  active      BOOLEAN       DEFAULT true,
  min_order   DECIMAL(10,2) DEFAULT 0,
  max_uses    INTEGER       DEFAULT 0,
  use_count   INTEGER       DEFAULT 0,
  expires_at  TIMESTAMPTZ   DEFAULT null,
  created_at  TIMESTAMPTZ   DEFAULT now()
);

ALTER TABLE public.coupons ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Public can read active coupons"
  ON public.coupons FOR SELECT
  TO public USING (active = true);

CREATE POLICY "Authenticated can read all coupons"
  ON public.coupons FOR SELECT
  TO authenticated USING (true);

CREATE POLICY "Authenticated can insert coupons"
  ON public.coupons FOR INSERT TO authenticated WITH CHECK (true);

CREATE POLICY "Authenticated can update coupons"
  ON public.coupons FOR UPDATE TO authenticated USING (true);

CREATE POLICY "Authenticated can delete coupons"
  ON public.coupons FOR DELETE TO authenticated USING (true);


-- ── ORDERS ──────────────────────────────────────────────────
-- Persists every placed order. Replaces fd_market_orders localStorage key
-- for signed-in users. Guests still fall back to localStorage.

CREATE TABLE public.orders (
  id         UUID          DEFAULT gen_random_uuid() PRIMARY KEY,
  order_id   TEXT          NOT NULL UNIQUE,  -- display ID e.g. FDM-LX8K2-DEMO
  user_id    UUID          REFERENCES auth.users(id) ON DELETE SET NULL,
  email      TEXT          NOT NULL,
  address    TEXT,
  subtotal   DECIMAL(10,2) NOT NULL,
  shipping   DECIMAL(10,2) NOT NULL DEFAULT 0,
  discount   DECIMAL(10,2) NOT NULL DEFAULT 0,
  total      DECIMAL(10,2) NOT NULL,
  coupon     TEXT,
  status     TEXT          NOT NULL DEFAULT 'processing'
               CHECK (status IN ('confirmed','processing','shipped','delivered','cancelled')),
  created_at TIMESTAMPTZ   DEFAULT now()
);

ALTER TABLE public.orders ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Users can read own orders"
  ON public.orders FOR SELECT TO authenticated
  USING (user_id = auth.uid());

CREATE POLICY "Users can insert own orders"
  ON public.orders FOR INSERT TO authenticated
  WITH CHECK (user_id = auth.uid());

-- Allow anon inserts so guest checkouts can still write (order is linked by email only)
CREATE POLICY "Anon can insert orders"
  ON public.orders FOR INSERT TO anon
  WITH CHECK (true);

-- Admins can read and update all orders
CREATE POLICY "Authenticated can read all orders"
  ON public.orders FOR SELECT TO authenticated USING (true);

CREATE POLICY "Authenticated can update orders"
  ON public.orders FOR UPDATE TO authenticated USING (true);


-- ── ORDER ITEMS ──────────────────────────────────────────────
-- One row per line item. Linked to orders via orders.id (UUID FK).

CREATE TABLE public.order_items (
  id         UUID          DEFAULT gen_random_uuid() PRIMARY KEY,
  order_id   UUID          NOT NULL REFERENCES public.orders(id) ON DELETE CASCADE,
  product_id UUID,
  name       TEXT          NOT NULL,
  price      DECIMAL(10,2) NOT NULL,
  quantity   INTEGER       NOT NULL DEFAULT 1,
  image_url  TEXT,
  created_at TIMESTAMPTZ   DEFAULT now()
);

ALTER TABLE public.order_items ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Users can read own order items"
  ON public.order_items FOR SELECT TO authenticated
  USING (order_id IN (
    SELECT id FROM public.orders WHERE user_id = auth.uid()
  ));

CREATE POLICY "Users can insert own order items"
  ON public.order_items FOR INSERT TO authenticated
  WITH CHECK (order_id IN (
    SELECT id FROM public.orders WHERE user_id = auth.uid()
  ));

CREATE POLICY "Anon can insert order items"
  ON public.order_items FOR INSERT TO anon
  WITH CHECK (true);

CREATE POLICY "Authenticated can read all order items"
  ON public.order_items FOR SELECT TO authenticated USING (true);


-- ── WISHLISTS ────────────────────────────────────────────────
-- One row per saved product per user. Replaces the user_metadata.wishlist blob.
-- The UNIQUE constraint on (user_id, product_id) prevents duplicates and
-- enables upsert from the frontend.

CREATE TABLE public.wishlists (
  id         UUID  DEFAULT gen_random_uuid() PRIMARY KEY,
  user_id    UUID  NOT NULL REFERENCES auth.users(id)  ON DELETE CASCADE,
  product_id UUID  NOT NULL REFERENCES public.products(id) ON DELETE CASCADE,
  created_at TIMESTAMPTZ DEFAULT now(),
  UNIQUE(user_id, product_id)
);

ALTER TABLE public.wishlists ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Users manage own wishlist"
  ON public.wishlists FOR ALL TO authenticated
  USING  (user_id = auth.uid())
  WITH CHECK (user_id = auth.uid());
```

> **Note on the two coupon SELECT policies:** Supabase evaluates RLS policies with OR logic — a row is returned if *any* matching policy allows it. Unauthenticated shoppers only match the first policy (`active = true`). Authenticated admins match the second and see everything, including paused coupons.

---

## 3. Seed Sample Data

After the schema is created, seed it with starter products and coupon codes:

```sql
-- ── PRODUCTS ────────────────────────────────────────────────

INSERT INTO public.products (name, description, price, category, image_url, stock) VALUES
  ('Ceramic Minimalist Vase',
   'Hand-crafted stoneware vase with matte finish. Perfect for modern interiors.',
   45.00, 'Living',
   'https://images.unsplash.com/photo-1612198790700-6e6c50b28b33?w=600&auto=format&fit=crop', 12),
  ('Linen Duvet Cover',
   'Breathable 100% European linen. Stonewashed for extra softness.',
   129.00, 'Bedroom',
   'https://images.unsplash.com/photo-1631049307264-da0ec9d70304?w=600&auto=format&fit=crop', 8),
  ('Walnut Side Table',
   'Solid American walnut with hairpin legs. Timeless mid-century design.',
   249.00, 'Living',
   'https://images.unsplash.com/photo-1555041469-a586c61ea9bc?w=600&auto=format&fit=crop', 5),
  ('Merino Wool Throw',
   'Ultra-soft 100% merino wool blanket. Naturally temperature regulating.',
   89.00, 'Bedroom',
   'https://images.unsplash.com/photo-1584100936595-c0654b55a2e2?w=600&auto=format&fit=crop', 20),
  ('Copper Pour-Over Set',
   'Artisan copper coffee dripper with matching mug. Elevate your morning ritual.',
   65.00, 'Kitchen',
   'https://images.unsplash.com/photo-1495474472287-4d71bcdd2085?w=600&auto=format&fit=crop', 15),
  ('Terracotta Planter',
   'Handmade terracotta pot with drainage hole. Perfect for succulents and herbs.',
   28.00, 'Garden',
   'https://images.unsplash.com/photo-1485955900006-10f4d324d411?w=600&auto=format&fit=crop', 30),
  ('Beeswax Candle Set',
   'Set of 3 hand-poured beeswax candles. Natural honey scent.',
   38.00, 'Living',
   'https://images.unsplash.com/photo-1599598425947-5202edd56fdb?w=600&auto=format&fit=crop', 25),
  ('Bamboo Cutting Board',
   'Eco-friendly bamboo board with juice groove. Antibacterial and durable.',
   42.00, 'Kitchen',
   'https://images.unsplash.com/photo-1618164436241-4473940d1f5c?w=600&auto=format&fit=crop', 18),
  ('Linen Storage Basket',
   'Natural linen basket with leather handles. Woven by artisans in Portugal.',
   55.00, 'Bedroom',
   'https://images.unsplash.com/photo-1558618666-fcd25c85cd64?w=600&auto=format&fit=crop', 10),
  ('Cast Iron Skillet',
   'Pre-seasoned cast iron skillet. Heirloom quality that improves with use.',
   75.00, 'Kitchen',
   'https://images.unsplash.com/photo-1588515724527-074a7a56616c?w=600&auto=format&fit=crop', 7);


-- ── COUPONS ─────────────────────────────────────────────────

INSERT INTO public.coupons (code, type, value, description, min_order, max_uses) VALUES
  ('WELCOME10', 'percent',  10, '10% off your first order',  0,  0),
  ('SAVE20',    'percent',  20, '20% off your entire order', 50, 0),
  ('FREESHIP',  'shipping', 0,  'Free shipping on this order', 0, 0),
  ('FD5OFF',    'fixed',    5,  '$5 off orders over $30',    30, 500);
```

---

## 4. Configure the App

### Supabase Credentials — `.env` file (never edit `config.js` for these)

`js/config.js` contains placeholder tokens, not real values:

```javascript
const SUPABASE_URL      = '%%SUPABASE_URL%%';
const SUPABASE_ANON_KEY = '%%SUPABASE_ANON_KEY%%';
```

`server.py` reads your `.env` file and **injects the real values at request time**, replacing the placeholders before the browser ever sees the file. You never hardcode credentials anywhere in source.

Create your `.env` from the template:

```bash
cp .env.example .env
```

Then open `.env` and fill in your values:

```
SUPABASE_URL=https://your-project-id.supabase.co
SUPABASE_ANON_KEY=your-anon-key-here
```

> **Never commit `.env` to version control.** It is already listed in `.gitignore`.  
> `js/config.js` is safe to commit — it only contains the `%%placeholders%%`, not real keys.

### Admin Emails — `js/config.js` (the only thing you edit here)

Open `js/config.js` and update the `ADMIN_EMAILS` list with the email addresses that should have admin dashboard access:

```javascript
const ADMIN_EMAILS = [
  'admin@fdmarket.com',
  // add more admin emails here
];
```

This is the only value you edit directly in `config.js`. Regular customers who sign up through the store are never on this list and cannot access the admin dashboard.

---

## 5. Create an Admin User

1. In Supabase → **Authentication → Users** → **Add User**
2. Email: `admin@fdmarket.com` (must match an entry in `ADMIN_EMAILS`)
3. Set a secure password
4. Sign in at `/pages/admin-login.html`

Any authenticated user whose email is **not** in `ADMIN_EMAILS` is redirected away from the admin dashboard automatically.

---

## 6. File Structure

```
fd-market/
│
├── landing.html                 # Entry point for new visitors
├── index.html                   # Main store: hero, categories, live product grid
│
├── pages/
│   ├── auth.html                # Sign in / Sign up / Forgot password flow
│   ├── profile.html             # Account overview, stats, settings
│   ├── order-history.html       # Order list with status filters (auth-guarded)
│   ├── order-tracking.html      # Order timeline + real OpenStreetMap geocoded embed
│   ├── reviews.html             # Customer reviews — post, read, delete own
│   ├── search.html              # Search + category/price filters (URL-persistent)
│   ├── product.html             # Product detail: swipeable gallery, reviews, add to cart
│   ├── cart.html                # Shopping cart (localStorage)
│   ├── checkout.html            # 3-step: info → shipping → review + coupon code
│   ├── confirmation.html        # Order confirmed: confetti, item thumbnails, summary
│   ├── admin-login.html         # Admin gate (separate from customer auth)
│   └── admin-dashboard.html     # Admin panel: Products tab + Coupons tab
│
├── js/
│   ├── config.js                # SUPABASE_URL, SUPABASE_ANON_KEY, ADMIN_EMAILS
│   ├── theme.js                 # Dark mode: system-aware, manual toggle, persisted
│   ├── supabase.js              # Shared Supabase client helpers
│   ├── auth.js                  # Auth state, session management, sign-out
│   ├── products.js              # Product fetch, search, cache helpers
│   └── cart.js                  # Cart CRUD (localStorage-backed)
│
├── css/
│   └── styles.css               # Design tokens, dark mode variables, global components
│
├── server.py                    # Local dev server — injects .env into config.js
├── .env.example                 # Credentials template
├── netlify.toml                 # Netlify deployment config
└── vercel.json                  # Vercel deployment config
```

---

## 7. Tables Reference

### `products`

| Column | Type | Notes |
|--------|------|-------|
| `id` | UUID | Primary key, auto-generated |
| `name` | TEXT | Required |
| `description` | TEXT | Optional |
| `price` | DECIMAL(10,2) | Required |
| `category` | TEXT | e.g. Living, Kitchen, Bedroom, Garden |
| `image_url` | TEXT | Primary product image |
| `image_gallery` | JSONB | Array of extra image URLs. Powers the swipeable gallery slider. Default `[]` |
| `stock` | INTEGER | `0` = Out of Stock badge shown |
| `created_at` | TIMESTAMPTZ | Auto-set |

### `reviews`

| Column | Type | Notes |
|--------|------|-------|
| `id` | UUID | Primary key |
| `product_id` | TEXT | References product UUID |
| `user_id` | UUID | References `auth.users` — enables delete-own-review |
| `user_name` | TEXT | Display name captured at time of posting |
| `rating` | INTEGER | 1–5, enforced by CHECK constraint |
| `title` | TEXT | Optional headline |
| `body` | TEXT | Required review content |
| `verified` | BOOLEAN | Admin can mark purchases as verified |
| `created_at` | TIMESTAMPTZ | Auto-set |

### `coupons`

| Column | Type | Notes |
|--------|------|-------|
| `id` | UUID | Primary key |
| `code` | TEXT | Unique, uppercase. e.g. `WELCOME10` |
| `type` | TEXT | `'percent'` \| `'fixed'` \| `'shipping'` |
| `value` | DECIMAL(10,2) | % or $ amount. Use `0` for free shipping type |
| `description` | TEXT | Shown to shopper at checkout |
| `active` | BOOLEAN | `false` = paused |
| `min_order` | DECIMAL(10,2) | Minimum cart total to apply. `0` = no minimum |
| `max_uses` | INTEGER | Total redemption cap. `0` = unlimited |
| `use_count` | INTEGER | Incremented each redemption via `increment_coupon_use()` RPC |
| `expires_at` | TIMESTAMPTZ | `null` = never expires |
| `created_at` | TIMESTAMPTZ | Auto-set |

### `orders`

| Column | Type | Notes |
|--------|------|-------|
| `id` | UUID | Internal primary key (FK for order_items) |
| `order_id` | TEXT | Display ID shown to customers e.g. `FDM-LX8K2-ABCD` |
| `user_id` | UUID | References `auth.users`. `null` for guest orders |
| `email` | TEXT | Customer email — used to identify guest orders |
| `address` | TEXT | Full delivery address string |
| `subtotal` | DECIMAL(10,2) | Pre-shipping, pre-discount total |
| `shipping` | DECIMAL(10,2) | Shipping cost (`0` = free) |
| `discount` | DECIMAL(10,2) | Amount deducted by coupon |
| `total` | DECIMAL(10,2) | Final charged amount |
| `coupon` | TEXT | Coupon code used, if any |
| `status` | TEXT | `confirmed` \| `processing` \| `shipped` \| `delivered` \| `cancelled` |
| `created_at` | TIMESTAMPTZ | Auto-set |

### `order_items`

| Column | Type | Notes |
|--------|------|-------|
| `id` | UUID | Primary key |
| `order_id` | UUID | FK → `orders.id`. Cascades on delete |
| `product_id` | UUID | Soft reference to `products.id` (nullable — product may be deleted) |
| `name` | TEXT | Product name snapshotted at purchase time |
| `price` | DECIMAL(10,2) | Unit price snapshotted at purchase time |
| `quantity` | INTEGER | Units purchased |
| `image_url` | TEXT | Image snapshotted at purchase time |
| `created_at` | TIMESTAMPTZ | Auto-set |

### `wishlists`

| Column | Type | Notes |
|--------|------|-------|
| `id` | UUID | Primary key |
| `user_id` | UUID | FK → `auth.users`. Cascades on delete |
| `product_id` | UUID | FK → `products.id`. Cascades on delete |
| `created_at` | TIMESTAMPTZ | Auto-set |

> The `UNIQUE(user_id, product_id)` constraint prevents duplicates and enables the frontend to use upsert without checking first.

---

## 8. Admin Dashboard

Located at `/pages/admin-dashboard.html`. Requires a signed-in email that is in `ADMIN_EMAILS`.

### Products Tab
- **Add / Edit / Delete** products via a modal form
- **Multi-image gallery manager** — set primary image URL + up to 8 extra gallery images per product
- Products with gallery extras show a **+n imgs** badge in the table
- **Stock status** — green (in stock) / orange (< 5 left) / red (out of stock)
- **Live search** across name, category, description
- **Realtime** — table auto-refreshes on any Supabase change via Postgres subscription

### Coupons Tab
- **Create** — code, type (% / $ / free shipping), value, min order, max uses, expiry date, description
- **Edit** — full modal pre-populated from the existing record
- **Pause / Activate** — ⏸ / ▶ toggle suspends a code without deleting it
- **Delete** — with confirmation dialog
- **Usage bar** — shows `use_count / max_uses` visually
- **Auto-expiry** — expired coupons show grey "Expired" badge based on `expires_at`
- **Graceful error** — if the `coupons` table doesn't exist yet, a helpful message points to this guide

---

## 9. Coupon System (Checkout)

At checkout, coupons are validated against Supabase with a hardcoded fallback:

1. Shopper enters code → checkout queries `coupons` where `code = X` and `active = true`
2. If Supabase is unavailable or not configured, these built-in codes always work:

| Code | Type | Value | Min Order |
|------|------|-------|-----------|
| `WELCOME10` | Percent | 10% off | None |
| `SAVE20` | Percent | 20% off | $50 |
| `FREESHIP` | Shipping | Free shipping | None |
| `FD5OFF` | Fixed | $5 off | $30 |

To add more codes without touching any code, use **Admin Dashboard → Coupons → New Coupon**. New codes are available at checkout immediately.

---

## 10. Product Image Gallery

The product detail page (`product.html`) supports a swipeable gallery with:
- Dot indicators + scrollable thumbnail strip
- Touch / swipe support on mobile
- Keyboard arrow key navigation
- Image counter badge ("1 / 4")

**To add gallery images to a product:** open the product in the admin dashboard and use the gallery manager to paste extra URLs. They save to the `image_gallery` JSONB column.

Or via SQL directly:

```sql
UPDATE public.products
SET image_gallery = '["https://example.com/angle2.jpg","https://example.com/detail.jpg"]'
WHERE id = 'your-product-uuid-here';
```

If `image_gallery` is empty or absent, the gallery auto-generates cropped variants of `image_url`.

---

## 11. Dark Mode

Managed by `js/theme.js`, loaded in `<head>` on every page to prevent flash of wrong theme.

- **Auto-detects** system preference via `prefers-color-scheme: dark`
- **Manual toggle** — moon/sun icon in the nav bar. Preference saved to localStorage
- **Key:** `fd_theme` → `'dark'` or `'light'`

Tokens are defined in `styles.css` under `:root` (light) and `[data-theme="dark"]` (dark).

---

## 12. LocalStorage Keys

| Key | Used By | Content | Backend? |
|-----|---------|---------|----------|
| `fd_market_cart` | Cart, Checkout, Product | Array of cart item objects | ✗ Still localStorage |
| `fd_market_orders` | Order History, Tracking | Array of orders — **fallback only** for guests | ✓ Migrated to `orders` + `order_items` tables |
| `fd_last_order` | Confirmation page | Most recent order for the thank-you screen | ✓ Confirmation now queries Supabase as backup |
| `fd_wishlist` | Product, Wishlist, Profile | Array of saved product stubs — **cache only** for signed-in users | ✓ Migrated to `wishlists` table |
| `fd_wishlist_count` | *(dead code — nothing reads this)* | Cached wishlist count | — Can be deleted |
| `fd_theme` | All pages via theme.js | `'dark'` or `'light'` | ✗ Device preference — stays local |

**Migration summary:** Signed-in users now have their orders and wishlist stored in Supabase and accessible from any device. localStorage is kept as a write-through cache and offline fallback throughout.

---

## 13. Landing Page

`landing.html` is the branded entry point for new visitors — separate from the store (`index.html`).

**What it includes:**
- Branded loading screen with embedded FD Market logo (base64, zero network dependency)
- Animated gradient mesh hero that matches the store's visual identity
- Floating product showcase cards (pure CSS + Material Icons — no external images)
- Features, values, testimonials, and a final CTA section with the `WELCOME10` promo code
- Full dark mode support, scroll-reveal animations, and animated stat counters

**To show live products from Supabase on the landing page**, uncomment the `loadFeaturedProducts()` block at the bottom of `landing.html` after filling in `js/config.js`.

---

## 14. Running Locally

`server.py` is the local dev server. It reads your `.env` and injects `SUPABASE_URL` and `SUPABASE_ANON_KEY` into `js/config.js` at request time — replacing the `%%placeholders%%` before the browser sees the file. No credentials ever touch source code.

### Step 1 — Create your `.env`
```bash
cp .env.example .env
```
Edit `.env` with your real values:
```
SUPABASE_URL=https://your-project-id.supabase.co
SUPABASE_ANON_KEY=your-anon-key-here
```

### Step 2 — Start the dev server
```bash
python3 server.py
# Custom port:
python3 server.py 3000
```

The server prints confirmation of what it loaded:
```
🚀 FD Market running at http://localhost:8080
   SUPABASE_URL      = https://your-project.supabase.co
   SUPABASE_ANON_KEY = ********************...
```

### Step 3 — Open in browser
```
http://localhost:8080              # landing page (new visitor entry)
http://localhost:8080/index.html   # store homepage
```

> **Termux / Android:** `python3` is usually available. If not: `pkg install python`

---

## 15. Deploying to Netlify or Vercel

Both config files are included (`netlify.toml`, `vercel.json`). Set credentials as environment variables in the platform:

| Variable | Value |
|----------|-------|
| `SUPABASE_URL` | Your Supabase project URL |
| `SUPABASE_ANON_KEY` | Your Supabase anon public key |

**Netlify:** Project → Site Settings → Environment Variables  
**Vercel:** Project → Settings → Environment Variables

At build time, `build.js` runs automatically (via `netlify.toml`'s `command = "node build.js"`) and replaces the `%%placeholders%%` in `js/config.js` with the real values from your environment variables.

### Why the Supabase anon key is safe in browser code

Netlify's secrets scanner will flag `js/config.js` after the build because it contains the injected credentials. The `netlify.toml` already handles this:

```toml
[build.environment]
  SECRETS_SCAN_OMIT_PATHS = "js/config.js"
```

This tells Netlify to skip scanning that one file. This is correct and safe because the Supabase **anon key is a public client-side key by design** — Supabase explicitly intends it to be shipped in browser JavaScript. Security is enforced by the **Row Level Security policies** you set on your tables, not by keeping the key secret. See [Supabase docs on API keys](https://supabase.com/docs/guides/api/api-keys).

Your **service role key** (found in Supabase → Settings → API) is the secret one — never use that in browser code. The anon key used here is not that.

---

## 16. Required Supabase Functions (Run After Schema Setup)

Run these in the **Supabase SQL Editor** after completing Step 2. They are called via `.rpc()` from the frontend at checkout time.

### A — `increment_coupon_use`

Atomically increments `use_count` on a coupon each time it is redeemed.

```sql
CREATE OR REPLACE FUNCTION public.increment_coupon_use(coupon_id UUID)
RETURNS void
LANGUAGE plpgsql
SECURITY DEFINER
AS $$
BEGIN
  UPDATE public.coupons
  SET use_count = use_count + 1
  WHERE id = coupon_id;
END;
$$;
```

### B — `decrement_product_stock`

Decrements stock for a product when an order is placed. Floored at 0 — stock can never go negative.

```sql
CREATE OR REPLACE FUNCTION public.decrement_product_stock(product_id UUID, qty INTEGER)
RETURNS void
LANGUAGE plpgsql
SECURITY DEFINER
AS $$
BEGIN
  UPDATE public.products
  SET stock = GREATEST(0, stock - qty)
  WHERE id = product_id;
END;
$$;
```

### Grant Execute Permissions

```sql
GRANT EXECUTE ON FUNCTION public.increment_coupon_use(UUID)            TO anon, authenticated;
GRANT EXECUTE ON FUNCTION public.decrement_product_stock(UUID, INTEGER) TO anon, authenticated;
```

> **Why `SECURITY DEFINER`?** Both functions run with the owner's privileges rather than the caller's, so the anon/authenticated roles can trigger these updates without needing direct `UPDATE` permission on the underlying columns — keeping RLS policies tight.

---
