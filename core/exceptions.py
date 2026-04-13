from rest_framework.views import exception_handler
from rest_framework.response import Response
from rest_framework import status


def custom_exception_handler(exc, context):
    response = exception_handler(exc, context)

    if response is not None:
        error_message = None
        if isinstance(response.data, dict):
            if 'detail' in response.data:
                error_message = str(response.data['detail'])
            else:
                error_message = response.data
        elif isinstance(response.data, list):
            error_message = response.data[0] if response.data else 'An error occurred'
        else:
            error_message = str(response.data)

        response.data = {
            'success': False,
            'data': None,
            'error': error_message,
            'meta': {}
        }

    return response
