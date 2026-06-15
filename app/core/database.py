"""
Async MySQL database connection using aiomysql via encode/databases.
"""

import databases
from app.core.config import settings

database = databases.Database(settings.database_url, min_size=2, max_size=10)