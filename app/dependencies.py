from app.repositories.memory_monitor import InMemoryMonitorRepository

repository = InMemoryMonitorRepository()

async def get_repository() -> InMemoryMonitorRepository:
    return repository


