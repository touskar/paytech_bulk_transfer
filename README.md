# PayTech Bulk Transfer

Python wrapper for PayTech transfer API with parallel bulk transfers.

## Installation

```bash
pip install requests
```

## Usage

```python
from transfer_money import transfer_fund_bulk, PaymentMethod, Receiver

receivers = [
    Receiver(
        destination_number="77XXXXXXX",
        service=PaymentMethod.WAVE_SN,
        amount=100,
        external_id="ORDER_123"  # Your order/transaction ID
    ),
    Receiver(
        destination_number="77XXXXXXX",
        service=PaymentMethod.WAVE_SN,
        amount=500,
        external_id="ORDER_456"
    ),
]

result = transfer_fund_bulk(
    receivers=receivers,
    callback_url="https://your-webhook.com/callback",
    api_key="YOUR_API_KEY",
    api_secret="YOUR_API_SECRET",
    max_concurrency=5  # Process up to 5 transfers in parallel
)

for r in result.results:
    if r.success:
        # Update DB: status = 'pending' (wait for callback)
        print(f"[OK] {r.external_id} -> {r.transfer.id_transfer}")
    else:
        # Update DB: status = 'failed'
        print(f"[FAIL] {r.external_id}: {r.message}")
```

## Available Payment Methods

| Country | Service | Enum |
|---------|---------|------|
| Senegal | Orange Money | `PaymentMethod.ORANGE_MONEY_SN` |
| Senegal | Wave | `PaymentMethod.WAVE_SN` |
| Senegal | Free Money | `PaymentMethod.FREE_MONEY_SN` |
| Senegal | Wizall | `PaymentMethod.WIZALL_SN` |
| Côte d'Ivoire | Orange Money | `PaymentMethod.ORANGE_MONEY_CI` |
| Côte d'Ivoire | MTN Money | `PaymentMethod.MTN_MONEY_CI` |
| Côte d'Ivoire | Moov Money | `PaymentMethod.MOOV_MONEY_CI` |
| Côte d'Ivoire | Wave | `PaymentMethod.WAVE_CI` |
| Mali | Orange Money | `PaymentMethod.ORANGE_MONEY_ML` |
| Mali | Moov Money | `PaymentMethod.MOOV_MONEY_ML` |
| Bénin | Moov Money | `PaymentMethod.MOOV_MONEY_BJ` |
| Bénin | MTN Money | `PaymentMethod.MTN_MONEY_BJ` |

## API Response

### Success

```json
{
  "external_id": "ORDER_123",
  "success": true,
  "message": "Votre transfer est en cours de traitement",
  "transfer": {
    "id_transfer": "PYT-DEPOT-EEY3KPMJBUYR07",
    "token_transfer": "PYT-TRANS-EEY3KPMJBUYR08",
    "amount": 100,
    "state": "pending",
    "destination_number": "77XXXXXXX",
    "service_name": "Wave Senegal",
    "external_id": "ORDER_123"
  }
}
```

### Error

```json
{
  "external_id": "ORDER_456",
  "success": false,
  "message": "Vous ne pouvez pas effectuer un transfer avec un montant inferieur à 100 FCFA",
  "transfer": null
}
```

## Callback Responses

After `pending` state, PayTech sends a callback to your `callback_url` with the final status.

### Callback: transfer_success

```json
{
  "type_event": "transfer_success",
  "created_at": "2024-03-28T02:08:40.000Z",
  "external_id": "ORDER_123",
  "token_transfer": null,
  "id_transfer": "PYT-DEPOT-2QV4WGSULUALINQ8",
  "amount": 500,
  "amount_xof": 500,
  "service_items_id": "WAVE_SN_API_CASH_IN",
  "service_name": "Wave Senegal",
  "state": "validated",
  "destination_number": "77XXXXXXX",
  "validate_at": "2024-03-28T03:37:12.000Z",
  "failed_at": null,
  "fee_percent": 1,
  "rejected_at": null,
  "api_key_sha256": "<SHA256_HASH_OF_YOUR_API_KEY>",
  "api_secret_sha256": "<SHA256_HASH_OF_YOUR_API_SECRET>"
}
```

### Callback: transfer_failed

```json
{
  "type_event": "transfer_failed",
  "created_at": "2024-03-28T02:08:40.000Z",
  "external_id": "ORDER_456",
  "token_transfer": null,
  "id_transfer": "PYT-DEPOT-2QV4WGSULUALINQ8",
  "amount": 500,
  "amount_xof": 500,
  "service_items_id": "WAVE_SN_API_CASH_IN",
  "service_name": "Wave Senegal",
  "state": "failed",
  "destination_number": "77XXXXXXX",
  "validate_at": "2024-03-28T03:37:12.000Z",
  "failed_at": null,
  "fee_percent": 1,
  "rejected_at": "2024-03-28T03:37:43.000Z",
  "api_key_sha256": "<SHA256_HASH_OF_YOUR_API_KEY>",
  "api_secret_sha256": "<SHA256_HASH_OF_YOUR_API_SECRET>"
}
```

## Transfer States

| State | Description |
|-------|-------------|
| `pending` | Transfer initiated, waiting for processing |
| `validated` | Transfer completed successfully |
| `failed` | Transfer failed |
| `rejected` | Transfer rejected |

## Important Notes

- Minimum amount: **100 FCFA**
- Use unique `external_id` for each transfer
- Same transaction within 1 minute will be rejected
- Verify callback using `api_key_sha256` and `api_secret_sha256`
