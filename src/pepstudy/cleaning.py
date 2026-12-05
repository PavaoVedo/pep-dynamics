"""A log of every data-cleaning decision and how many records it affected."""

from collections import Counter
from dataclasses import dataclass, field

MAX_EXAMPLES = 5  # keep the generated table short


@dataclass
class CleaningLog:
    """Count the records affected by each named cleaning rule, with a few examples."""

    counts: Counter[str] = field(default_factory=Counter)
    descriptions: dict[str, str] = field(default_factory=dict)
    examples: dict[str, list[str]] = field(default_factory=dict)

    def rule(self, name: str, description: str) -> None:
        """Declare a rule up front, so it is reported even when it affects zero records."""
        self.descriptions[name] = description
        self.counts.setdefault(name, 0)
        self.examples.setdefault(name, [])

    def hit(self, name: str, example: str) -> None:
        """Record that rule `name` affected one record, identified by `example`."""
        if name not in self.descriptions:
            raise KeyError(f"Undeclared cleaning rule: {name}")
        self.counts[name] += 1
        if len(self.examples[name]) < MAX_EXAMPLES:
            self.examples[name].append(example)

    def to_markdown(self) -> str:
        """Render the log as a Markdown table, in the order the rules were declared."""
        lines = [
            "| Rule | What it does | Records affected | Examples |",
            "|------|--------------|-----------------:|----------|",
        ]
        for name, description in self.descriptions.items():
            examples = ", ".join(self.examples[name]) or "-"
            lines.append(f"| `{name}` | {description} | {self.counts[name]} | {examples} |")
        return "\n".join(lines) + "\n"
