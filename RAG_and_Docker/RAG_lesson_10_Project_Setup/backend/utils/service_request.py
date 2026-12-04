import requests
from fastapi import HTTPException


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
        
    except requests.Timeout:

        raise HTTPException(
            status_code=503,
            detail=f"{service} request timed out."
        )

    except requests.ConnectionError:

        raise HTTPException(
            status_code=503,
            detail=f"Unable to connect to {service}."
        )

    except requests.HTTPError:

        raise HTTPException(
            status_code=response.status_code,
            detail=f"Error: {response.reason}"
        )

    except requests.RequestException as err_msg:

        raise HTTPException(
            status_code=500,
            detail=f"Error: {err_msg}"
        )

    return response.json()