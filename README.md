# Bank Account System

![CI](https://github.com/Sammmmx/bank-account-system/actions/workflows/ci.yml/badge.svg)

Introducing a small bank that runs in the terminal, written in Python. You can open savings and checking accounts, deposit, withdraw, transfer money, and close out the month, which pays interest on savings and charges a fee on checking.

There is no web server and no database on purpose. I wanted the classes to be the whole point.

## What it does

- Open **savings** accounts (earn interest, limited withdrawals, can't go below zero) and **checking** accounts (can overdraw up to a limit, pay a monthly fee)
- Deposit, withdraw and transfer money, with every action recorded in a statement
- Refuse bad requests with clear, specific errors
- Run **month end** for the whole bank with one call

## Where the OOP ideas are

| Idea | Where to look |
|---|---|
| **Abstraction** | `Account` is an abstract base class. You can't create one, only its subclasses. |
| **Inheritance** | `SavingsAccount` and `CheckingAccount` extend `Account` and reuse `deposit` and `withdraw`. |
| **Polymorphism** | `bank.apply_month_end()` calls `apply_month_end()` on every account. Each type does something different, and there is no `if savings ... elif checking` anywhere. |
| **Encapsulation** | The balance is private (`_balance`) and read-only through a property. Money changes only through `deposit`, `withdraw` and month end. |
| **Composition** | A `Bank` has `Customer`s, a `Customer` has `Account`s, an `Account` has `Transaction`s. |
| **`super()`** | `SavingsAccount.withdraw` calls the parent's version, then counts the withdrawal. |
| **Custom exceptions** | `InsufficientFundsError`, `WithdrawalLimitError` and others, all built on `BankError`. |
| **Dunder methods** | `__str__`, `__repr__`, `__eq__`, `__hash__` on `Account`. |
| **Dataclasses** | `Transaction` is a frozen (read-only) dataclass. |

## Files

```
bank/
├── accounts.py       # Account, SavingsAccount, CheckingAccount  <- start here
├── bank.py           # Bank: customers, accounts, transfers, month end
├── customer.py       # Customer
├── transactions.py   # Transaction
├── money.py          # safe handling of money amounts
└── exceptions.py     # the error types
main.py               # a walkthrough you can run
tests/                # 68 tests
```

## Running it

You need Python 3.11 or newer. I tested it on 3.12.

```bash
git clone https://github.com/Sammmmx/bank-account-system.git
cd bank-account-system
python main.py
```

It prints this:

```
== Accounts opened ==
  Savings ACC-0001 (Alice): $1,000.00
  Checking ACC-0002 (Alice): $200.00
  Checking ACC-0003 (Bob): $50.00

== Normal transactions ==
  Transferred $300.00 from Alice's savings to Bob's checking

== Things the bank refuses ==
  withdraw $5,000 from savings: InsufficientFundsError: cannot withdraw $5,000.00: balance is $950.50
  withdraw -$10: InvalidAmountError: amount must be greater than zero
  deposit $10.999: InvalidAmountError: '10.999' has more than 2 decimal places
  overdraw Bob past his $100 limit: InsufficientFundsError: cannot withdraw $500.00: it would pass the $100.00 overdraft limit
  transfer to an account that doesn't exist: AccountNotFoundError: no account ACC-9999

== Savings only allows 3 withdrawals a month ==
  WithdrawalLimitError: limit of 3 withdrawals per month reached

== Month end: one call, different effects for each account type ==
  Savings ACC-0001 (Alice): $935.15
  Checking ACC-0002 (Alice): $115.00
  Checking ACC-0003 (Bob): $345.00

== Alice's savings statement ==
Savings ACC-0001 (Alice): $935.15
  deposit       $1,000.00    $1,000.00  Opening balance
  deposit         $250.50    $1,250.50  Salary bonus
  withdrawal      $300.00      $950.50  Transfer to ACC-0003
  withdrawal       $10.00      $940.50  Withdrawal
  withdrawal       $10.00      $930.50  Withdrawal
  interest          $4.65      $935.15  Monthly interest

Alice's total across her accounts: $1,050.15
Total held by the bank:            $1,395.15
```

To run the tests:

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
pytest
```

```

## Explaining Certain Functionalities 

- **Money is a `Decimal`, never a `float`.** `0.1 + 0.2` is `0.30000000000000004` with floats. A bank can't lose cents to that, and a test checks the sums come out exact.
- **Extra decimal places are rejected, not rounded.** `deposit("10.999")` is more likely a typo than a request, so it raises an error instead of guessing.
- **Interest uses banker's rounding** (`ROUND_HALF_EVEN`), where an exact half goes to the even cent. That is the standard way to avoid a small upward bias over many accounts.
- **A transfer is all or nothing.** It looks up both accounts and checks the amount first, and only then moves money. A refused transfer leaves both balances and both histories untouched, and a test covers it.
- **A failed withdrawal doesn't use up a savings account's monthly allowance.**
- **Each account type keeps its own rules.** Adding a new account type means adding one class, and the `Bank` code doesn't change.

## Tests

`pytest` runs 68 tests. They cover:

- amounts: valid, invalid, and the float trap
- the rules of each account type, including the exact boundary values (the last cent of an overdraft, the last allowed withdrawal)
- interest rounding
- encapsulation: the balance can't be assigned, and history can't be edited
- transfers, including failures that must change nothing
- month end across mixed account types

CI runs `ruff` and the tests on every push.

## Limitations

- Everything is in memory, so nothing is saved when the program ends.
- One currency, and no time zones or dates on the monthly rules.
- Interest is worked out from the balance at month end, not from daily balances.

## License

MIT, see [LICENSE](LICENSE).
