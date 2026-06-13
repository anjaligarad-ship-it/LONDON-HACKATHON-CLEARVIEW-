"""Async Redis store for FOUNDER_APP persistent memory."""
import json
import os
from typing import Any, Optional
import redis.asyncio as aioredis


class FounderStore:
    def __init__(self) -> None:
        self._client: Optional[aioredis.Redis] = None

    @property
    def client(self) -> aioredis.Redis:
        if self._client is None:
            url = os.getenv("REDIS_URL", "redis://localhost:6379")
            self._client = aioredis.from_url(url, decode_responses=True)
        return self._client

    async def get(self, key: str) -> Any:
        val = await self.client.get(key)
        return json.loads(val) if val else None

    async def set(self, key: str, value: Any) -> None:
        await self.client.set(key, json.dumps(value, ensure_ascii=False))

    async def exists(self, key: str) -> bool:
        return bool(await self.client.exists(key))

    # ── Domain helpers ────────────────────────────────────────────────────

    async def get_tasks(self) -> list:
        return await self.get("founder:tasks") or []

    async def save_tasks(self, tasks: list) -> None:
        await self.set("founder:tasks", tasks)

    async def get_team(self) -> list:
        """Returns flat list of team task objects (assignee field on each)."""
        return await self.get("founder:team") or []

    async def save_team(self, team: list) -> None:
        await self.set("founder:team", team)

    async def get_events(self) -> list:
        return await self.get("founder:events") or []

    async def save_events(self, events: list) -> None:
        await self.set("founder:events", events)

    async def get_goals(self) -> list:
        return await self.get("founder:goals") or []

    async def save_goals(self, goals: list) -> None:
        await self.set("founder:goals", goals)

    async def is_seeded(self) -> bool:
        return await self.exists("founder:seeded")

    async def mark_seeded(self) -> None:
        await self.set("founder:seeded", True)
