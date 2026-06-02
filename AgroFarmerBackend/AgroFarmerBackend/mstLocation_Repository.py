from datetime import datetime
import json
from sqlobject import *
from sqlobject import sqlhub, connectionForURI
from CommonFunction import log_exception, datetime_decoder


# =====================================================
# TABLE MODEL
# =====================================================
class mstLocation(SQLObject):

    nvcharLocationName = StringCol(length=100, default=None)
    nvcharLocationCode = StringCol(length=50, default=None)
    intCityId = BigIntCol(default=None)
    intStateId = BigIntCol(default=None)
    intCountryId = BigIntCol(default=None)
    fltLatitude = FloatCol(default=None)
    fltLongitude = FloatCol(default=None)
    nvcharAddress = StringCol(length=500, default=None)
    
    dtDateOfCreation = DateTimeCol(default=datetime.now)
    dtDateofModification = DateTimeCol(default=None)
    
    ynDeleted = BoolCol(default=False)


# =====================================================
# GET ALL LOCATIONS
# =====================================================
def GetmstLocation():
    try:
        return list(mstLocation.select(mstLocation.q.ynDeleted == False))
    except Exception as e:
        log_exception(
            file_name="mstLocation_Repository",
            function_name="GetmstLocation",
            payload={},
            exc=e
        )
        return []


# =====================================================
# GET LOCATION COUNT
# =====================================================
def GetmstLocationCount():
    try:
        count = mstLocation.select(mstLocation.q.ynDeleted == False).count()
        return {"totalLocationCount": count}
    except Exception as e:
        log_exception(
            file_name="mstLocation_Repository",
            function_name="GetmstLocationCount",
            payload={},
            exc=e
        )
        return {"totalLocationCount": 0}


# =====================================================
# GET LOCATIONS BY CITY
# =====================================================
def GetmstLocationByCityId(intCityId):
    try:
        row = mstLocation.select(
            AND(
                mstLocation.q.intCityId == intCityId,
                mstLocation.q.ynDeleted == False
            )
        )
        return row
    except Exception as e:
        log_exception(
            file_name="mstLocation_Repository",
            function_name="GetmstLocationByCityId",
            payload={"intCityId": intCityId},
            exc=e
        )
        return []



# SAVE LOCATION
# =====================================================
def savemstLocation(JsonString):
    global obj
    try:
        obj = JsonString
        existing = None

        if obj.get('id'):
            try:
                existing = mstLocation.get(obj['id'])
            except:
                existing = None

        if existing:
            for key, value in obj.items():
                if hasattr(existing, key):
                    setattr(existing, key, value)
            existing.syncUpdate()
            return existing
        else:
            # Filter only valid fields
            valid_fields = {
                'nvcharLocationName', 'nvcharLocationCode', 'intCityId', 
                'intStateId', 'intCountryId', 'fltLatitude', 'fltLongitude', 'nvcharAddress'
            }
            filtered_obj = {k: v for k, v in obj.items() if k in valid_fields}
            return mstLocation(**filtered_obj)

    except Exception as e:
        log_exception(
            file_name="mstLocation_Repository",
            function_name="savemstLocation",
            payload=obj,
            exc=e
        )
        return None


# =====================================================
# EDIT LOCATION
# =====================================================
def editmstLocation(JsonString1):
    try:
        jstr = json.dumps(JsonString1)
        JsonString = json.loads(jstr, object_hook=datetime_decoder)

        location = mstLocation.get(JsonString['id'])

        location.nvcharLocationName = JsonString.get('nvcharLocationName', location.nvcharLocationName)
        location.nvcharLocationCode = JsonString.get('nvcharLocationCode', location.nvcharLocationCode)
        location.intCityId = JsonString.get('intCityId', location.intCityId)
        location.intStateId = JsonString.get('intStateId', location.intStateId)
        location.intCountryId = JsonString.get('intCountryId', location.intCountryId)
        location.fltLatitude = JsonString.get('fltLatitude', location.fltLatitude)
        location.fltLongitude = JsonString.get('fltLongitude', location.fltLongitude)
        location.nvcharAddress = JsonString.get('nvcharAddress', location.nvcharAddress)

        location.dtDateofModification = datetime.now()

        return location

    except Exception as e:
        log_exception(
            file_name="mstLocation_Repository",
            function_name="editmstLocation",
            payload=JsonString1,
            exc=e
        )
        return None


# =====================================================
# DELETE LOCATION
# =====================================================
def deletemstLocation(JsonString):
    try:
        location = mstLocation.get(JsonString['id'])
        location.ynDeleted = True
        return location

    except Exception as e:
        log_exception(
            file_name="mstLocation_Repository",
            function_name="deletemstLocation",
            payload=JsonString,
            exc=e
        )
        return None


# =====================================================
# CREATE TABLE
# =====================================================
sqlhub.processConnection = connectionForURI('sqlite:./world.sqlite3')
mstLocation.createTable(ifNotExists=True)
