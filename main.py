import uuid
import time
from transfer_money import (
    transfer_fund_bulk,
    PaymentMethod,
    Receiver,
)

API_KEY = ""
API_SECRET = ""
CALLBACK_URL = "https://webhook.site/....."

receivers = [
    Receiver(
        destination_number="772457199",
        service=PaymentMethod.WAVE_SN,
        amount=100,
        external_id=f"bulk_{uuid.uuid4().hex[:8]}" #put your trx id here
    ),
    Receiver(
        destination_number="770000000",
        service=PaymentMethod.WAVE_SN,
        amount=100,
        external_id=f"bulk_{uuid.uuid4().hex[:8]}" #put your trx id here
    ),
    Receiver(
        destination_number="772457199",
        service=PaymentMethod.WAVE_SN,
        amount=10,
        external_id=f"bulk_{uuid.uuid4().hex[:8]}" #put your trx id here
    ),
]

start_time = time.time()

bulk_result = transfer_fund_bulk(
    receivers=receivers,
    callback_url=CALLBACK_URL,
    api_key=API_KEY,
    api_secret=API_SECRET,
    max_concurrency=20
)

elapsed = time.time() - start_time

print(f"Processed {len(bulk_result.results)} transfers in {elapsed:.2f}s")
print(f"All success: {bulk_result.all_success}")
print(f"Successful: {len(bulk_result.successful)}")
print(f"Failed: {len(bulk_result.failed)}")
print()

# external_id is jubo id
for r in bulk_result.results:
    if r.success:
        #Transaction.where(id, r.external_id).update(status='sent_wait_callback')
        print(f"[OK] {r.external_id} -> {r.transfer.destination_number}: {r.transfer.id_transfer}, {r.transfer.state}")
    else:
        # Transaction.where(id, r.external_id).update(status='failed')
        print(f"[FAIL] {r.external_id}: {r.message}")
