import requests
from backend.app.utils.exceptions import ServiceUnavailableException, GatewayTimeoutException, InternalError


def service_request(service, method, url, **kwargs):
    """Make an HTTP request and return the response."""

    try:
        response = requests.request(
            method,
            url, 
            **kwargs,
            timeout=45
        )

        response.raise_for_status()

        return response.json()
        
    except requests.Timeout:
        raise GatewayTimeoutException(f"{service} request timed out.")

    except requests.ConnectionError:
        raise ServiceUnavailableException(f"Unable to connect to {service}.")

    except requests.RequestException as err_msg:
        raise InternalError(f"Error: {err_msg}")   