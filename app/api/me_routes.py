"""REST: особистий кабінет поточного користувача (пацієнта або лікаря)."""
from datetime import timedelta

from flask import jsonify, request

from app.domain.enums import AppointmentStatus, Role
from app.domain.errors import ValidationError
from app.infrastructure.repositories import AppointmentFilter

from .blueprint import api
from .schemas import ProfileIn, parse
from .security import auth_required, container, current_user
from .serializers import appointment_to_dict, hours_to_list, notification_to_dict, user_to_dict
from .utils import arg_date, day_start, json_body


@api.get("/me/profile")
@auth_required()
def my_profile():
    return jsonify(user_to_dict(current_user()))


@api.patch("/me/profile")
@auth_required()
def update_my_profile():
    dto = parse(ProfileIn, json_body())
    user = container().profiles.update(current_user(), dto.model_dump(exclude_unset=True))
    return jsonify(user_to_dict(user))


@api.get("/me/appointments")
@auth_required(Role.PATIENT, Role.DOCTOR)
def my_appointments():
    c, user = container(), current_user()
    flt = AppointmentFilter()
    if user.role is Role.PATIENT:
        flt.patient_id = user.id
    else:
        flt.doctor_id = user.id

    now = c.clock.now()
    scope = request.args.get("scope", "all")
    if scope == "upcoming":
        flt.start_from = now - timedelta(hours=1)
        flt.statuses = AppointmentStatus.active()
    elif scope == "past":
        flt.start_before = now
        flt.newest_first = True
    elif scope != "all":
        raise ValidationError("scope має бути upcoming, past або all")

    day = arg_date("date")
    if day:
        flt.start_from, flt.start_before = day_start(day), day_start(day) + timedelta(days=1)
    start, end = arg_date("from"), arg_date("to")
    if start:
        flt.start_from = day_start(start)
    if end:
        flt.start_before = day_start(end) + timedelta(days=1)
    if request.args.get("status"):
        try:
            flt.statuses = [AppointmentStatus(request.args["status"])]
        except ValueError as exc:
            raise ValidationError("Невідомий статус запису") from exc

    resolve = c.booking.actions_resolver(user)
    return jsonify([appointment_to_dict(a, resolve(a)) for a in c.appointments.find(flt)])


@api.get("/me/notifications")
@auth_required()
def my_notifications():
    items = container().notifications.for_user(current_user().id)
    return jsonify([notification_to_dict(n) for n in items])


@api.get("/me/working-hours")
@auth_required(Role.DOCTOR)
def my_working_hours():
    return jsonify(hours_to_list(current_user().working_hours))  # type: ignore[attr-defined]
