from flask import Blueprint, render_template
from flask_login import current_user, login_required

from services import recommendation_engine

bp = Blueprint("recommendations", __name__)


@bp.route("/recommendations")
@login_required
def index():
    recs = recommendation_engine.build(current_user.id)
    return render_template("recommendations.html", recs=recs)
