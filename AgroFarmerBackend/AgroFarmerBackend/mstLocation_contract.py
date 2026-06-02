from mstLocation_Repository import *
from CommonFunction import *
from fastapi.responses import JSONResponse
from fastapi.encoders import jsonable_encoder


# =====================================================
# VALIDATION
# =====================================================
def validate_location_payload(json_data: dict):
    
    if json_data.get("nvcharLocationName"):
        name = str(json_data["nvcharLocationName"]).strip()
        if len(name) < 1:
            return "Location name is required"
    
    if json_data.get("fltLatitude"):
        try:
            lat = float(json_data["fltLatitude"])
            if lat < -90 or lat > 90:
                return "Latitude must be between -90 and 90"
        except:
            return "Invalid latitude"
    
    if json_data.get("fltLongitude"):
        try:
            lon = float(json_data["fltLongitude"])
            if lon < -180 or lon > 180:
                return "Longitude must be between -180 and 180"
        except:
            return "Invalid longitude"
    
    return None


# =====================================================
# GET ALL LOCATIONS
# =====================================================
def GetmstLocation1():
    try:

        rows = GetmstLocation()

        if not rows:
            return JSONResponse(
                status_code=404,
                content={
                    "status": "error",
                    "message": "No locations found",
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
                "message": "Locations fetched successfully",
                "data": result
            }
        )

    except Exception as e:

        log_exception(
            file_name="mstLocation_contract",
            function_name="GetmstLocation1",
            payload={},
            exc=e
        )

        return JSONResponse(
            status_code=500,
            content={"status": "error", "message": str(e), "data": []}
        )


# =====================================================
# GET LOCATIONS BY CITY
# =====================================================
def GetmstLocationByCityId1(json_data: dict):

    try:

        city_id = json_data.get("intCityId")

        if not city_id:
            return JSONResponse(
                status_code=400,
                content={
                    "status": "error",
                    "message": "intCityId is required",
                    "data": []
                }
            )

        rows = GetmstLocationByCityId(city_id)

        result = [to_json(r, r.id) for r in rows]

        return JSONResponse(
            status_code=200,
            content={
                "status": "success",
                "message": "Locations fetched successfully",
                "data": jsonable_encoder(result)
            }
        )

    except Exception as e:

        log_exception(
            file_name="mstLocation_contract",
            function_name="GetmstLocationByCityId1",
            payload=json_data,
            exc=e
        )


# =====================================================
# SAVE LOCATION
# =====================================================
def savemstLocation1(json_data: dict):

    try:

        validation_error = validate_location_payload(json_data)

        if validation_error:
            return JSONResponse(
                status_code=400,
                content={
                    "status": "error",
                    "message": validation_error,
                    "data": {}
                }
            )

        location = savemstLocation(json_data)

        if not location:
            return JSONResponse(
                status_code=400,
                content={
                    "status": "error",
                    "message": "Failed to save location. Please check your data.",
                    "data": {}
                }
            )

        return JSONResponse(
            status_code=200,
            content={
                "status": "success",
                "message": "Location saved successfully",
                "data": jsonable_encoder(to_json(location, location.id))
            }
        )

    except Exception as e:

        log_exception(
            file_name="mstLocation_contract",
            function_name="savemstLocation1",
            payload=json_data,
            exc=e
        )


# =====================================================
# EDIT LOCATION
# =====================================================
def editmstLocation1(json_data: dict):

    try:

        if not json_data.get("id"):
            return JSONResponse(
                status_code=400,
                content={"status": "error", "message": "id required"}
            )

        location = editmstLocation(json_data)

        return JSONResponse(
            status_code=200,
            content={
                "status": "success",
                "message": "Location updated",
                "data": jsonable_encoder(to_json(location, location.id))
            }
        )

    except Exception as e:

        log_exception(
            file_name="mstLocation_contract",
            function_name="editmstLocation1",
            payload=json_data,
            exc=e
        )


# =====================================================
# DELETE LOCATION
# =====================================================
def deletemstLocation1(json_data: dict):

    try:

        location = deletemstLocation(json_data)

        return JSONResponse(
            status_code=200,
            content={
                "status": "success",
                "message": "Location deleted",
                "data": {"id": location.id}
            }
        )

    except Exception as e:

        log_exception(
            file_name="mstLocation_contract",
            function_name="deletemstLocation1",
            payload=json_data,
            exc=e
        )
