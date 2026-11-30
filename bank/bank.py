from decimal import Decimal
from itertools import count

from bank.accounts import Account, CheckingAccount, SavingsAccount
from bank.customer import Customer
from bank.exceptions import AccountNotFoundError, BankError, CustomerNotFoundError
from bank.money import AmountLike, positive_money


class Bank:
    """Ties everything together: it has customers, and the customers have accounts."""

    def __init__(self, name: str):
        self.name = name
        self._customers: dict[int, Customer] = {}
        self._accounts: dict[str, Account] = {}  # account number -> account, for quick lookup
        self._next_customer_id = count(1)  # 1, 2, 3, ...
        self._next_account_number = count(1)

    # ---- customers and accounts ----

    def add_customer(self, name: str) -> Customer:
        customer = Customer(next(self._next_customer_id), name)
        self._customers[customer.customer_id] = customer
        return customer

    def get_customer(self, customer_id: int) -> Customer:
        try:
            return self._customers[customer_id]
        except KeyError:
            raise CustomerNotFoundError(f"no customer with ID {customer_id}") from None

    def open_savings(
        self, customer_id: int, opening_balance: AmountLike = 0, **options
    ) -> SavingsAccount:
        customer = self.get_customer(customer_id)
        account = SavingsAccount(self._new_number(), customer.name, opening_balance, **options)
        return self._register(customer, account)

    def open_checking(
        self, customer_id: int, opening_balance: AmountLike = 0, **options
    ) -> CheckingAccount:
        customer = self.get_customer(customer_id)
        account = CheckingAccount(self._new_number(), customer.name, opening_balance, **options)
        return self._register(customer, account)

    def get_account(self, account_number: str) -> Account:
        try:
            return self._accounts[account_number]
        except KeyError:
            raise AccountNotFoundError(f"no account {account_number}") from None

    # ---- things the bank does ----

    def transfer(self, from_number: str, to_number: str, amount: AmountLike) -> None:
        """Move money between two accounts, all or nothing."""
        if from_number == to_number:
            raise BankError("cannot transfer to the same account")
        # Look everything up and check the amount BEFORE moving any money, so a bad
        # request can't leave the bank half-finished.
        source = self.get_account(from_number)
        target = self.get_account(to_number)
        amount = positive_money(amount)

        source.withdraw(amount, f"Transfer to {to_number}")  # may raise: then nothing has changed
        target.deposit(amount, f"Transfer from {from_number}")

    def apply_month_end(self) -> None:
        """POLYMORPHISM: the same call does something different for each account type.

        There is no `if savings ... elif checking ...` here. Each account knows what
        month end means for itself, so a new account type needs no change to this method.
        """
        for account in self._accounts.values():
            account.apply_month_end()

    @property
    def total_deposits(self) -> Decimal:
        return sum((a.balance for a in self._accounts.values()), Decimal("0.00"))

    # ---- helpers ----

    def _new_number(self) -> str:
        return f"ACC-{next(self._next_account_number):04d}"

    def _register(self, customer: Customer, account):
        customer.add_account(account)
        self._accounts[account.account_number] = account
        return account
