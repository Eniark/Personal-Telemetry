
import sqlite3


def create_db_connection(DB_PATH: str, mode='default'):
    connection = sqlite3.connect(DB_PATH, check_same_thread=False)
    if mode == 'row_factory':
        connection.row_factory = sqlite3.Row
    
    return connection