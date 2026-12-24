"""
Sections domain exceptions.

Hierarchy:
  AppError
  ├── NotFoundError  →  SectionNotFoundError
  ├── ConflictError  →  SectionCapacityExceededError
  └── ForbiddenError →  NotSectionTeacherError
"""

from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError


class SectionNotFoundError(NotFoundError):
    """Raised when a section with the given ID does not exist."""

    error_code = "SECTION_NOT_FOUND"

    def __init__(self, message: str = "Section not found"):
        super().__init__(message)


class SectionCapacityExceededError(ConflictError):
    """Raised when the section has reached its maximum student capacity."""

    error_code = "SECTION_CAPACITY_EXCEEDED"

    def __init__(self, message: str = "Section is at full capacity"):
        super().__init__(message)


class NotSectionTeacherError(ForbiddenError):
    """Raised when a teacher asks for a section they do not teach."""

    error_code = "NOT_SECTION_TEACHER"

    def __init__(self, message: str = "You do not teach this section"):
        super().__init__(message)
