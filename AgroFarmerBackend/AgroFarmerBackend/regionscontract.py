
from pydantic_core import to_json
from fastapi.responses import JSONResponse
from fastapi.encoders import jsonable_encoder
from regionsRepository import *
from CommonFunction import *



#
def to_dict(region) -> dict:
    return {
        "id": region.id,
        "name": getattr(region, "name", None),
    }


def to_dict(region):
    return {
        "id": region.id,
        "name": region.name,
        "translations": region.translations,
        "created_at": None if region.created_at in ["0000-00-00 00:00:00", "0000-00-00 00:00:00.0"] else region.created_at,
        "updated_at": None if region.updated_at in ["0000-00-00 00:00:00", "0000-00-00 00:00:00.0"] else region.updated_at,
        "flag": region.flag,
        "wikiDataId": region.wikiDataId,
    }


def GetRegions1():
    try:
        regions = GetRegions()
        if not regions:
            return JSONResponse(
                status_code=404,
                content={"status": "not found", "message": "no Regions found", "data": []}
            )

        result = [to_dict(r) for r in regions]

        return JSONResponse(
            status_code=200,
            content={
                "status": "success",
                "message": "Regions retrieved successfully",
                "data": result
            }
        )

    except Exception as e:
        return JSONResponse(
            status_code=404,
            content={"status": "error", "message": str(e), "data": []}
        )
# def GetRegions1():
#     try:
#         regions = GetRegions()
#         if not regions:
#             return {"status": "not found", "message": "no Regions found", "data": []}
#
#         result_list = [to_dict(r) for r in regions]
#         return {"status": "success", "message": "Regions retrieved successfully", "data": result_list}
#
#     except Exception as e:
#         return {"status": "error", "message": str(e), "data": []}
#
# def GetRegionsById1(json_data: dict):
#     try:
#         region_id = json_data.get("id")
#         if not region_id:
#             return {"status": "error", "message": 'Missing "id"', "data": {}}
#
#         region = GetRegionsById(region_id)
#         if not region:
#             return {"status": "not found", "message": "Region not found", "data": {}}
#
#         return {"status": "success", "message": "Region found", "data": to_dict(region)}
#
#     except Exception as e:
#         return {"status": "error", "message": str(e), "data": {}}




# def GetRegions1():
#     try:
#         regions = GetRegions()
#         if not regions:
#             return JSONResponse(
#                 status_code=404,
#                 content=jsonable_encoder({
#                     "status": "not found",
#                     "message": "no Regions found",
#                     "data": []
#                 })
#             )
#
#         result_list = [to_dict(r) for r in regions]
#         return JSONResponse(
#             status_code=200,
#             content=jsonable_encoder({
#                 "status": "success",
#                 "message": "Regions retrieved successfully",
#                 "data": result_list
#             })
#         )
#     except Exception as e:
#         log_exception(
#             file_name="tblRegionContract",
#             function_name="GetRegions1",
#             payload=request.get_json(silent=True),
#             exc=e
#         )
#         return JSONResponse({
#             'status': 'error',
#             'message': str(e),
#             'data': []
#         }), 500


def GetRegionsById1(json_data: dict):
    try:
        region_id = json_data.get("id")
        if not region_id:
            return JSONResponse(
                status_code=404,
                content=jsonable_encoder({
                    "status": "error",
                    "message": 'Missing "id"',
                    "data": {}
                })
            )

        region = GetRegionsById(region_id)
        if not region:
            return JSONResponse(
                status_code=404,
                content=jsonable_encoder({
                    "status": "not found",
                    "message": "Region not found",
                    "data": {}
                })
            )

        return JSONResponse(
            status_code=200,
            content=jsonable_encoder({
                "status": "success",
                "message": "Region found",
                "data": to_dict(region)
            })
        )

    except Exception as e:
        log_exception(
            file_name="tblRegionContract",
            function_name="GetRegionsById1",
            payload=request.get_json(silent=True),
            exc=e
        )
        return JSONResponse({
            'status': 'error',
            'message': str(e),
            'data': []
        }), 404
