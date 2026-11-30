from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal


@dataclass(frozen=True)
class Transaction:
    """One line in an account's history.

    `frozen=True` makes it read-only. History is a record of what happened, so once a
    transaction exists nobody should be able to edit it.
    """

    kind: str  # "deposit", "withdrawal", "interest" or "fee"
    amount: Decimal
    balance_after: Decimal
    description: str = ""
    timestamp: datetime = field(default_factory=lambda: datetime.now(UTC))
