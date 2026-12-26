\# Twiggy Genie Architecture



\## System Flow

&#x20;   \[React Genie UI] --> \[FastAPI /api/\*] --> \[Commerce \& Guardrails] --> \[SQLite DB]

&#x20;                             |

&#x20;   \[External MCP Client] --> \[/mcp (Streamable HTTP, Bearer Auth)] -----|



\## Data Model

\- User: id, email, password\_hash, city, address, diet, allergens, budget

\- Restaurant: id, name, city, cuisine, description, lat, lng, rating, open\_hours, is\_open, price\_band

\- Dish: id, restaurant\_id, name, veg\_type, jain\_friendly, spice\_level, allergens, price, prep\_minutes, rating

\- CartItem: id, user\_id, restaurant\_id, dish\_id, quantity

\- OrderConfirmation: id (UUID), user\_id, total\_amount, requires\_high\_value\_ack, expires\_at, used

\- Order: id, user\_id, restaurant\_id, items, total\_amount, cancelled, placed\_at



\## Key Design Trade-offs

1\. Code-level Guardrails over Prompt-only Rules: Diet, allergen, closed-restaurant, single-restaurant cart, and `confirmation\_id` checks run inside `guardrails.py` / `commerce.py` before any DB write so prompt injections in restaurant descriptions cannot bypass them.

2\. One-time `confirmation\_id` Lock: `place\_order` requires an unused, unexpired UUID created by `preview\_order`, ensuring the agent cannot silently place an order or replay a previous confirmation.

3\. Time-based Order Lifecycle: Order status (`PLACED -> ACCEPTED -> PREPARING -> OUT\_FOR\_DELIVERY -> DELIVERED`) is computed dynamically from `placed\_at` elapsed time—zero background worker overhead on free-tier hosting.

4\. Shared Service Layer: REST (`/api/\*`), Genie (`/api/chat`), and MCP (`/mcp`) all call `commerce.py`, guaranteeing identical validation rules across every client.

