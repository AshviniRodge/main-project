
from pydantic_core import to_json
from countriesRepository import *
from CommonFunction import *
from fastapi.responses import JSONResponse
from fastapi.encoders import jsonable_encoder

# def GetCountries1():
#     try:
#         countries = GetCountries()
#         if not countries:
#             return JSONResponse(
#                 status_code=404,
#                 content=jsonable_encoder({
#                     'status': 'not found',
#                     'message': 'no countries found',
#                     'data': []
#                 })
#             )
#
#         result_list = [to_json(country, country.id) for country in countries]
#         return JSONResponse(
#             status_code=200,
#             content=jsonable_encoder({
#                 'status': 'success',
#                 'message': 'countries retrieved successfully',
#                 'data': result_list
#             })
#         )
#
#     except Exception as e:
#         log_exception(
#             file_name="tblCountryContract",
#             function_name="GetCountries1",
#             payload=None,
#             exc=e
#         )
#         return JSONResponse({
#             'status': 'error',
#             'message': str(e),
#             'data': []
#         }), 500
def GetCountries1():
    try:
        countries = GetCountries()

        if not countries:
            return JSONResponse(
                status_code=404,
                content={
                    "status": "not found",
                    "message": "no countries found",
                    "data": []
                }
            )

        result_list = [serialize_country(c) for c in countries]

        return JSONResponse(
            status_code=200,
            content={
                "status": "success",
                "message": "countries retrieved successfully",
                "data": result_list
            }
        )

    except Exception as e:
        log_exception(
            file_name="tblCountryContract",
            function_name="GetCountries1",
            payload=None,
            exc=e
        )
        return JSONResponse(
            status_code=500,
            content={
                "status": "error",
                "message": str(e),
                "data": []
            }
        )


def GetCountriesById1(json_data: dict):
    try:
        country_id = json_data.get('id')
        if not country_id:
            return JSONResponse(
                status_code=400,
                content=jsonable_encoder({
                    'status': 'error',
                    'message': 'Missing "id"',
                    'data': {}
                })
            )

        country = GetCountriesById(country_id)
        if not country:
            return JSONResponse(
                status_code=404,
                content=jsonable_encoder({
                    'status': 'not found',
                    'message': 'country not found',
                    'data': {}
                })
            )

        return JSONResponse(
            status_code=200,
            content=jsonable_encoder({
                'status': 'success',
                'message': 'country found',
                'data': to_json(country, country.id)
            })
        )
    except Exception as e:
        log_exception(
            file_name="tblCountryContract",
            function_name="GetCountriesById1",
            payload=None,
            exc=e
        )
        return JSONResponse({
            'status': 'error',
            'message': str(e),
            'data': []
        }), 500




def GetCountriesByPhonecode1(json_data: dict):
    try:
        phonecode = json_data.get('phonecode')
        if not phonecode:
            return JSONResponse(
                status_code=400,
                content=jsonable_encoder({
                    'status': 'error',
                    'message': 'Missing "phonecode"',
                    'data': []
                })
            )

        countries = GetCountriesByPhonecode(phonecode)
        result_list = [to_json(c, c.id) for c in countries if c]

        if not result_list:
            return JSONResponse(
                status_code=404,
                content=jsonable_encoder({
                    'status': 'not found',
                    'message': 'no countries found for this phone code',
                    'data': []
                })
            )

        return JSONResponse(
            status_code=200,
            content=jsonable_encoder({
                'status': 'success',
                'message': 'countries found',
                'data': result_list
            })
        )
    except Exception as e:
        log_exception(
            file_name="tblCountryContract",
            function_name="GetCountriesByPhonecode1",
            payload=None,
            exc=e
        )
        return JSONResponse({
            'status': 'error',
            'message': str(e),
            'data': []
        }), 500




def GetCountriesByRegion_id1(json_data: dict):
    try:
        region_id = json_data.get('region_id')
        if not region_id:
            return JSONResponse(
                status_code=400,
                content=jsonable_encoder({
                    'status': 'error',
                    'message': 'Missing "region_id"',
                    'data': []
                })
            )

        countries = GetCountriesByRegion_id(region_id)
        result_list = [to_json(c, c.id) for c in countries if c]

        if not result_list:
            return JSONResponse(
                status_code=404,
                content=jsonable_encoder({
                    'status': 'not found',
                    'message': 'no countries found for this region',
                    'data': []
                })
            )

        return JSONResponse(
            status_code=200,
            content=jsonable_encoder({
                'status': 'success',
                'message': 'countries found',
                'data': result_list
            })
        )
    except Exception as e:
        log_exception(
            file_name="tblCountryContract",
            function_name="GetCountriesByRegion_id1",
            payload=None,
            exc=e
        )
        return JSONResponse({
            'status': 'error',
            'message': str(e),
            'data': []
        }), 500


