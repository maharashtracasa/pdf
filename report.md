## PDF Generation Service

### Base URL
- Production (Render): `https://assignment-g6y3.onrender.com`
- Health check: `GET /health` → `{"status":"healthy"}`

### Endpoint
- `POST /generate-pdf`
- Headers: `Content-Type: application/json`
- Response: `200 OK` with PDF (`application/pdf`, attachment `statement.pdf`). On validation errors returns `400` with `{"error": "..."};` on compilation issues `500`.

### Sample Request (curl)
```bash
curl -X POST \
  -H "Content-Type: application/json" \
  -d @mock_data.json \
  -o statement.pdf \
  https://assignment-g6y3.onrender.com/generate-pdf
```

### Payload Schema (all required)
- `account_details`: `account_no`, `open_date`, `account_type`, `nominee_name`, `mode_of_operation`, `total_balance`, `mab_required`, `available_balance`, `mab_maintained`, `primary_gstin`, `account_holder_names`
- `customer_details`: `name`, `cif_number`, `mobile`, `email`, `kyc_compiled`, `kyc_expiry_date`, `ckyc_id`, `primary_id_type`, `date_of_birth`, `statement_date`, `address`
- `branch_details`: `branch_no`, `branch_name`, `phone_no`, `ifsc`, `email`, `gstin`, `address`
- `transactions`: array of objects with `sr_no`, `date`, `particulars`, `reference_no`, `debit`, `credit`, `balance`, `channel`
- `summary`: `total_transaction_count`, `opening_balance`, `total_debit_count`, `total_debit_amount`, `total_credit_count`, `total_credit_amount`, `closing_balance`
- `bank_info`: `ho_address`, `tagline`
- `contact_info`: `toll_free_number`, `website`
- `social_media`: `twitter`, `whatsapp`, `linkedin`, `pinterest`, `facebook`, `youtube`, `instagram`

### Notes
- Escape is handled server-side for LaTeX, but provide strings without TeX markup.
- If XeLaTeX exits non-zero but produces a PDF (common with rerun warnings), the service still returns 200 with the file.
- Example payload is in `mock_data.json` at the repo root.
