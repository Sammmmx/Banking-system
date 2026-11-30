from decimal import Decimal

from bank.accounts import Account


class Customer:
    """COMPOSITION: a customer *has* accounts (it isn't a kind of account)."""

    def __init__(self, customer_id: int, name: str):
        if not name.strip():
            raise ValueError("name cannot be blank")
        self.customer_id = customer_id
        self.name = name.strip()
        self._accounts: list[Account] = []

    def add_account(self, account: Account) -> None:
        self._accounts.append(account)

    @property
    def accounts(self) -> tuple[Account, ...]:
        return tuple(self._accounts)

    @property
    def total_balance(self) -> Decimal:
        return sum((a.balance for a in self._accounts), Decimal("0.00"))

    def __str__(self) -> str:
        return f"{self.name} (customer {self.customer_id}, {len(self._accounts)} accounts)"
