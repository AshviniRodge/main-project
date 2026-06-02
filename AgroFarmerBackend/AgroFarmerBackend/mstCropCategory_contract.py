from mstCropCategory_Repository import *
from CommonFunction import *
from fastapi.responses import JSONResponse
from fastapi.encoders import jsonable_encoder


# =====================================================
# VALIDATION
# =====================================================
def validate_crop_category_payload(json_data: dict):
    
    if json_data.get("nvcharCategoryName"):
        name = str(json_data["nvcharCategoryName"]).strip()
        if len(name) < 1:
            return "Category name is required"
    
    return None


# =====================================================
# GET ALL CROP CATEGORIES
# =====================================================
def GetmstCropCategory1():

    try:

        rows = GetmstCropCategory()

        if not rows:
            return JSONResponse(
                status_code=404,
                content={
                    "status": "error",
                    "message": "No crop categories found",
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
                "message": "Crop categories fetched successfully",
                "data": result
            }
        )

    except Exception as e:

        log_exception(
            file_name="mstCropCategory_contract",
            function_name="GetmstCropCategory1",
            payload={},
            exc=e
        )

        return JSONResponse(
            status_code=500,
            content={"status": "error", "message": str(e), "data": []}
        )


# =====================================================
# SAVE CROP CATEGORY
# =====================================================
def savemstCropCategory1(json_data: dict):

    try:

        validation_error = validate_crop_category_payload(json_data)

        if validation_error:
            return JSONResponse(
                status_code=400,
                content={
                    "status": "error",
                    "message": validation_error,
                    "data": {}
                }
            )

        category = savemstCropCategory(json_data)

        return JSONResponse(
            status_code=200,
            content={
                "status": "success",
                "message": "Crop category saved successfully",
                "data": jsonable_encoder(to_json(category, category.id))
            }
        )

    except Exception as e:

        log_exception(
            file_name="mstCropCategory_contract",
            function_name="savemstCropCategory1",
            payload=json_data,
            exc=e
        )


# =====================================================
# EDIT CROP CATEGORY
# =====================================================
def editmstCropCategory1(json_data: dict):

    try:

        if not json_data.get("id"):
            return JSONResponse(
                status_code=400,
                content={"status": "error", "message": "id required"}
            )

        category = editmstCropCategory(json_data)

        return JSONResponse(
            status_code=200,
            content={
                "status": "success",
                "message": "Crop category updated",
                "data": jsonable_encoder(to_json(category, category.id))
            }
        )

    except Exception as e:

        log_exception(
            file_name="mstCropCategory_contract",
            function_name="editmstCropCategory1",
            payload=json_data,
            exc=e
        )


# =====================================================
# DELETE CROP CATEGORY
# =====================================================
def deletemstCropCategory1(json_data: dict):

    try:

        category = deletemstCropCategory(json_data)

        return JSONResponse(
            status_code=200,
            content={
                "status": "success",
                "message": "Crop category deleted",
                "data": {"id": category.id}
            }
        )

    except Exception as e:

        log_exception(
            file_name="mstCropCategory_contract",
            function_name="deletemstCropCategory1",
            payload=json_data,
            exc=e
        )
