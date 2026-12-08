"""REST: адмін-панель (роль admin)."""
from datetime import timedelta

from flask import jsonify, request

from app.domain.enums import AppointmentStatus, Role
from app.domain.errors import ValidationError
from app.infrastructure.repositories import AppointmentFilter

from .blueprint import api
from .schemas import (DoctorCreateIn, DoctorUpdateIn, PatientAdminCreateIn, PatientAdminUpdateIn, PatientPatchIn,
                      SettingsIn, SpecializationIn, WorkingHoursIn, parse)
from .security import auth_required, container, current_user
from .serializers import (appointment_to_dict, doctor_to_dict, notification_to_dict, specialization_to_dict,
                          user_to_dict)
from .utils import arg_date, arg_int, day_start, json_body

admin_only = auth_required(Role.ADMIN)


@api.get("/admin/stats")
@admin_only
def admin_stats():
    return jsonify(container().admin.stats())


# ---------------------------------------------------------------- спеціалізації
@api.get("/admin/specializations")
@admin_only
def admin_specializations():
    return jsonify([specialization_to_dict(s) for s in container().specializations.list()])


@api.post("/admin/specializations")
@admin_only
def admin_create_specialization():
    dto = parse(SpecializationIn, json_body())
    return jsonify(specialization_to_dict(container().admin.create_specialization(dto.name, dto.description))), 201


@api.put("/admin/specializations/<int:spec_id>")
@admin_only
def admin_update_specialization(spec_id: int):
    dto = parse(SpecializationIn, json_body())
    return jsonify(specialization_to_dict(container().admin.update_specialization(spec_id, dto.name,
                                                                                  dto.description)))


@api.delete("/admin/specializations/<int:spec_id>")
@admin_only
def admin_delete_specialization(spec_id: int):
    container().admin.delete_specialization(spec_id)
    return "", 204


# ------------------------------------------------------------------------ лікарі
@api.get("/admin/doctors")
@admin_only
def admin_doctors():
    items = container().doctors.list_doctors(include_inactive=True, q=request.args.get("q", ""),
                                             specialization_id=arg_int("specialization_id"))
    return jsonify([doctor_to_dict(d) for d in items])


@api.post("/admin/doctors")
@admin_only
def admin_create_doctor():
    dto = parse(DoctorCreateIn, json_body())
    return jsonify(doctor_to_dict(container().admin.create_doctor(dto.model_dump()))), 201


@api.get("/admin/doctors/<int:doctor_id>")
@admin_only
def admin_get_doctor(doctor_id: int):
    return jsonify(doctor_to_dict(container().admin.get_doctor(doctor_id)))


@api.put("/admin/doctors/<int:doctor_id>")
@admin_only
def admin_update_doctor(doctor_id: int):
    dto = parse(DoctorUpdateIn, json_body())
    return jsonify(doctor_to_dict(container().admin.update_doctor(doctor_id, dto.model_dump(exclude_unset=True))))


@api.delete("/admin/doctors/<int:doctor_id>")
@admin_only
def admin_deactivate_doctor(doctor_id: int):
    container().admin.deactivate_doctor(doctor_id)
    return "", 204


@api.put("/admin/doctors/<int:doctor_id>/working-hours")
@admin_only
def admin_working_hours(doctor_id: int):
    body = json_body()
    if not isinstance(body, list):
        raise ValidationError("Очікується список інтервалів [{weekday, start, end}]")
    hours = [parse(WorkingHoursIn, item).model_dump() for item in body]
    return jsonify(doctor_to_dict(container().admin.set_working_hours(doctor_id, hours)))


# ---------------------------------------------------------------------- пацієнти
@api.get("/admin/patients")
@admin_only
def admin_patients():
    return jsonify([user_to_dict(p) for p in container().patients.list_patients(request.args.get("q", ""))])


@api.post("/admin/patients")
@admin_only
def admin_create_patient():
    dto = parse(PatientAdminCreateIn, json_body())
    patient, temporary_password = container().admin.create_patient(dto.model_dump())
    return jsonify({**user_to_dict(patient), "temporary_password": temporary_password}), 201


@api.put("/admin/patients/<int:patient_id>")
@admin_only
def admin_update_patient(patient_id: int):
    dto = parse(PatientAdminUpdateIn, json_body())
    return jsonify(user_to_dict(container().admin.update_patient(patient_id, dto.model_dump(exclude_unset=True))))


@api.patch("/admin/patients/<int:patient_id>")
@admin_only
def admin_patch_patient(patient_id: int):
    dto = parse(PatientPatchIn, json_body())
    return jsonify(user_to_dict(container().admin.set_patient_active(patient_id, dto.is_active)))


# ------------------------------------------------------------------------ записи
@api.get("/admin/appointments")
@admin_only
def admin_appointments():
    flt = AppointmentFilter(doctor_id=arg_int("doctor_id"), patient_id=arg_int("patient_id"))
    if request.args.get("status"):
        try:
            flt.statuses = [AppointmentStatus(request.args["status"])]
        except ValueError as exc:
            raise ValidationError("Невідомий статус запису") from exc
    start, end = arg_date("from"), arg_date("to")
    if start:
        flt.start_from = day_start(start)
    if end:
        flt.start_before = day_start(end) + timedelta(days=1)
    c = container()
    resolve = c.booking.actions_resolver(current_user())
    return jsonify([appointment_to_dict(a, resolve(a)) for a in c.appointments.find(flt)])


# ------------------------------------------------------ сповіщення, аудит, налаштування
@api.get("/admin/notifications")
@admin_only
def admin_notifications():
    items = container().notifications.latest(channel=request.args.get("channel") or None)
    return jsonify([notification_to_dict(n) for n in items])


@api.get("/admin/audit-log")
@admin_only
def admin_audit_log():
    return jsonify(container().audit.latest())


@api.post("/admin/reminders/run")
@admin_only
def admin_run_reminders():
    return jsonify(sent=container().reminders.send_due_reminders())


@api.get("/admin/settings")
@admin_only
def admin_get_settings():
    return jsonify(container().admin.get_settings().to_dict())


@api.put("/admin/settings")
@admin_only
def admin_update_settings():
    dto = parse(SettingsIn, json_body())
    return jsonify(container().admin.update_settings(dto.model_dump()).to_dict())
