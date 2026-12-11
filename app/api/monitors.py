from fastapi import APIRouter, Depends, status,HTTPException

from app.schemas.monitor import MonitorCreate, MonitorResponse, MonitorUpdate
from app.dependencies import get_repository
from app.repositories.memory_monitor import InMemoryMonitorRepository

router = APIRouter(
    prefix="/monitors",
    tags= ["monitors"]
)
@router.post(
    "",
    response_model= MonitorResponse,
    status_code= status.HTTP_201_CREATED

)
async def create_monitor(
    monitor: MonitorCreate,
    repository: InMemoryMonitorRepository = Depends(get_repository)
):
    data =monitor.model_dump(mode="json")
    created_monitor = await repository.create(data)
    return created_monitor

@router.get("", response_model=list[MonitorResponse])
async def get_monitors(
    repository: InMemoryMonitorRepository = Depends(get_repository)
):
    return await repository.get_all()

@router.get("/{monitor_id}",response_model=MonitorResponse)
async def get_monitor(
    monitor_id: int,
    repository: InMemoryMonitorRepository = Depends(get_repository)    
):
    monitor = await repository.get_by_id(monitor_id)
    if monitor is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Monitor with id {monitor_id} not found"
        )
    return monitor
@router.delete("/{monitor_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_monitor(
    monitor_id: int,
    repository: InMemoryMonitorRepository = Depends(get_repository)
):
    monitor = await repository.get_by_id(monitor_id)
    if monitor is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Monitor with id {monitor_id} not found"
        )
    await repository.delete(monitor_id)

@router.patch(
    "/{monitor_id}",
    response_model=MonitorResponse
)
async def update_monitor(
    monitor_id: int,
    monitor: MonitorUpdate,
    repository: InMemoryMonitorRepository = Depends(get_repository)
):

    data = monitor.model_dump(exclude_unset=True, mode="json")

    if any(value is None for value in data.values()):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Fields cannot be null"
        )
    updated_monitor = await repository.update(monitor_id, data)

    if updated_monitor is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Monitor with id {monitor_id} not found"
        )
    return updated_monitor