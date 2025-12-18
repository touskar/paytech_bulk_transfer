import requests
from enum import Enum
from typing import Optional, Union, Literal, List
from dataclasses import dataclass
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed


@dataclass
class Receiver:
    """Single receiver for bulk transfer."""
    destination_number: str
    service: "PaymentMethod"
    amount: int
    external_id: str


@dataclass
class ReceiverResult:
    """Result for a single receiver in bulk transfer."""
    external_id: str
    success: bool
    message: str
    transfer: Optional["RawTransferData"] = None


@dataclass
class BulkTransferResponse:
    """Response for bulk transfer containing results for each receiver."""
    results: List["ReceiverResult"]

    @property
    def all_success(self) -> bool:
        return all(r.success for r in self.results)

    @property
    def successful(self) -> List["ReceiverResult"]:
        return [r for r in self.results if r.success]

    @property
    def failed(self) -> List["ReceiverResult"]:
        return [r for r in self.results if not r.success]


@dataclass
class RawTransferData:
    """Raw transfer data from API response."""
    created_at: str
    token_transfer: str
    external_id: str
    callback_url: str
    id_transfer: str
    amount: int
    amount_xof: int
    service_items_id: str
    service_name: str
    state: str
    destination_number: str
    fee_percent: float
    validate_at: Optional[str] = None
    failed_at: Optional[str] = None
    rejected_at: Optional[str] = None

    @classmethod
    def from_dict(cls, data: dict) -> "RawTransferData":
        return cls(
            created_at=data["created_at"],
            token_transfer=data["token_transfer"],
            external_id=data["external_id"],
            callback_url=data["callback_url"],
            id_transfer=data["id_transfer"],
            amount=data["amount"],
            amount_xof=data["amount_xof"],
            service_items_id=data["service_items_id"],
            service_name=data["service_name"],
            state=data["state"],
            destination_number=data["destination_number"],
            fee_percent=data["fee_percent"],
            validate_at=data.get("validate_at"),
            failed_at=data.get("failed_at"),
            rejected_at=data.get("rejected_at"),
        )


@dataclass
class RawSuccessResponse:
    """Raw API response when transfer succeeds (success=1)."""
    success: Literal[1]
    message: str
    transfer: RawTransferData

    @classmethod
    def from_dict(cls, data: dict) -> "RawSuccessResponse":
        return cls(
            success=1,
            message=data["message"],
            transfer=RawTransferData.from_dict(data["transfer"]),
        )


@dataclass
class RawErrorResponse:
    """Raw API response when transfer fails (success=-1 or 0)."""
    success: int  # -1 or 0
    message: str

    @classmethod
    def from_dict(cls, data: dict) -> "RawErrorResponse":
        return cls(
            success=data["success"],
            message=data["message"],
        )


# Union type for raw API response
RawApiResponse = Union[RawSuccessResponse, RawErrorResponse]


def parse_raw_response(data: dict) -> RawApiResponse:
    """Parse raw API response into typed class."""
    if data.get("success") == 1:
        return RawSuccessResponse.from_dict(data)
    return RawErrorResponse.from_dict(data)


class PaymentMethod(Enum):
    # Senegal
    ORANGE_MONEY_SN = "Orange Money Senegal"
    WAVE_SN = "Wave Senegal"
    WIZALL_SN = "Wizall Money"
    FREE_MONEY_SN = "Free Money"

    # Côte d'Ivoire
    ORANGE_MONEY_CI = "Orange Money CI"
    MTN_MONEY_CI = "Mtn Money CI"
    MOOV_MONEY_CI = "Moov Money CI"
    WAVE_CI = "Wave CI"

    # Mali
    ORANGE_MONEY_ML = "Orange Money ML"
    MOOV_MONEY_ML = "Moov Money ML"

    # Bénin
    MOOV_MONEY_BJ = "Moov Money BJ"
    MTN_MONEY_BJ = "Mtn Money BJ"


class TransferState(Enum):
    PENDING = "pending"
    VALIDATED = "validated"
    FAILED = "failed"
    REJECTED = "rejected"


@dataclass
class Transfer:
    created_at: datetime
    token_transfer: str
    id_transfer: str
    amount: int
    amount_xof: int
    service_items_id: str
    service_name: str
    state: TransferState
    destination_number: str
    fee_percent: float
    validate_at: Optional[datetime] = None
    failed_at: Optional[datetime] = None
    rejected_at: Optional[datetime] = None


