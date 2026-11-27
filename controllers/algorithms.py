import os

from flask import Blueprint, abort, current_app, flash, redirect, render_template, send_file, url_for
from flask_login import login_required

from services import benchmark_charts, benchmark_service

bp = Blueprint("algorithms", __name__)
_cache = {}


def _results():
    if "res" not in _cache:
        _cache["res"] = benchmark_service.run(sizes=(100, 500, 2000))
    return _cache["res"]


@bp.route("/algorithms")
@login_required
def index():
    res = _results()
    return render_template("algorithms.html", res=res, v=benchmark_service.verdict(res),
                           charts=benchmark_charts.CHARTS)


@bp.route("/algorithms/run", methods=["POST"])
@login_required
def run():
    _cache["res"] = benchmark_service.run()     # 100 / 1,000 / 10,000 items (takes a few seconds)
    flash("Benchmark finished on 100, 1,000 and 10,000 items.", "success")
    return redirect(url_for("algorithms.index"))


@bp.route("/algorithms/<name>.png")
@login_required
def chart(name):
    if name not in benchmark_charts.CHARTS:
        abort(404)
    path = os.path.join(current_app.config["CHART_FOLDER"], f"benchmark_{name}.png")
    benchmark_charts.render(name, _results(), path)
    resp = send_file(path, mimetype="image/png", max_age=0)
    resp.headers["Cache-Control"] = "no-store"
    return resp
