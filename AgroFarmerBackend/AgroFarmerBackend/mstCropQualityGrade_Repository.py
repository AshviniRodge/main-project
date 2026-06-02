from datetime import datetime
import json
from sqlobject import *
from sqlobject import sqlhub, connectionForURI
from CommonFunction import log_exception, datetime_decoder


# =====================================================
# TABLE MODEL
# =====================================================
class mstCropQualityGrade(SQLObject):

    nvcharGradeName = StringCol(length=100, default=None)
    nvcharGradeCode = StringCol(length=50, default=None)
    nvcharDescription = StringCol(length=500, default=None)
    intQualityScore = BigIntCol(default=None)
    
    dtDateOfCreation = DateTimeCol(default=datetime.now)
    dtDateofModification = DateTimeCol(default=None)
    
    ynDeleted = BoolCol(default=False)


# =====================================================
# GET ALL CROP QUALITY GRADES
# =====================================================
def GetmstCropQualityGrade():
    try:
        return list(mstCropQualityGrade.select(mstCropQualityGrade.q.ynDeleted == False))
    except Exception as e:
        log_exception(
            file_name="mstCropQualityGrade_Repository",
            function_name="GetmstCropQualityGrade",
            payload={},
            exc=e
        )
        return []


# =====================================================
# GET CROP QUALITY GRADE COUNT
# =====================================================
def GetmstCropQualityGradeCount():
    try:
        count = mstCropQualityGrade.select(mstCropQualityGrade.q.ynDeleted == False).count()
        return {"totalCropQualityGradeCount": count}
    except Exception as e:
        log_exception(
            file_name="mstCropQualityGrade_Repository",
            function_name="GetmstCropQualityGradeCount",
            payload={},
            exc=e
        )
        return {"totalCropQualityGradeCount": 0}


# =====================================================
# SAVE CROP QUALITY GRADE
# =====================================================
def savemstCropQualityGrade(JsonString):
    global obj
    try:
        obj = JsonString
        existing = None

        if obj.get('id'):
            try:
                existing = mstCropQualityGrade.get(obj['id'])
            except:
                existing = None

        if existing:
            for key, value in obj.items():
                if hasattr(existing, key):
                    setattr(existing, key, value)
            existing.syncUpdate()
            return existing
        else:
            return mstCropQualityGrade(**obj)

    except Exception as e:
        log_exception(
            file_name="mstCropQualityGrade_Repository",
            function_name="savemstCropQualityGrade",
            payload=obj,
            exc=e
        )
        return None


# =====================================================
# EDIT CROP QUALITY GRADE
# =====================================================
def editmstCropQualityGrade(JsonString1):
    try:
        jstr = json.dumps(JsonString1)
        JsonString = json.loads(jstr, object_hook=datetime_decoder)

        grade = mstCropQualityGrade.get(JsonString['id'])

        grade.nvcharGradeName = JsonString.get('nvcharGradeName', grade.nvcharGradeName)
        grade.nvcharGradeCode = JsonString.get('nvcharGradeCode', grade.nvcharGradeCode)
        grade.nvcharDescription = JsonString.get('nvcharDescription', grade.nvcharDescription)
        grade.intQualityScore = JsonString.get('intQualityScore', grade.intQualityScore)

        grade.dtDateofModification = datetime.now()

        return grade

    except Exception as e:
        log_exception(
            file_name="mstCropQualityGrade_Repository",
            function_name="editmstCropQualityGrade",
            payload=JsonString1,
            exc=e
        )
        return None


# =====================================================
# DELETE CROP QUALITY GRADE
# =====================================================
def deletemstCropQualityGrade(JsonString):
    try:
        grade = mstCropQualityGrade.get(JsonString['id'])
        grade.ynDeleted = True
        return grade

    except Exception as e:
        log_exception(
            file_name="mstCropQualityGrade_Repository",
            function_name="deletemstCropQualityGrade",
            payload=JsonString,
            exc=e
        )
        return None


# =====================================================
# CREATE TABLE
# =====================================================
sqlhub.processConnection = connectionForURI('sqlite:./world.sqlite3')
mstCropQualityGrade.createTable(ifNotExists=True)
