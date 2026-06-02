from datetime import datetime
import json
from sqlobject import *
from sqlobject import sqlhub, connectionForURI
from CommonFunction import log_exception, datetime_decoder


# =====================================================
# TABLE MODEL
# =====================================================
class mstCropCategory(SQLObject):

    nvcharCategoryName = StringCol(length=100, default=None)
    nvcharDescription = StringCol(length=500, default=None)
    nvcharCategoryCode = StringCol(length=50, default=None)
    
    dtDateOfCreation = DateTimeCol(default=datetime.now)
    dtDateofModification = DateTimeCol(default=None)
    
    ynDeleted = BoolCol(default=False)


# =====================================================
# GET ALL CROP CATEGORIES
# =====================================================
def GetmstCropCategory():
    try:
        return list(mstCropCategory.select(mstCropCategory.q.ynDeleted == False))
    except Exception as e:
        log_exception(
            file_name="mstCropCategory_Repository",
            function_name="GetmstCropCategory",
            payload={},
            exc=e
        )
        return []


# =====================================================
# GET CROP CATEGORY COUNT
# =====================================================
def GetmstCropCategoryCount():
    try:
        count = mstCropCategory.select(mstCropCategory.q.ynDeleted == False).count()
        return {"totalCropCategoryCount": count}
    except Exception as e:
        log_exception(
            file_name="mstCropCategory_Repository",
            function_name="GetmstCropCategoryCount",
            payload={},
            exc=e
        )
        return {"totalCropCategoryCount": 0}


# =====================================================
# SAVE CROP CATEGORY
# =====================================================
def savemstCropCategory(JsonString):
    global obj
    try:
        obj = JsonString
        existing = None

        if obj.get('id'):
            try:
                existing = mstCropCategory.get(obj['id'])
            except:
                existing = None

        if existing:
            for key, value in obj.items():
                if hasattr(existing, key):
                    setattr(existing, key, value)
            existing.syncUpdate()
            return existing
        else:
            return mstCropCategory(**obj)

    except Exception as e:
        log_exception(
            file_name="mstCropCategory_Repository",
            function_name="savemstCropCategory",
            payload=obj,
            exc=e
        )
        return None


# =====================================================
# EDIT CROP CATEGORY
# =====================================================
def editmstCropCategory(JsonString1):
    try:
        jstr = json.dumps(JsonString1)
        JsonString = json.loads(jstr, object_hook=datetime_decoder)

        category = mstCropCategory.get(JsonString['id'])

        category.nvcharCategoryName = JsonString.get('nvcharCategoryName', category.nvcharCategoryName)
        category.nvcharDescription = JsonString.get('nvcharDescription', category.nvcharDescription)
        category.nvcharCategoryCode = JsonString.get('nvcharCategoryCode', category.nvcharCategoryCode)

        category.dtDateofModification = datetime.now()

        return category

    except Exception as e:
        log_exception(
            file_name="mstCropCategory_Repository",
            function_name="editmstCropCategory",
            payload=JsonString1,
            exc=e
        )
        return None


# =====================================================
# DELETE CROP CATEGORY
# =====================================================
def deletemstCropCategory(JsonString):
    try:
        category = mstCropCategory.get(JsonString['id'])
        category.ynDeleted = True
        return category

    except Exception as e:
        log_exception(
            file_name="mstCropCategory_Repository",
            function_name="deletemstCropCategory",
            payload=JsonString,
            exc=e
        )
        return None


# =====================================================
# CREATE TABLE
# =====================================================
sqlhub.processConnection = connectionForURI('sqlite:./world.sqlite3')
mstCropCategory.createTable(ifNotExists=True)
