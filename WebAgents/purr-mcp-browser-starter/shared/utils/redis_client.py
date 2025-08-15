"""Redis client utilities for agent communication."""
import os
import json
import asyncio
from typing import Optional, Any, Callable
import redis.asyncio as redis
from pydantic import BaseModel
import logging

logger = logging.getLogger(__name__)


class RedisConfig:
    """Redis connection configuration."""
    def __init__(self):
        self.host = os.getenv("REDIS_HOST", "localhost")
        self.port = int(os.getenv("REDIS_PORT", "6379"))
        self.db = int(os.getenv("REDIS_DB", "0"))
        self.password = os.getenv("REDIS_PASSWORD", None)
        self.decode_responses = True
        

class RedisQueue:
    """Async Redis queue for agent communication."""
    
    def __init__(self, config: RedisConfig = None):
        self.config = config or RedisConfig()
        self._client: Optional[redis.Redis] = None
        
    async def connect(self):
        """Connect to Redis."""
        self._client = await redis.Redis(
            host=self.config.host,
            port=self.config.port,
            db=self.config.db,
            password=self.config.password,
            decode_responses=self.config.decode_responses
        )
        await self._client.ping()
        logger.info(f"Connected to Redis at {self.config.host}:{self.config.port}")
        
    async def disconnect(self):
        """Disconnect from Redis."""
        if self._client:
            await self._client.close()
            
    async def push(self, queue_name: str, message: BaseModel):
        """Push a message to a queue."""
        if not self._client:
            await self.connect()
        
        msg_json = message.model_dump_json()
        await self._client.lpush(queue_name, msg_json)
        logger.debug(f"Pushed to {queue_name}: {message.model_dump()}")
        
    async def pop(self, queue_name: str, timeout: int = 0) -> Optional[dict]:
        """Pop a message from a queue (blocking)."""
        if not self._client:
            await self.connect()
            
        result = await self._client.brpop(queue_name, timeout=timeout)
        if result:
            _, msg_json = result
            return json.loads(msg_json)
        return None
        
    async def subscribe(self, channel: str, callback: Callable[[dict], Any]):
        """Subscribe to a pub/sub channel."""
        if not self._client:
            await self.connect()
            
        pubsub = self._client.pubsub()
        await pubsub.subscribe(channel)
        
        async for message in pubsub.listen():
            if message['type'] == 'message':
                data = json.loads(message['data'])
                await callback(data)
                
    async def publish(self, channel: str, message: BaseModel):
        """Publish to a pub/sub channel."""
        if not self._client:
            await self.connect()
            
        msg_json = message.model_dump_json()
        await self._client.publish(channel, msg_json)
        
    async def set_with_ttl(self, key: str, value: Any, ttl_seconds: int = 3600):
        """Set a key with TTL (for caching)."""
        if not self._client:
            await self.connect()
            
        if isinstance(value, BaseModel):
            value = value.model_dump_json()
        elif not isinstance(value, str):
            value = json.dumps(value)
            
        await self._client.setex(key, ttl_seconds, value)
        
    async def get(self, key: str) -> Optional[Any]:
        """Get a value by key."""
        if not self._client:
            await self.connect()
            
        value = await self._client.get(key)
        if value:
            try:
                return json.loads(value)
            except:
                return value
        return None