from typing import Annotated

import aiomysql
from fastapi import Depends

from app.core.config import settings

pool: aiomysql.Pool | None = None


async def pool_create():
    global pool
    pool = await aiomysql.create_pool(
        host=settings.DB_HOST,
        port=settings.DB_PORT,
        user=settings.DB_USER,
        password=settings.DB_PASSWORD,
        db=settings.DB_NAME,
        autocommit=False,
        minsize=1,
        maxsize=10,
        pool_recycle=1800,
        connect_timeout=10,
        # aiomysql.connect() has no time_zone argument (TypeError at startup);
        # set it per session instead.
        init_command="SET time_zone = '+00:00'",
    )


async def close_pool():
    global pool
    if pool:
        pool.close()
        await pool.wait_closed()
        pool = None


async def get_db():
    if pool is None:
        raise RuntimeError("Database pool has not been initialized.")

    async with pool.acquire() as conn:
        try:
            yield conn
            await conn.commit()
        except Exception:
            await conn.rollback()
            raise


# scope="function": FastAPI runs get_db's COMMIT before the response is sent.
# With the default scope it ran after the response, so a client could read
# stale data right after a 200, and a failed COMMIT still answered 200
# (issue #43; fastapi/routing.py request_response, fastapi/params.py Depends).
DbConnection = Annotated[aiomysql.Connection, Depends(get_db, scope="function")]
