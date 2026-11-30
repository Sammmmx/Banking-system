"""A short walkthrough of the bank. Run it with:  python main.py"""

from bank import Bank, BankError


def main() -> None:
    bank = Bank("Learning Bank")

    alice = bank.add_customer("Alice")
    bob = bank.add_customer("Bob")

    savings = bank.open_savings(alice.customer_id, opening_balance=1000, interest_rate="0.06")
    checking = bank.open_checking(alice.customer_id, opening_balance=200)
    bob_checking = bank.open_checking(bob.customer_id, opening_balance=50, overdraft_limit=100)

    print("== Accounts opened ==")
    for account in (savings, checking, bob_checking):
        print(" ", account)

    print("\n== Normal transactions ==")
    savings.deposit("250.50", "Salary bonus")
    checking.withdraw(80, "Groceries")
    bank.transfer(savings.account_number, bob_checking.account_number, 300)
    print("  Transferred $300.00 from Alice's savings to Bob's checking")

    print("\n== Things the bank refuses ==")
    attempts = [
        ("withdraw $5,000 from savings", lambda: savings.withdraw(5000)),
        ("withdraw -$10", lambda: checking.withdraw(-10)),
        ("deposit $10.999", lambda: checking.deposit("10.999")),
        ("overdraw Bob past his $100 limit", lambda: bob_checking.withdraw(500)),
        (
            "transfer to an account that doesn't exist",
            lambda: bank.transfer("ACC-0001", "ACC-9999", 10),
        ),
    ]
    for label, action in attempts:
        try:
            action()
        except BankError as error:
            print(f"  {label}: {type(error).__name__}: {error}")

    print("\n== Savings only allows 3 withdrawals a month ==")
    savings.withdraw(10)
    savings.withdraw(10)  # that was the 3rd one, because the transfer counted as the 1st
    try:
        savings.withdraw(10)
    except BankError as error:
        print(f"  {type(error).__name__}: {error}")

    print("\n== Month end: one call, different effects for each account type ==")
    bank.apply_month_end()
    for account in (savings, checking, bob_checking):
        print(" ", account)

    print("\n== Alice's savings statement ==")
    print(savings.statement())

    print(f"\nAlice's total across her accounts: ${alice.total_balance:,.2f}")
    print(f"Total held by the bank:            ${bank.total_deposits:,.2f}")


if __name__ == "__main__":
    main()
