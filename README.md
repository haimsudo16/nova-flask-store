git commit -m "Fix NOVA shop functionality"# Nova — Flask e-commerce store

Dark-theme storefront: catalog, cart, auth, checkout, order history, and a
floating AI shopping assistant. Backend is Flask + SQLAlchemy + Flask-Login
(SQLite). Frontend is server-rendered Jinja + vanilla JS, animated with GSAP.

## Run it

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
python app.py                   # creates nova.db and seeds demo products automatically
```

Open `http://localhost:5000`. To reseed the catalog from scratch at any time:

```bash
flask --app app.py seed
```

## Demo login

A demo account is created automatically the first time the database is
seeded:

```
Email:    demo@nova.store
Password: Nova@1234
```

Use it to sign in and go straight to checkout, or register your own account
from `/register`.

## Product images

Each seeded product now has an `image_url` pointing at [Lorem Picsum](https://picsum.photos)
— free, license-clear placeholder photography, seeded per product so the
same item always gets the same image. **These are not actual photos of the
products** (Picsum serves general stock photography, not "headphones" or
"backpack" specifically) — they're there so the layout looks and behaves
like a real storefront out of the box. For production, replace `image_url`
per product with real photography (S3/Cloudinary URL, or a local path under
`static/img/`).

## Project layout

```
app.py                  Flask app factory + all routes (catalog, cart, auth, checkout, /api/assistant)
models.py                User, Product, Order, OrderItem (SQLAlchemy)
templates/                Jinja templates (base.html holds nav, footer, AI widget)
static/css/style.css      Design tokens + full dark theme
static/js/main.js         GSAP scroll reveals, cursor glow, AJAX add-to-cart
static/js/ai-character.js AI widget open/close + chat wire-up
```

## One important correction to the brief

You asked for Framer Motion — that's a **React-only** animation library and
has no equivalent in a Jinja/Flask template, so it can't be dropped into this
stack. I used **GSAP + ScrollTrigger** instead, which does the same job
(orchestrated timelines, scroll-triggered reveals, physics-based easing) and
is what's actually used for motion on server-rendered sites. If you want
Framer Motion specifically, the frontend would need to move to React (e.g.
Next.js) with Flask reduced to a JSON API — I can build that version if you'd
rather go that route.

## What's simulated vs. real

- **Payment**: `/checkout` validates and stores a fake card (last 4 digits
  only, no real charge). Wiring in **Stripe Checkout** is the natural next
  step — swap the payment form for `stripe.checkout.Session.create()` and
  handle the webhook to mark `Order.status`.
- **AI character**: `/api/assistant` is a keyword-matching responder, not a
  language model. To make it generative, add a server-side call to the
  Anthropic Messages API from that route (never from `ai-character.js`
  directly — keep the API key server-side) and pass it the product catalog
  as context.

## Advancement notes (things a production version would add next)

1. **Migrations** — introduce Flask-Migrate/Alembic instead of `db.create_all()`
   so schema changes don't require dropping data.
2. **CSRF protection** — add Flask-WTF and `{{ csrf_token() }}` to every form;
   currently there's none, which is fine for a demo, not for production.
3. **Image assets** — product cards currently render a glyph/gradient block;
   swap in real product photography via `Product.image_url` + S3/Cloudinary.
4. **Search** — the current `ILIKE` search is fine at this scale; a real
   catalog would move to Postgres full-text search or a hosted index
   (Algolia/Meilisearch).
5. **Tests** — no test suite yet; start with `pytest` + `Flask-Testing`
   covering cart math, checkout validation, and auth flows.
