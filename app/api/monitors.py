
from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.dependencies import (
    get_check_result_repository,
    get_repository,
)
from app.repositories.protocols import (
    CheckResultRepository,
    MonitorRepository,
)
from app.schemas.check_result import CheckResultResponse
from app.schemas.monitor import MonitorCreate, MonitorResponse, MonitorUpdate

router = APIRouter(prefix="/monitors", tags=["monitors"])


@router.post("", response_model=MonitorResponse, status_code=status.HTTP_201_CREATED)
async def create_monitor(
    monitor: MonitorCreate,
    repository: MonitorRepository = Depends(get_repository),
):
    data = monitor.model_dump(mode="json")
    created_monitor = await repository.create(data)
    return created_monitor


@router.get("", response_model=list[MonitorResponse])
async def get_monitors(repository: MonitorRepository = Depends(get_repository)):
    return await repository.get_all()


@router.get("/{monitor_id}", response_model=MonitorResponse)
async def get_monitor(
    monitor_id: int,
    repository: MonitorRepository = Depends(get_repository),
):
    monitor = await repository.get_by_id(monitor_id)

    if monitor is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Monitor with id {monitor_id} not found",
        )

    return monitor


@router.get(
    "/{monitor_id}/checks",
    response_model=list[CheckResultResponse],
)
async def get_monitor_checks(
    monitor_id: int,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    monitor_repository: MonitorRepository = Depends(get_repository),
    check_repository: CheckResultRepository = Depends(
        get_check_result_repository
    ),
):
    monitor = await monitor_repository.get_by_id(monitor_id)

    if monitor is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Monitor with id {monitor_id} not found",
        )

    return await check_repository.get_by_monitor_id(
        monitor_id=monitor_id,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/{monitor_id}/checks/latest",
    response_model=CheckResultResponse | None,
)
async def get_latest_monitor_check(
    monitor_id: int,
    monitor_repository: MonitorRepository = Depends(get_repository),
    check_repository: CheckResultRepository = Depends(
        get_check_result_repository
    ),
):
    monitor = await monitor_repository.get_by_id(monitor_id)

    if monitor is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Monitor with id {monitor_id} not found",
        )

    return await check_repository.get_latest(monitor_id)


@router.delete("/{monitor_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_monitor(
    monitor_id: int,
    repository: MonitorRepository = Depends(get_repository),
):
    monitor = await repository.get_by_id(monitor_id)

    if monitor is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Monitor with id {monitor_id} not found",
        )

    await repository.delete(monitor_id)


@router.patch("/{monitor_id}", response_model=MonitorResponse)
async def update_monitor(
    monitor_id: int,
    monitor: MonitorUpdate,
    repository: MonitorRepository = Depends(get_repository),
):
    data = monitor.model_dump(exclude_unset=True, mode="json")

    if any(value is None for value in data.values()):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Fields cannot be null",
        )

    updated_monitor = await repository.update(monitor_id, data)

    if updated_monitor is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Monitor with id {monitor_id} not found",
        )

    return updated_monitor
