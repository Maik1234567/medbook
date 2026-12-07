"""REST: звіти для адміністрації (JSON або CSV)."""
from datetime import timedelta

from flask import Response, jsonify, request

from app.domain.enums import Role
from app.services.reports import ReportParams

from .blueprint import api
from .security import auth_required, container
from .utils import arg_date


@api.get("/reports/<slug>")
@auth_required(Role.ADMIN)
def report(slug: str):
    c = container()
    today = c.clock.today()
    params = ReportParams(start=arg_date("from", today - timedelta(days=30)), end=arg_date("to", today),
                          group_by=request.args.get("group_by") or None)
    result = c.reports.create(slug).generate(params)   # Factory → Template Method (+ Strategy)
    if request.args.get("format") == "csv":
        filename = f"{slug}_{params.start}_{params.end}.csv"
        return Response(result.to_csv(), content_type="text/csv; charset=utf-8",
                        headers={"Content-Disposition": f'attachment; filename="{filename}"'})
    return jsonify(result.to_dict())
