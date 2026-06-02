from fastapi.responses import JSONResponse
from pydantic_core import to_json
from fastapi.responses import JSONResponse
from fastapi.encoders import jsonable_encoder
from citiesRepository import *
from CommonFunction import *

def GetCities1():
    try:
        Cities = GetCities()
        if not Cities:
            return JSONResponse(
                status_code=404,
                content=jsonable_encoder({
                    'status': 'not found',
                    'message': 'no cities found',
                    'data': []
                })
            )

        result_list = [to_json(city, city.id) for city in Cities]
        return JSONResponse(
            status_code=200,
            content=jsonable_encoder({
                'status': 'success',
                'message': 'cities retrieved successfully',
                'data': result_list
            })
        )
    except Exception as e:
        log_exception(
            file_name="tblCityContract",
            function_name="GetCities1",
            payload=None,
            exc=e
        )
        return JSONResponse({
            'status': 'error',
            'message': str(e),
            'data': []
        }), 500



def GetCitiesById1(json_data: dict):
    try:
        state_id = json_data.get('id')
        if not state_id:
            return JSONResponse(
                status_code=400,
                content=jsonable_encoder({'status': 'error', 'message': 'Missing "id"', 'data': {}})
            )

        city = GetCitiesById(state_id)
        if not city:
            return JSONResponse(
                status_code=404,
                content=jsonable_encoder({'status': 'not found', 'message': 'city not found', 'data': {}})
            )

        return JSONResponse(
            status_code=200,
            content=jsonable_encoder({'status': 'success', 'message': 'city found', 'data': to_json(city, city.id)})
        )

    except Exception as e:
        log_exception(
            file_name="tblCityContract",
            function_name="GetCitiesById1",
            payload=None,
            exc=e
        )
        return JSONResponse({
            'status': 'error',
            'message': str(e),
            'data': []
        }), 500


def GetCitiesByState_id1(json_data: dict):
    try:
        state_id = json_data.get('state_id')
        if not state_id:
            return JSONResponse(
                status_code=400,
                content=jsonable_encoder({'status': 'error', 'message': 'Missing "state_id"', 'data': []})
            )

        cities = GetCitiesByState_id(state_id)
        result_list = [to_json(city, city.id) for city in cities if city]

        if not result_list:
            return JSONResponse(
                status_code=404,
                content=jsonable_encoder({'status': 'not found', 'message': 'no cities found for this state ID', 'data': []})
            )

        return JSONResponse(
            status_code=200,
            content=jsonable_encoder({'status': 'success', 'message': 'cities found', 'data': result_list})
        )
    except Exception as e:
        log_exception(
            file_name="tblCityContract",
            function_name="GetCitiesByState_id1",
            payload=None,
            exc=e
        )
        return JSONResponse({
            'status': 'error',
            'message': str(e),
            'data': []
        }), 500


def GetCitiesByState_code1(json_data: dict):
    try:
        state_code = json_data.get('state_code')
        if not state_code:
            return JSONResponse(
                status_code=400,
                content=jsonable_encoder({'status': 'error', 'message': 'Missing "state_code"', 'data': []})
            )

        cities = GetCitiesByState_code(state_code)
        result_list = [to_json(city, city.id) for city in cities if city]

        if not result_list:
            return JSONResponse(
                status_code=404,
                content=jsonable_encoder({'status': 'not found', 'message': 'no cities found for this state_code', 'data': []})
            )

        return JSONResponse(
            status_code=200,
            content=jsonable_encoder({'status': 'success', 'message': 'cities found', 'data': result_list})
        )
    except Exception as e:
        log_exception(
            file_name="tblCityContract",
            function_name="GetCitiesByState_code1",
            payload=None,
            exc=e
        )
        return JSONResponse({
            'status': 'error',
            'message': str(e),
            'data': []
        }), 500





def GetCitiesByCountry_id1(json_data: dict):
    try:
        country_id = json_data.get('country_id')
        if not country_id:
            return JSONResponse(
                status_code=400,
                content=jsonable_encoder({'status': 'error', 'message': 'Missing "country_id"', 'data': []})
            )

        cities = GetCitiesByCountry_id(country_id)
        result_list = [to_json(city, city.id) for city in cities if city]

        if not result_list:
            return JSONResponse(
                status_code=404,
                content=jsonable_encoder({'status': 'not found', 'message': 'no cities found for this country ID', 'data': []})
            )

        return JSONResponse(
            status_code=200,
            content=jsonable_encoder({'status': 'success', 'message': 'cities found', 'data': result_list})
        )

    except Exception as e:
        log_exception(
            file_name="tblCityContract",
            function_name="GetCitiesByCountry_id1",
            payload=None,
            exc=e
        )
        return JSONResponse({
            'status': 'error',
            'message': str(e),
            'data': []
        }), 500



def GetCitiesByCountry_code1(json_data: dict):
    try:
        country_code = json_data.get('country_code')
        if not country_code:
            return JSONResponse(
                status_code=400,
                content=jsonable_encoder({'status': 'error', 'message': 'Missing "country_code"', 'data': []})
            )

        cities = GetCitiesByCountry_code(country_code)
        result_list = [to_json(city, city.id) for city in cities if city]

        if not result_list:
            return JSONResponse(
                status_code=404,
                content=jsonable_encoder({'status': 'not found', 'message': 'no cities found for this country_code', 'data': []})
            )

        return JSONResponse(
            status_code=200,
            content=jsonable_encoder({'status': 'success', 'message': 'cities found', 'data': result_list})
        )

    except Exception as e:
        log_exception(
            file_name="tblCityContract",
            function_name="GetCitiesByCountry_code1",
            payload=None,
            exc=e
        )
        return JSONResponse({
            'status': 'error',
            'message': str(e),
            'data': []
        }), 500

