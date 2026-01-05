"""Money value object.

Immutable value object representing monetary amounts with currency.
"""

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from enum import Enum


class Currency(str, Enum):
    """Supported currencies."""

    USD = "USD"
    VND = "VND"


@dataclass(frozen=True)
class Money:
    """Immutable monetary value with currency.

    Ensures precision for financial calculations using Decimal.
    """

    amount: Decimal
    currency: Currency = Currency.USD

    def __post_init__(self) -> None:
        """Ensure amount is a Decimal with 2 decimal places."""
        if not isinstance(self.amount, Decimal):
            object.__setattr__(self, "amount", Decimal(str(self.amount)))
        # Round to 2 decimal places
        rounded = self.amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        object.__setattr__(self, "amount", rounded)

    @classmethod
    def usd(cls, amount: float | Decimal | str) -> "Money":
        """Create USD money instance."""
        return cls(amount=Decimal(str(amount)), currency=Currency.USD)

    @classmethod
    def vnd(cls, amount: float | Decimal | str) -> "Money":
        """Create VND money instance."""
        return cls(amount=Decimal(str(amount)), currency=Currency.VND)

    @classmethod
    def zero(cls, currency: Currency = Currency.USD) -> "Money":
        """Create zero money instance."""
        return cls(amount=Decimal("0.00"), currency=currency)

    def __add__(self, other: "Money") -> "Money":
        """Add two money amounts (must be same currency)."""
        if self.currency != other.currency:
            raise ValueError(f"Cannot add {self.currency} and {other.currency}")
        return Money(amount=self.amount + other.amount, currency=self.currency)

    def __sub__(self, other: "Money") -> "Money":
        """Subtract money amounts (must be same currency)."""
        if self.currency != other.currency:
            raise ValueError(f"Cannot subtract {self.currency} and {other.currency}")
        return Money(amount=self.amount - other.amount, currency=self.currency)

    def __mul__(self, factor: float | Decimal) -> "Money":
        """Multiply money by a factor."""
        return Money(amount=self.amount * Decimal(str(factor)), currency=self.currency)

    def __lt__(self, other: "Money") -> bool:
        """Compare money amounts."""
        if self.currency != other.currency:
            raise ValueError(f"Cannot compare {self.currency} and {other.currency}")
        return self.amount < other.amount

    def __le__(self, other: "Money") -> bool:
        """Compare money amounts."""
        if self.currency != other.currency:
            raise ValueError(f"Cannot compare {self.currency} and {other.currency}")
        return self.amount <= other.amount

    def is_positive(self) -> bool:
        """Check if amount is positive."""
        return self.amount > Decimal("0")

    def is_zero(self) -> bool:
        """Check if amount is zero."""
        return self.amount == Decimal("0")

    def __str__(self) -> str:
        """Human-readable representation."""
        return f"{self.amount} {self.currency.value}"
