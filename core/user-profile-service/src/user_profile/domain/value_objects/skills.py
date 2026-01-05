"""Skills value object.

Wrapper for skill matching logic between batches and labelers.
"""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Skills:
    """Immutable collection of skills with matching logic.

    Skill format: "category:value:proficiency"
    Examples:
    - "language:en:expert"
    - "domain:medical:intermediate"
    - "datatype:audio:expert"
    """

    skills: frozenset[str] = field(default_factory=frozenset)

    def __init__(self, skills: list[str] | set[str] | frozenset[str] | None = None) -> None:
        """Initialize skills from various collection types."""
        if skills is None:
            object.__setattr__(self, "skills", frozenset())
        elif isinstance(skills, frozenset):
            object.__setattr__(self, "skills", skills)
        else:
            object.__setattr__(self, "skills", frozenset(skills))

    @classmethod
    def from_list(cls, skills: list[str]) -> "Skills":
        """Create Skills from a list."""
        return cls(frozenset(skills))

    @classmethod
    def empty(cls) -> "Skills":
        """Create empty skills set."""
        return cls(frozenset())

    def matches(self, required: "Skills") -> bool:
        """Check if these skills satisfy all required skills.

        Args:
            required: Skills required for a batch.

        Returns:
            True if all required skills are present.
        """
        return required.skills.issubset(self.skills)

    def missing(self, required: "Skills") -> frozenset[str]:
        """Get skills that are missing from required set.

        Args:
            required: Skills required for a batch.

        Returns:
            Set of missing skill identifiers.
        """
        return required.skills - self.skills

    def has_skill(self, skill: str) -> bool:
        """Check if a specific skill is present."""
        return skill in self.skills

    def has_category(self, category: str) -> bool:
        """Check if any skill in the category is present.

        Args:
            category: Skill category prefix (e.g., "language").

        Returns:
            True if any skill starts with the category.
        """
        return any(s.startswith(f"{category}:") for s in self.skills)

    @property
    def count(self) -> int:
        """Get number of skills."""
        return len(self.skills)

    def __contains__(self, skill: str) -> bool:
        """Enable 'in' operator."""
        return skill in self.skills

    def __len__(self) -> int:
        """Enable len() function."""
        return len(self.skills)

    def __iter__(self):
        """Enable iteration."""
        return iter(self.skills)

    def to_list(self) -> list[str]:
        """Convert to sorted list."""
        return sorted(self.skills)
