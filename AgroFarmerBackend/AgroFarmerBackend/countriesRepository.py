
import datetime
from CommonFunction import *
from fastapi.responses import JSONResponse
from sqlobject import *
from datetime import datetime
# from db_connection import get_connection
from sqlobject.col import DateTimeCol
import datetime
from sqlobject import *
import datetime
from CommonFunction import *
# from db_connection import get_connection

def serialize_country(country):
    return {
        "id": country.id,
        "name": country.name,
        "iso3": country.iso3,
        "numeric_code": country.numeric_code,
        "iso2": country.iso2,
        "phonecode": country.phonecode,
        "capital": country.capital,
        "currency": country.currency,
        "currency_name": country.currency_name,
        "currency_symbol": country.currency_symbol,
        "tld": country.tld,
        "native": country.native,
        "region": country.region,
        "region_id": country.region_id,
        "subregion": country.subregion,
        "subregion_id": country.subregion_id,
        "nationality": country.nationality,
        "timezones": country.timezones,
        "translations": country.translations,
        "latitude": country.latitude,
        "longitude": country.longitude,
        "emoji": country.emoji,
        "emojiU": country.emojiU,
        "created_at": (
            country.created_at.strftime("%Y-%m-%d %H:%M:%S")
            if country.created_at else None
        ),
        "updated_at": (
            country.updated_at.strftime("%Y-%m-%d %H:%M:%S")
            if country.updated_at else None
        ),
        "flag": country.flag,
        "wikiDataId": country.wikiDataId
    }


class SafeDateTimeCol(DateTimeCol):
    def fromDatabase(self, value, db):
        if value in (
            None,
            "",
            "0000-00-00 00:00:00",
            "0000-00-00 00:00:00.0"
        ):
            return None
        return super().fromDatabase(value, db)


# connection = get_connection()


class DateTimeCleaner:
    def to_python(self, value, state):
        if value in (None, "", "0000-00-00 00:00:00", "0000-00-00 00:00:00.0"):
            return None
        return value

    def from_python(self, value, state):
        return value

# connection = get_connection()

# class Countries(SQLObject):
#     _connection = connection
#
#     name = StringCol(length=100, default=None)
#     iso3 = StringCol(length=50, default=None)
#     numeric_code = StringCol(length=50, default=None)
#     iso2 = StringCol(length=50, default=None)
#     phonecode = StringCol(length=255, default=None)
#     capital = StringCol(length=255, default=None)
#     currency = StringCol(length=255, default=None)
#     currency_name = StringCol(length=255, default=None)
#     currency_symbol = StringCol(length=255, default=None)
#     tld = StringCol(length=255, default=None)
#     native = StringCol(length=255, default=None)
#     region = StringCol(length=255, default=None)
#     region_id = BigIntCol(default=None)
#     subregion = StringCol(length=255, default=None)
#     subregion_id = BigIntCol(default=None)
#     nationality = StringCol(length=255, default=None)
#     timezones = StringCol(length=500, default=None)
#     translations = StringCol(length=500, default=None)
#     latitude = FloatCol(default=None)
#     longitude = FloatCol(default=None)
#     emoji = StringCol(length=255, default=None)
#     emojiU = StringCol(length=255, default=None)
#
#     created_at = DateTimeCol(default=datetime.now, validator=DateTimeCleaner())
#     updated_at = DateTimeCol(default=None, validator=DateTimeCleaner())
#
#     flag = BigIntCol(default=None)
#     wikiDataId = StringCol(length=50, default=None)

from sqlobject import *
from datetime import datetime
# from db_connection import get_connection

class DateTimeCleaner:
    def to_python(self, value, state):
        if value in (None, "", "0000-00-00 00:00:00", "0000-00-00 00:00:00.0"):
            return None
        return value

    def from_python(self, value, state):
        return value

# connection = get_connection()

class Countries(SQLObject):
    # _connection = connection

    name = StringCol(length=100, default=None)
    iso3 = StringCol(length=50, default=None)
    numeric_code = StringCol(length=50, default=None)
    iso2 = StringCol(length=50, default=None)
    # iso2 = StringCol(length(length=50), default=None)
    phonecode = StringCol(length=255, default=None)
    capital = StringCol(length=255, default=None)
    currency = StringCol(length=255, default=None)
    currency_name = StringCol(length=255, default=None)
    currency_symbol = StringCol(length=255, default=None)
    tld = StringCol(length=255, default=None)
    native = StringCol(length=255, default=None)
    region = StringCol(length=255, default=None)
    region_id = BigIntCol(default=None)
    subregion = StringCol(length=255, default=None)
    subregion_id = BigIntCol(default=None)
    nationality = StringCol(length=255, default=None)
    timezones = StringCol(length=500, default=None)
    translations = StringCol(length=500, default=None)
    latitude = FloatCol(default=None)
    longitude = FloatCol(default=None)
    emoji = StringCol(length=255, default=None)
    emojiU = StringCol(length=255, default=None)

    created_at = DateTimeCol(default=datetime.now, validator=DateTimeCleaner())
    updated_at = DateTimeCol(default=None, validator=DateTimeCleaner())

    flag = BigIntCol(default=None)
    wikiDataId = StringCol(length=50, default=None)

def GetCountries():
    try:
        return list(Countries.select())
    except Exception as e:
        log_exception(
            file_name="tblCountryRepository",
            function_name="GetCountries",
            payload=None,
            exc=e
        )
        print("error in Countries.GetCountries", e)
        return []

def GetCountriesById(Jid):
    try:
        row = Countries.get(Jid)
        if Jid is None:
            return JSONResponse({"error": "Missing or invalid JSON in request body"}), 400
        return row
    except Exception as e:
        log_exception(
            file_name="tblCountryRepository",
            function_name="GetCountriesById",
            payload={"id": Jid},
            exc=e
        )
        print("error in Countries.GetCountriesById", sys.exc_info()[1])


def GetCountriesByPhonecode(phonecode):
    try:
        row = Countries.select(AND(Countries.q.phonecode == phonecode))
        return row
    except Exception as e:
        log_exception(
            file_name="tblCountryRepository",
            function_name="GetCountriesByPhonecode",
            payload={"phonecode": phonecode},
            exc=e
        )
        print("error in Countries.GetCountriesByPhonecode", sys.exc_info()[1])


def GetCountriesByRegion_id(region_id):
    try:
        row = Countries.select(AND(Countries.q.region_id == region_id))
        return row
    except Exception as e:
        log_exception(
            file_name="tblCountryRepository",
            function_name="GetCountriesByRegion_id",
            payload={"region_id": region_id},
            exc=e
        )
        print("error in Countries.GetCountriesByRegion_id", sys.exc_info()[1])
