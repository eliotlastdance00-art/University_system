from app.core.dependencies import get_user_id

from .exceptions import NotSectionTeacherError, SectionNotFoundError
from .repository import SectionRepository
from .schemas import SectionCreate, UpdateSection


class SectionService:
    def __init__(self, conn):
        self.repo = SectionRepository(conn)

    async def _get_or_404(self, id: int) -> dict:
        section = await self.repo.get_section_by_id(id)
        if not section:
            raise SectionNotFoundError()
        return section

    async def create_section(self, data: SectionCreate):
        await self.repo.create_section(data)
        return {"message": "Successfully created section"}

    async def get_all_sections(self, skip: int = 0, limit: int = 10):
        return await self.repo.get_all_sections(skip, limit)

    async def get_section_by_id(self, id: int):
        return await self._get_or_404(id)

    async def update_section(self, id: int, data: UpdateSection):
        existing = await self._get_or_404(id)
        new_cohort_id = data.cohort_id or existing["cohort_id"]
        new_number = data.number or existing["number"]
        new_capacity = data.capacity or existing["capacity"]
        data = UpdateSection(
            cohort_id=new_cohort_id,
            number=new_number,
            capacity=new_capacity,
        )
        return await self.repo.update_section(id, data)

    async def delete_section(self, id: int):
        await self._get_or_404(id)
        await self.repo.delete_section(id)
        return {"message": "Successfully deleted that section"}

    async def get_section_student(self, id: int, current_user: dict) -> list[dict]:
        await self._get_or_404(id)
        # Admin and dean see every section; a teacher only sections they teach.
        if current_user.get("role") == "teacher" and not await self.repo.teaches_section(
            get_user_id(current_user), id
        ):
            raise NotSectionTeacherError()
        return await self.repo.get_section_students(id)
