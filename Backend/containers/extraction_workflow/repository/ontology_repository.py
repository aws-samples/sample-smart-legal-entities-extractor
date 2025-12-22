from abc import ABC, abstractmethod


class OntologyRepository(ABC):
  """Abstract repository for ontology version persistence."""

  @abstractmethod
  def save(self, name: str, content: str) -> int:
    """Save new version, returns version number."""
    pass

  @abstractmethod
  def find_latest(self, name: str) -> tuple[int, str] | None:
    """Get latest version (version_number, content)."""
    pass

  @abstractmethod
  def find_by_version(self, name: str, version: int) -> str | None:
    """Get specific version content."""
    pass

  @abstractmethod
  def list_versions(self, name: str) -> list[int]:
    """List all version numbers for an ontology."""
    pass
