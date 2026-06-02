# import sys

from datetime import datetime
from sqlobject import *
# from db_connection import init_db
# from db_connection import init_db_pool as init_db
from CommonFunction import *
from fastapi.responses import JSONResponse

# from db_connection import get_connection

# connection = get_connection()
class Cities(SQLObject):
    # _connection = connection
    name = StringCol(length=100, default=None)
    state_id = BigIntCol(default=None)
    state_code = StringCol(length=100, default=None)
    country_id = BigIntCol(default=None)
    country_code = StringCol(length=50, default=None)
    latitude = FloatCol(default=None)
    longitude = FloatCol(default=None)
    created_at = DateTimeCol(default=datetime.datetime.now())
    updated_at = DateTimeCol(default=None)
    flag = BigIntCol(default=None)
    wikiDataId = StringCol(length=50, default=None)


def GetCities():
    try:
        Res = Cities.select()
        return Res
    except Exception as e:
        log_exception(
            file_name="tblCityRepository",
            function_name="GetCities",
            payload=None,
            exc=e
        )
        print("error in Cities.GetCities", sys.exc_info()[1])

def GetCitiesById(Jid):
    try:
        return Cities.get(Jid)
    except Exception as e:
        log_exception(
            file_name="tblCityRepository",
            function_name="GetCitiesById",
            payload=None,
            exc=e
        )
        print("error in Cities.GetCitiesById", sys.exc_info()[1])

def GetCitiesByState_id(state_id):
    try:
        row = Cities.select(AND(Cities.q.state_id == state_id))
        return row
    except Exception as e:
        log_exception(
            file_name="tblCityRepository",
            function_name="GetCitiesByState_id",
            payload={"state_id": state_id},
            exc=e
        )
        print("error in Cities.GetCitiesByState_id", sys.exc_info()[1])


def GetCitiesByState_code(state_code):
    try:
        row = Cities.select(AND(Cities.q.state_code == state_code))
        return row
    except Exception as e:
        log_exception(
            file_name="tblCityRepository",
            function_name="GetCitiesByState_code",
            payload={"state_code": state_code},
            exc=e
        )
        print("error in Cities.GetCitiesByState_code", sys.exc_info()[1])


def GetCitiesByCountry_id(country_id):
    try:
        row = Cities.select(AND(Cities.q.country_id == country_id))
        return row
    except Exception as e:
        log_exception(
            file_name="tblCityRepository",
            function_name="GetCitiesByCountry_id",
            payload={"country_id": country_id},
            exc=e
        )
        print("error in Cities.GetCitiesByCountry_id", sys.exc_info()[1])

def GetCitiesByCountry_code(country_code):
    try:
        row = Cities.select(AND(Cities.q.country_code == country_code))
        return row
    except Exception as e:
        log_exception(
            file_name="tblCityRepository",
            function_name="GetCitiesByCountry_code",
            payload={"country_code": country_code},
            exc=e
        )
        print("error in Cities.GetCitiesByCountry_code", sys.exc_info()[1])

    
    
    
    
sqlhub.processConnection = connectionForURI('sqlite:./world.sqlite3')
Cities.createTable(ifNotExists=True)


# # ✅ Create table directly in MySQL
# Cities.createTable(ifNotExists=True)


