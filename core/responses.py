from rest_framework.response import Response
from rest_framework import status


def success_response(data=None, message=None, status_code=status.HTTP_200_OK, meta=None):
    payload = {
        'success': True,
        'data': data,
        'error': None,
        'meta': meta or {}
    }
    if message:
        payload['meta']['message'] = message
    return Response(payload, status=status_code)


def error_response(error, status_code=status.HTTP_400_BAD_REQUEST, data=None):
    return Response({
        'success': False,
        'data': data,
        'error': error,
        'meta': {}
    }, status=status_code)


def created_response(data=None, message='Created successfully'):
    return success_response(data=data, message=message, status_code=status.HTTP_201_CREATED)
