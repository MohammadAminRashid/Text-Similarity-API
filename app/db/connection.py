from collections.abc import Iterator
from contextlib import contextmanager

import psycopg
from psycopg import IsolationLevel
from psycopg.rows import dict_row

from app import config


@contextmanager
def connect(dsn: str) -> Iterator[psycopg.Connection]:
    
    with psycopg.connect(dsn, connect_timeout=config.DB_TIMEOUT, row_factory=dict_row, autocommit=True) as conn:
        conn.isolation_level = IsolationLevel.READ_COMMITTED
        yield conn


@contextmanager
def transaction(dsn: str) -> Iterator[psycopg.Connection]:
    with connect(dsn) as conn, conn.transaction():
        yield conn


def initialize(dsn: str) -> None:
    
    with transaction(dsn) as conn:
        
        conn.execute(config.CREATE_POSTS)
        conn.execute(config.CREATE_ANALYSIS_TABLES, prepare=False) 
        