"""Our own error types.

Raising `InsufficientFundsError` says much more than a vague `ValueError`, and the code that
calls us can catch exactly the problem it knows how to handle.
"""


class BankError(Exception):
    """Base class for every error this package raises on purpose."""


class InvalidAmountError(BankError):
    """The amount is not a usable sum of money (zero, negative, too many decimals, not a number)."""


class InsufficientFundsError(BankError):
    """The account doesn't have enough money for this withdrawal."""


class WithdrawalLimitError(BankError):
    """A savings account has reached its limit of withdrawals for the month."""


class AccountNotFoundError(BankError):
    """No account has that number."""


class CustomerNotFoundError(BankError):
    """No customer has that ID."""
