# import sys
# from datetime import datetime
# import sqlite3
from sqlobject import *
from CommonFunction import *
# from sqlobject.sqlbuilder import LEFTJOINOn
# import json
from datetime import datetime
from sqlobject import *
# from db_connection import init_db
# from db_connection import init_db_pool as init_db
from CommonFunction import *
from fastapi.responses import JSONResponse

# ✅ Initialize MySQL DB connection (MANDATORY before defining model)
# connection = init_db()
# from db_connection import get_connection

# connection = get_connection()
# class Regions(SQLObject):
#     _connection = connection
#     name = StringCol(length=100, default=None)
#     translations = StringCol(length=300, default=None)
#     created_at = DateTimeCol(default=datetime.datetime.now())
#     updated_at = DateTimeCol(default=None)
#     flag = BigIntCol(default=None)
#     wikiDataId = StringCol(length=50, default=None)
class Regions(SQLObject):
    # _connection = connection

    name = StringCol(length=100, default=None)
    translations = StringCol(length=300, default=None)

    # FIX — do not use DateTimeCol (it breaks on invalid MySQL values)
    created_at = StringCol(default=None)
    updated_at = StringCol(default=None)

    flag = BigIntCol(default=None)
    wikiDataId = StringCol(length=50, default=None)




def GetRegions():
    try:
        return list(Regions.select())
    except Exception as e:
        log_exception(
            file_name="tblRegionRepository",
            function_name="GetRegions",
            payload=None,
            exc=e
        )
        return None

def GetRegionsById(Jid):
    try:
        row = Regions.get(Jid)
        return row
    except Exception as e:
        log_exception(
            file_name="tblRegionRepository",
            function_name="GetRegionsById",
            payload={"id": Jid} if Jid else None,
            exc=e
        )
        return None


# Database connection and table creation
sqlhub.processConnection = connectionForURI('sqlite:./world.sqlite3')
Regions.createTable(ifNotExists=True)

# # ✅ Create table directly in MySQL
# Regions.createTable(ifNotExists=True)