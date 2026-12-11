from datetime import datetime, timezone


class InMemoryMonitorRepository:

    def __init__(self):
        self._monitors: dict[int, dict] = {}
        self._next_id = 1

    async def create(self, data: dict) -> dict:
        monitor = {
            **data,
            "id": self._next_id,
            "is_active": True,
            "created_at": datetime.now(timezone.utc)
        }

        self._monitors[self._next_id] = monitor
        self._next_id += 1
     
        return monitor.copy()

    async def get_all(self) -> list[dict]:
        
        return [
            monitor.copy()
            for monitor in self._monitors.values()
        ]

    async def get_by_id(self, monitor_id: int) -> dict | None:
        monitor = self._monitors.get(monitor_id)

        return monitor.copy() if monitor is not None else None

    async def update(
        self, monitor_id: int, data: dict
    ) -> dict | None:

        monitor = self._monitors.get(monitor_id)

        if monitor is None:
            return None

        allowed_fields = {
            "name",
            "url",
            "interval_seconds",
            "is_active"
        }

        for key, value in data.items():
            if key not in allowed_fields:
                raise ValueError(f"Cannot update field: {key}")

            if value is None:
                raise ValueError(f"{key} cannot be null")

        monitor.update(data)

        return monitor.copy()

    async def delete(self, monitor_id: int) -> bool:
        if monitor_id not in self._monitors:
            return False

        del self._monitors[monitor_id]

        return True