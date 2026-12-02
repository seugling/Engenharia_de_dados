# PA3 — Personal data inventory

Inventory of **every field** in the three raw sources named in Task 1:
`raw.orders`, `raw.customers`, and `raw.seller_profiles`.

Classification is exclusive: each field is exactly one of `identifier`,
`quasi-identifier`, or `non-personal`.

| Class | Meaning used here |
| --- | --- |
| `identifier` | Directly names or uniquely keys a natural person or a seller contact (IDs, email, phone). |
| `quasi-identifier` | Does not name a person alone, but can re-identify when combined (location, precise timestamps). |
| `non-personal` | Operational or commercial attribute that is not about a person. |

**Kept** means the field (or a protected form of it) is allowed in analytical marts.
Purpose and retention apply only to kept fields. Dropped fields stay in the raw
layer for a short replay window and are never copied into marts.

Retention:

- **Raw replay:** 90 days, then delete or re-extract.
- **Mart analytics:** 24 months, then aggregate or drop.

---

## `raw.customers` (`olist_customers_dataset.csv`)

| Field | Classification | Kept | Purpose | Retention |
| --- | --- | --- | --- | --- |
| `customer_id` | identifier | yes, **keyed hash only** | Join orders to a customer without storing the source ID | 24 months in marts |
| `customer_unique_id` | identifier | yes, **keyed hash only** | Count repeat buyers without storing the source unique ID | 24 months in marts |
| `customer_zip_code_prefix` | quasi-identifier | no | — | Dropped at transform (raw 90 days only) |
| `customer_city` | quasi-identifier | no | — | Dropped at transform (raw 90 days only) |
| `customer_state` | quasi-identifier | yes, **as coarse region** | Regional sales reporting (UF only) | 24 months in marts |

---

## `raw.orders` (`olist_orders_dataset.csv`)

| Field | Classification | Kept | Purpose | Retention |
| --- | --- | --- | --- | --- |
| `order_id` | identifier | yes | Degenerate grain of `fact_order_item`; link items of the same order | 24 months in marts |
| `customer_id` | identifier | yes, **keyed hash only** | Link the order to `dim_customer_anon` | 24 months in marts |
| `order_status` | non-personal | yes | Fulfilment / status reporting | 24 months in marts |
| `order_purchase_timestamp` | quasi-identifier | yes | Time-series measures (`purchase_ts`, `date_sk`) | 24 months in marts |
| `order_approved_at` | quasi-identifier | no | — | Dropped at transform (raw 90 days only) |
| `order_delivered_carrier_date` | quasi-identifier | no | — | Dropped at transform (raw 90 days only) |
| `order_delivered_customer_date` | quasi-identifier | no | — | Dropped at transform (raw 90 days only) |
| `order_estimated_delivery_date` | quasi-identifier | no | — | Dropped at transform (raw 90 days only) |

The existing mart already keeps purchase time and drops the other four
timestamps. That is unchanged: extra delivery clocks are quasi-identifiers
that analytics does not need.

---

## `raw.seller_profiles` (`json_northmart_seller_profiles.json`)

Flattened in `sql/build_model.sql`. Nested source paths are listed as well.

| Field (nested path) | Raw column | Classification | Kept | Purpose | Retention |
| --- | --- | --- | --- | --- | --- |
| `seller_id` | `seller_id` | identifier | yes | Seller dimension natural key (business counterpart, not a customer) | 24 months in marts |
| `updated_at` | `updated_at` | quasi-identifier | yes | Pick the latest JSON version; audit of the profile | 24 months in marts |
| `profile.tier` | `tier` | non-personal | yes | Seller quality / SLA reporting | 24 months in marts |
| `profile.joined_on` | `joined_on` | quasi-identifier | yes | Tenure reporting | 24 months in marts |
| `contact.email` | `email` | identifier | no | — | Never loaded to marts (raw 90 days only) |
| `contact.phone` | `phone` | identifier | no | — | Never loaded to marts (raw 90 days only) |
| `shipping.carriers` | `carriers` | non-personal | no | — | Not in `dim_seller` (raw 90 days only) |
| `shipping.handling_days` | `handling_days` | non-personal | yes | Logistics SLA reporting | 24 months in marts |

Email and phone are direct contact identifiers. They are flattened into raw
for provenance and **must not** appear in marts. `dim_seller` already omits
them (PA1).

---

## Related free-text (not in the three tables above)

`raw.order_reviews` has `review_comment_title` and `review_comment_message`.
Those are free-text fields that often contain names, addresses, or other
identifiers. They are **not** classified in the table above because they are
not columns of orders, customers, or seller profiles, but they are **not
loaded into marts**. Staging may keep `review_score` and review timestamps
only; there is no review mart.
