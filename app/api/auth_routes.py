"""REST: реєстрація, вхід, поточний користувач."""
from flask import jsonify

from .blueprint import api
from .schemas import LoginIn, RegisterIn, parse
from .security import auth_required, container, current_user
from .serializers import user_to_dict
from .utils import json_body


@api.post("/auth/register")
def register():
    dto = parse(RegisterIn, json_body())
    token, patient = container().auth.register_patient(dto.full_name, dto.email, dto.phone, dto.password,
                                                       dto.birth_date)
    return jsonify(token=token, user=user_to_dict(patient)), 201


@api.post("/auth/login")
def login():
    dto = parse(LoginIn, json_body())
    token, user = container().auth.login(dto.email, dto.password)
    return jsonify(token=token, user=user_to_dict(user))


@api.get("/auth/me")
@auth_required()
def me():
    return jsonify(user_to_dict(current_user()))
