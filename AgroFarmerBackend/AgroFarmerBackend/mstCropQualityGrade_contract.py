from mstCropQualityGrade_Repository import *
from CommonFunction import *
from fastapi.responses import JSONResponse
from fastapi.encoders import jsonable_encoder


# =====================================================
# VALIDATION
# =====================================================
def validate_quality_grade_payload(json_data: dict):
    
    if json_data.get("nvcharGradeName"):
        name = str(json_data["nvcharGradeName"]).strip()
        if len(name) < 1:
            return "Grade name is required"
    
    if json_data.get("intQualityScore"):
        try:
            score = int(json_data["intQualityScore"])
            if score < 0 or score > 100:
                return "Quality score must be between 0 and 100"
        except:
            return "Invalid quality score"
    
    return None


# =====================================================
# GET ALL CROP QUALITY GRADES
# =====================================================
def GetmstCropQualityGrade1():
    try:

        rows = GetmstCropQualityGrade()

        if not rows:
            return JSONResponse(
                status_code=404,
                content={
                    "status": "error",
                    "message": "No crop quality grades found",
                    "data": []
                }
            )

        result = []

        for r in rows:
            result.append(jsonable_encoder(to_json(r, r.id)))

        return JSONResponse(
            status_code=200,
            content={
                "status": "success",
                "message": "Crop quality grades fetched successfully",
                "data": result
            }
        )

    except Exception as e:

        log_exception(
            file_name="mstCropQualityGrade_contract",
            function_name="GetmstCropQualityGrade1",
            payload={},
            exc=e
        )

        return JSONResponse(
            status_code=500,
            content={"status": "error", "message": str(e), "data": []}
        )


# =====================================================
# SAVE CROP QUALITY GRADE
# =====================================================
def savemstCropQualityGrade1(json_data: dict):

    try:

        validation_error = validate_quality_grade_payload(json_data)

        if validation_error:
            return JSONResponse(
                status_code=400,
                content={
                    "status": "error",
                    "message": validation_error,
                    "data": {}
                }
            )

        grade = savemstCropQualityGrade(json_data)

        return JSONResponse(
            status_code=200,
            content={
                "status": "success",
                "message": "Crop quality grade saved successfully",
                "data": jsonable_encoder(to_json(grade, grade.id))
            }
        )

    except Exception as e:

        log_exception(
            file_name="mstCropQualityGrade_contract",
            function_name="savemstCropQualityGrade1",
            payload=json_data,
            exc=e
        )


# =====================================================
# EDIT CROP QUALITY GRADE
# =====================================================
def editmstCropQualityGrade1(json_data: dict):

    try:

        if not json_data.get("id"):
            return JSONResponse(
                status_code=400,
                content={"status": "error", "message": "id required"}
            )

        grade = editmstCropQualityGrade(json_data)

        return JSONResponse(
            status_code=200,
            content={
                "status": "success",
                "message": "Crop quality grade updated",
                "data": jsonable_encoder(to_json(grade, grade.id))
            }
        )

    except Exception as e:

        log_exception(
            file_name="mstCropQualityGrade_contract",
            function_name="editmstCropQualityGrade1",
            payload=json_data,
            exc=e
        )


# =====================================================
# DELETE CROP QUALITY GRADE
# =====================================================
def deletemstCropQualityGrade1(json_data: dict):

    try:

        grade = deletemstCropQualityGrade(json_data)

        return JSONResponse(
            status_code=200,
            content={
                "status": "success",
                "message": "Crop quality grade deleted",
                "data": {"id": grade.id}
            }
        )

    except Exception as e:

        log_exception(
            file_name="mstCropQualityGrade_contract",
            function_name="deletemstCropQualityGrade1",
            payload=json_data,
            exc=e
        )
