import os
import json
from typing import Any, Dict

import boto3

cognito = boto3.client("cognito-idp")

USER_POOL_ID = os.environ["USER_POOL_ID"]
CLIENT_ID = os.environ["USER_POOL_CLIENT_ID"]


def _get_input(event: Dict[str, Any], key: str) -> Dict[str, Any]:
    args = event.get("arguments") or {}
    value = args.get(key) or {}
    if not isinstance(value, dict):
        return {}
    return value


def _sign_up(event: Dict[str, Any]) -> Dict[str, Any]:
    data = _get_input(event, "input")

    email = (data.get("email") or "").strip()
    password = data.get("password") or ""
    role = (data.get("role") or "").strip()

    if not email or not password or not role:
        raise ValueError("email, password, and role are required")

    if role not in {"Doctor", "Receptionist", "Admin"}:
        raise ValueError("role must be Doctor, Receptionist, or Admin")

    # Create user without sending email
    cognito.admin_create_user(
        UserPoolId=USER_POOL_ID,
        Username=email,
        UserAttributes=[
            {"Name": "email", "Value": email},
            {"Name": "email_verified", "Value": "true"},
        ],
        MessageAction="SUPPRESS",
    )

    # Set permanent password
    cognito.admin_set_user_password(
        UserPoolId=USER_POOL_ID,
        Username=email,
        Password=password,
        Permanent=True,
    )

    # Add to group based on role
    cognito.admin_add_user_to_group(
        UserPoolId=USER_POOL_ID,
        Username=email,
        GroupName=role,
    )

    return {
        "userId": email,
        "email": email,
        "role": role,
    }


def _sign_in(event: Dict[str, Any]) -> Dict[str, Any]:
    data = _get_input(event, "input")

    email = (data.get("email") or "").strip()
    password = data.get("password") or ""

    if not email or not password:
        raise ValueError("email and password are required")

    resp = cognito.initiate_auth(
        AuthFlow="USER_PASSWORD_AUTH",
        AuthParameters={"USERNAME": email, "PASSWORD": password},
        ClientId=CLIENT_ID,
    )

    auth_result = resp.get("AuthenticationResult")
    if not auth_result:
        # This means Cognito gave us a challenge (e.g. NEW_PASSWORD_REQUIRED) instead of tokens
        challenge = resp.get("ChallengeName", "UNKNOWN_CHALLENGE")
        raise Exception(
            f"Cognito returned challenge '{challenge}' instead of tokens. "
            "User may need to complete a password change or additional auth step."
        )

    access_token = auth_result.get("AccessToken")
    id_token = auth_result.get("IdToken")
    refresh_token = auth_result.get("RefreshToken")

    if not access_token or not id_token:
        raise Exception("Cognito did not return tokens for this user")

    # Look up user groups for role
    groups_resp = cognito.admin_list_groups_for_user(
        UserPoolId=USER_POOL_ID,
        Username=email,
    )
    groups = groups_resp.get("Groups") or []
    role = groups[0]["GroupName"] if groups else "Doctor"

    return {
        "accessToken": access_token,
        "idToken": id_token,
        "refreshToken": refresh_token,
        "user": {
            "userId": email,
            "email": email,
            "role": role,
        },
    }


def handler(event: Dict[str, Any], _context: Any) -> Any:
    field = event.get("info", {}).get("fieldName")

    if field == "signUp":
        return _sign_up(event)
    if field == "signIn":
        return _sign_in(event)

    raise ValueError(f"Unsupported field {field}")
