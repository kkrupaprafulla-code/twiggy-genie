# Twiggy Genie Architecture

## System Flow

- **React Genie UI** -> **FastAPI (`/api/*`)** -> **Commerce & Guardrails** -> **SQLite DB**
- **External MCP Client** -> **Streamable HTTP (`/mcp`, Bearer Auth)** -> **Shared Commerce Service Layer**

## Data Model

- **User:** `id`, `email`, `password_hash`, `city`, `address`, `diet`, `allergens`, `budget`
- **Restaurant:** `id`, `name`, `city`, `cuisine`, `description`, `lat`, `lng`, `rating`, `open_hours`, `is_open`, `price_band`
- **Dish:** `id`, `restaurant_id`, `name`, `veg_type`, `jain_friendly`, `spice_level`, `allergens`, `price`, `prep_minutes`, `rating`
- **CartItem:** `id`, `user_id`, `restaurant_id`, `dish_id`, `quantity`
- **OrderConfirmation:** `id` (UUID), `user_id`, `total_amount`, `requires_high_value_ack`, `expires_at`, `used`
- **Order:** `id`, `user_id`, `restaurant_id`, `items`, `total_amount`, `cancelled`, `placed_at`

## Key Design Trade-offs

1. **Code-level guardrails over prompt-only rules:** Diet, allergen, closed-restaurant, single-restaurant cart, and confirmation checks run in `guardrails.py` and `commerce.py` before any database write so injected restaurant descriptions cannot bypass them.
2. **One-time confirmation ID lock:** `place_order` requires an unused, unexpired UUID issued by `preview_order`, preventing silent checkout or replay.
3. **Time-based order lifecycle:** Statuses (`PLACED` -> `ACCEPTED` -> `PREPARING` -> `OUT_FOR_DELIVERY` -> `DELIVERED`) derive from elapsed time since `placed_at`, avoiding background workers on free hosting.
4. **Shared service layer:** REST (`/api/*`), Genie (`/api/chat`), and MCP (`/mcp`) all call `commerce.py` for identical validation.