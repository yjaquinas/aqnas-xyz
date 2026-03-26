# AQNAS

Hunt problems. Forge solutions. Land the strike.

AQNAS finds real-world frustrations and builds focused solutions for them. No meetings. No hand-holding. Problems in, solutions out.

Website: https://aqnas.xyz

## How it works

The site tracks work across three stages:

- **The Hunt** — problems we're looking at right now
- **The Forge** — solutions being built
- **The Strike** — problems solved and shipped

## Problems on the radar

### The jargon wall
You run a business. Your dev team sends updates full of jargon and ticket numbers. You have ten seconds — you need a scoreboard, not a lab report.

### The price tag trap
You run a showroom. Every price change means peeling off stickers and slapping on new ones. Customers browse, walk out, and buy online. Your foot traffic is a revolving door — and nothing is making them stay.

**Background:** Met with a showroom owner who needs a digital layer for physical retail — QR codes on price tags linking to product pages (prices update instantly), mobile checkout so customers pay on their phones without leaving, inventory sync with systems like Sellmate / Sabangnet / EasyAdmin, and review aggregation. Existing platforms like Cafe24 don't solve the offline-to-digital showroom problem. Key hurdles: customer education and building an admin system for store owners to manage products.

## Run locally

```sh
sh run.sh
```

Opens a local server (Python `http.server`) at `localhost:8000`.

## Tech

Static site — no build step, no dependencies.

- `index.html` — page structure
- `style.css` — design system (BEM, CSS custom properties)
- `main.js` — scroll reveal + nav behavior