@dataclass
class ApiResponse:
    success: bool
    message: str
    data: Optional[Transfer] = None

    @classmethod
    def from_dict(cls, response: dict) -> "ApiResponse":
        # API returns 1 for success, -1 or 0 for failure
        raw_success = response.get("success", 0)
        success = raw_success == 1
        message = response.get("message", "")

        data = None
        if "transfer" in response and response["transfer"]:
            t = response["transfer"]
            data = Transfer(
                created_at=datetime.fromisoformat(t["created_at"].replace("Z", "+00:00")),
                token_transfer=t["token_transfer"],
                id_transfer=t["id_transfer"],
                amount=t["amount"],
                amount_xof=t["amount_xof"],
                service_items_id=t["service_items_id"],
                service_name=t["service_name"],
                state=TransferState(t["state"]),
                destination_number=t["destination_number"],
                fee_percent=t["fee_percent"],
                validate_at=datetime.fromisoformat(t["validate_at"].replace("Z", "+00:00")) if t.get(
                    "validate_at") else None,
                failed_at=datetime.fromisoformat(t["failed_at"].replace("Z", "+00:00")) if t.get("failed_at") else None,
                rejected_at=datetime.fromisoformat(t["rejected_at"].replace("Z", "+00:00")) if t.get(
                    "rejected_at") else None,
            )

        return cls(success=success, message=message, data=data)

    def to_dict(self) -> dict:
        result = {
            "success": self.success,
            "message": self.message,
            "data": None
        }

        if self.data:
            result["data"] = {
                "created_at": self.data.created_at.isoformat(),
                "token_transfer": self.data.token_transfer,
                "id_transfer": self.data.id_transfer,
                "amount": self.data.amount,
                "amount_xof": self.data.amount_xof,
                "service_items_id": self.data.service_items_id,
                "service_name": self.data.service_name,
                "state": self.data.state.value,
                "destination_number": self.data.destination_number,
                "fee_percent": self.data.fee_percent,
                "validate_at": self.data.validate_at.isoformat() if self.data.validate_at else None,
                "failed_at": self.data.failed_at.isoformat() if self.data.failed_at else None,
                "rejected_at": self.data.rejected_at.isoformat() if self.data.rejected_at else None,
            }

        return result


def transfer_fund(
        amount: int,
        destination_number: str,
        service: PaymentMethod,
        callback_url: str,
        external_id: str,
        api_key: str,
        api_secret: str
) -> ApiResponse:
    """
    Transfer funds via PayTech API.
    """
    url = "https://paytech.sn/api/transfer/transferFund"

    headers = {
        "API_KEY": api_key,
        "API_SECRET": api_secret,
        "Content-Type": "application/json"
    }

    payload = {
        "amount": amount,
        "destination_number": destination_number,
        "service": service.value,
        "callback_url": callback_url,
        "external_id": external_id
    }

    response = requests.post(url, json=payload, headers=headers)
    return ApiResponse.from_dict(response.json())


def transfer_fund_raw(
        amount: int,
        destination_number: str,
        service: PaymentMethod,
        callback_url: str,
        external_id: str,
        api_key: str,
        api_secret: str
) -> RawApiResponse:
    """
    Transfer funds via PayTech API. Returns raw typed response.

    Returns:
        RawSuccessResponse if success=1
        RawErrorResponse if success=-1 or 0
    """
    url = "https://paytech.sn/api/transfer/transferFund"

    headers = {
        "API_KEY": api_key,
        "API_SECRET": api_secret,
        "Content-Type": "application/json"
    }

    payload = {
        "amount": amount,
        "destination_number": destination_number,
        "service": service.value,
        "callback_url": callback_url,
        "external_id": external_id
    }

    response = requests.post(url, json=payload, headers=headers)
    return parse_raw_response(response.json())


def transfer_fund_bulk(
        receivers: List[Receiver],
        callback_url: str,
        api_key: str,
        api_secret: str,
        max_concurrency: int = 5
) -> BulkTransferResponse:
    """
    Transfer funds to multiple receivers in parallel.

    Args:
        receivers: List of Receiver objects with destination_number, service, amount, external_id
        callback_url: Webhook URL for callbacks
        api_key: PayTech API key
        api_secret: PayTech API secret
        max_concurrency: Maximum number of concurrent API calls (default: 5)

    Returns:
        BulkTransferResponse with results for each receiver (includes external_id)
    """
    url = "https://paytech.sn/api/transfer/transferFund"

    headers = {
        "API_KEY": api_key,
        "API_SECRET": api_secret,
        "Content-Type": "application/json"
    }

    def process_receiver(receiver: Receiver) -> ReceiverResult:
        payload = {
            "amount": receiver.amount,
            "destination_number": receiver.destination_number,
            "service": receiver.service.value,
            "callback_url": callback_url,
            "external_id": receiver.external_id
        }

        try:
            response = requests.post(url, json=payload, headers=headers)
            data = response.json()

            if data.get("success") == 1:
                return ReceiverResult(
                    external_id=receiver.external_id,
                    success=True,
                    message=data["message"],
                    transfer=RawTransferData.from_dict(data["transfer"])
                )
            else:
                return ReceiverResult(
                    external_id=receiver.external_id,
                    success=False,
                    message=data.get("message", "Unknown error"),
                    transfer=None
                )
        except Exception as e:
            return ReceiverResult(
                external_id=receiver.external_id,
                success=False,
                message=str(e),
                transfer=None
            )

    results: List[ReceiverResult] = []

    with ThreadPoolExecutor(max_workers=max_concurrency) as executor:
        future_to_receiver = {
            executor.submit(process_receiver, receiver): receiver
            for receiver in receivers
        }

        for future in as_completed(future_to_receiver):
            results.append(future.result())

    return BulkTransferResponse(results=results)