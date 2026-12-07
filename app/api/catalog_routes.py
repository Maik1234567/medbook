"""REST: публічний каталог лікарів і вільні слоти."""
from flask import jsonify, request

from app.domain.errors import NotFoundError, ValidationError

from .blueprint import api
from .security import container
from .serializers import doctor_to_dict, slot_to_dict, specialization_to_dict
from .utils import arg_date, arg_int


@api.get("/clinic")
def clinic():
    s = container().settings.load()
    return jsonify(clinic_name=s.clinic_name, clinic_phone=s.clinic_phone, clinic_address=s.clinic_address,
                   booking_horizon_days=s.booking_horizon_days)


@api.get("/specializations")
def specializations():
    return jsonify([specialization_to_dict(s) for s in container().specializations.list()])


@api.get("/doctors")
def doctors():
    items = container().doctors.list_doctors(specialization_id=arg_int("specialization_id"),
                                             q=request.args.get("q", ""))
    return jsonify([doctor_to_dict(d) for d in items])


@api.get("/doctors/<int:doctor_id>")
def doctor(doctor_id: int):
    d = container().doctors.get_doctor(doctor_id)
    if d is None or not d.is_active:
        raise NotFoundError("Лікаря не знайдено")
    return jsonify(doctor_to_dict(d))


@api.get("/doctors/<int:doctor_id>/slots")
def doctor_slots(doctor_id: int):
    day = arg_date("date")
    if day is None:
        raise ValidationError("Вкажіть дату: ?date=РРРР-ММ-ДД")
    doc, slots = container().booking.available_slots(doctor_id, day)
    return jsonify(doctor_id=doc.id, date=day.isoformat(), slot_minutes=doc.slot_minutes,
                   slots=[slot_to_dict(s) for s in slots])
