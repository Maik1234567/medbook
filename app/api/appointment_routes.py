"""REST: appointments and transitions between their states."""
from flask import jsonify

from app.domain.enums import Role

from .blueprint import api
from .schemas import BookIn, CompleteIn, parse
from .security import auth_required, container, current_user
from .serializers import appointment_to_dict
from .utils import json_body


def _respond(appt, status: int = 200):
    facade = container().booking
    return jsonify(appointment_to_dict(appt, facade.allowed_actions(current_user(), appt))), status


@api.post("/appointments")
@auth_required(Role.PATIENT, Role.ADMIN)
def create_appointment():
    dto = parse(BookIn, json_body())
    appt = container().booking.book(current_user(), dto.doctor_id, dto.starts_at, dto.reason,
                                    patient_id=dto.patient_id)
    return _respond(appt, 201)


@api.get("/appointments/<int:appointment_id>")
@auth_required()
def get_appointment(appointment_id: int):
    return _respond(container().booking.get_for(current_user(), appointment_id))


@api.post("/appointments/<int:appointment_id>/cancel")
@auth_required()
def cancel_appointment(appointment_id: int):
    return _respond(container().booking.cancel(current_user(), appointment_id))


@api.post("/appointments/<int:appointment_id>/confirm")
@auth_required(Role.DOCTOR, Role.ADMIN)
def confirm_appointment(appointment_id: int):
    return _respond(container().booking.confirm(current_user(), appointment_id))


@api.post("/appointments/<int:appointment_id>/complete")
@auth_required(Role.DOCTOR, Role.ADMIN)
def complete_appointment(appointment_id: int):
    dto = parse(CompleteIn, json_body())
    return _respond(container().booking.complete(current_user(), appointment_id, dto.notes))


@api.post("/appointments/<int:appointment_id>/no-show")
@auth_required(Role.DOCTOR, Role.ADMIN)
def no_show_appointment(appointment_id: int):
    return _respond(container().booking.mark_no_show(current_user(), appointment_id))
