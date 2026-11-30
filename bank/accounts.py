"""Bank accounts: one abstract base class and two kinds of account built on it."""

from abc import ABC, abstractmethod
from decimal import ROUND_HALF_EVEN, Decimal, InvalidOperation

from bank.exceptions import InsufficientFundsError, InvalidAmountError, WithdrawalLimitError
from bank.money import CENT, AmountLike, format_money, positive_money, to_money
from bank.transactions import Transaction


class Account(ABC):
    """What every account can do, whatever its type.

    ABSTRACTION: this class can't be created directly (`Account(...)` raises a TypeError),
    because it has abstract methods. It only describes the rules that every kind of account
    must follow. Real accounts are its subclasses.
    """

    account_type = "Account"  # each subclass overrides this

    def __init__(self, account_number: str, owner_name: str, opening_balance: AmountLike = 0):
        if not owner_name.strip():
            raise ValueError("owner_name cannot be blank")
        opening = to_money(opening_balance)
        if opening < 0:
            raise InvalidAmountError("opening balance cannot be negative")

        self._account_number = account_number
        self.owner_name = owner_name.strip()
        # ENCAPSULATION: a leading underscore means "private, use the methods instead".
        # Nothing outside this class should set the balance directly.
        self._balance = Decimal("0.00")
        self._transactions: list[Transaction] = []
        if opening > 0:
            self._balance = opening
            self._record("deposit", opening, "Opening balance")

    # ---- read-only views of private data ----

    @property
    def account_number(self) -> str:
        return self._account_number

    @property
    def balance(self) -> Decimal:
        """Read-only: `account.balance = 5` raises an error. Money moves only via methods."""
        return self._balance

    @property
    def transactions(self) -> tuple[Transaction, ...]:
        """A copy as a tuple, so callers can read the history but not change it."""
        return tuple(self._transactions)

    # ---- things every account does the same way ----

    def deposit(self, amount: AmountLike, description: str = "Deposit") -> Decimal:
        amount = positive_money(amount)
        self._balance += amount
        self._record("deposit", amount, description)
        return self._balance

    def withdraw(self, amount: AmountLike, description: str = "Withdrawal") -> Decimal:
        """Same steps for every account, but each type supplies its own rule in the middle."""
        amount = positive_money(amount)
        self._check_withdrawal(amount)  # <- differs per account type
        self._balance -= amount
        self._record("withdrawal", amount, description)
        return self._balance

    def statement(self) -> str:
        lines = [str(self)]
        for t in self._transactions:
            lines.append(
                f"  {t.kind:<10} {format_money(t.amount):>12} {format_money(t.balance_after):>12}"
                f"  {t.description}"
            )
        return "\n".join(lines)

    # ---- things each kind of account must do in its own way ----

    @abstractmethod
    def _check_withdrawal(self, amount: Decimal) -> None:
        """Raise an error if this withdrawal isn't allowed for this kind of account."""

    @abstractmethod
    def apply_month_end(self) -> None:
        """What happens when the month closes: savings earn interest, checking pays a fee."""

    # ---- helpers ----

    def _record(self, kind: str, amount: Decimal, description: str) -> None:
        self._transactions.append(Transaction(kind, amount, self._balance, description))

    # ---- special ("dunder") methods: how Python prints and compares objects ----

    def __str__(self) -> str:
        return (
            f"{self.account_type} {self._account_number} ({self.owner_name}): "
            f"{format_money(self._balance)}"
        )

    def __repr__(self) -> str:
        return f"{type(self).__name__}({self._account_number!r}, {self.owner_name!r})"

    def __eq__(self, other: object) -> bool:
        # Two accounts are "the same" if they have the same number.
        return isinstance(other, Account) and self._account_number == other._account_number

    def __hash__(self) -> int:
        return hash(self._account_number)


class SavingsAccount(Account):
    """INHERITANCE: gets everything from Account, then adds savings rules.

    - never goes below zero
    - only a few withdrawals per month
    - earns interest at month end
    """

    account_type = "Savings"

    def __init__(
        self,
        account_number: str,
        owner_name: str,
        opening_balance: AmountLike = 0,
        interest_rate: AmountLike = "0.04",  # yearly: 0.04 means 4% a year
        max_withdrawals_per_month: int = 3,
    ):
        super().__init__(account_number, owner_name, opening_balance)  # let Account set up first
        try:
            rate = Decimal(str(interest_rate))
        except InvalidOperation:
            raise ValueError("interest_rate must be a number") from None
        if not 0 <= rate <= 1:
            raise ValueError("interest_rate must be between 0 and 1 (0.04 means 4% a year)")
        self.interest_rate = rate
        self.max_withdrawals_per_month = max_withdrawals_per_month
        self._withdrawals_this_month = 0

    def _check_withdrawal(self, amount: Decimal) -> None:
        if amount > self._balance:
            raise InsufficientFundsError(
                f"cannot withdraw {format_money(amount)}: balance is {format_money(self._balance)}"
            )
        if self._withdrawals_this_month >= self.max_withdrawals_per_month:
            raise WithdrawalLimitError(
                f"limit of {self.max_withdrawals_per_month} withdrawals per month reached"
            )

    def withdraw(self, amount: AmountLike, description: str = "Withdrawal") -> Decimal:
        balance = super().withdraw(amount, description)  # reuse the parent's version...
        self._withdrawals_this_month += 1  # ...then add what's specific to savings
        return balance

    def apply_month_end(self) -> None:
        # Monthly interest = balance x yearly rate / 12, rounded to the nearest cent.
        # ROUND_HALF_EVEN ("banker's rounding") rounds exact halves to the even cent.
        interest = (self._balance * self.interest_rate / 12).quantize(
            CENT, rounding=ROUND_HALF_EVEN
        )
        if interest > 0:
            self._balance += interest
            self._record("interest", interest, "Monthly interest")
        self._withdrawals_this_month = 0  # a new month starts


class CheckingAccount(Account):
    """Everyday account: can go a little below zero (overdraft) but pays a monthly fee."""

    account_type = "Checking"

    def __init__(
        self,
        account_number: str,
        owner_name: str,
        opening_balance: AmountLike = 0,
        overdraft_limit: AmountLike = 100,
        monthly_fee: AmountLike = 5,
    ):
        super().__init__(account_number, owner_name, opening_balance)
        self.overdraft_limit = to_money(overdraft_limit)
        self.monthly_fee = to_money(monthly_fee)
        if self.overdraft_limit < 0 or self.monthly_fee < 0:
            raise ValueError("overdraft_limit and monthly_fee cannot be negative")

    def _check_withdrawal(self, amount: Decimal) -> None:
        if self._balance - amount < -self.overdraft_limit:
            raise InsufficientFundsError(
                f"cannot withdraw {format_money(amount)}: it would pass the "
                f"{format_money(self.overdraft_limit)} overdraft limit"
            )

    def apply_month_end(self) -> None:
        # The fee is charged even if it pushes the balance past the overdraft limit.
        if self.monthly_fee > 0:
            self._balance -= self.monthly_fee
            self._record("fee", self.monthly_fee, "Monthly fee")
