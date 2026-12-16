"""평가 흐름: 홈 → 안내 → 영상 평가 → (휴식) → 완료."""
from __future__ import annotations

import logging
from typing import Optional

from flask import Blueprint, current_app, flash, redirect, render_template, request, session, url_for

from model.UserDAO import UserDAO

from ..scales import ITEMS, validate
from ..web import current_user, login_required

bp = Blueprint("survey", __name__)
log = logging.getLogger(__name__)


@bp.route("/")
def index():
    progress = UserDAO().get_progress(current_user()) if current_user() else None
    return render_template("index.html", progress=progress)


@bp.route("/samtest")
@login_required
def intro():
    progress = UserDAO().get_progress(current_user())
    if progress.finished:
        return redirect(url_for("survey.done"))
    return render_template("intro.html", progress=progress,
                           rest_every=current_app.config["REST_EVERY"], items=ITEMS)


def _current_video(dao: UserDAO, progress):
    """세션에 지금 보여 주는 영상을 고정해 둔다. 새로고침해도 영상이 바뀌지 않는다."""
    current = session.get("current_video")
    if current and current["name"] not in progress.done_names \
            and any(m[0] == current["name"] for m in progress.remaining):
        return current
    movie = dao.pick_next(progress)
    current = {"name": movie[0], "path": movie[1]}
    session["current_video"] = current
    return current


@bp.route("/samtest/trial", methods=["GET", "POST"])
@login_required
def trial():
    dao = UserDAO()
    user = current_user()
    progress = dao.get_progress(user)
    if progress.finished:
        session.pop("current_video", None)
        return redirect(url_for("survey.done"))

    video = _current_video(dao, progress)

    if request.method == "POST":
        answers, missing = validate(request.form)
        if request.form.get("video_name") != video["name"]:
            # 다른 탭에서 이미 넘어간 경우: 저장하지 않고 현재 영상으로 돌려보낸다
            flash("화면이 바뀌어 응답을 저장하지 않았어요. 이 영상을 다시 평가해 주세요.", "error")
            return redirect(url_for("survey.trial"))
        start, end = _timestamp(request.form.get("start_time")), _timestamp(request.form.get("end_time"))
        if start is None or end is None or end < start:
            # 영상을 끝까지 재생하지 않았거나 스크립트가 막힌 경우
            flash("영상 시청 기록이 없어요. 영상을 처음부터 끝까지 다시 봐 주세요.", "error")
            return redirect(url_for("survey.trial"))
        if missing:
            flash("빠진 문항이 있어요. 모든 문항에 답해 주세요.", "error")
            return render_template("survey.html", progress=progress, video=video, items=ITEMS,
                                   answers=answers, missing=missing, watched=True,
                                   start_time=start, end_time=end)

        saved = dao.save_movie_assessment(
            f"{user}/{progress.next_number}", user, video["name"],
            answers["valence"], answers["arousal"], answers["dominance"],
            answers["liking"], answers["familiarity"], answers["emotion"],
            start, end,
        )
        log.info("assessment user=%s video=%s saved=%s", user, video["name"], saved)
        session.pop("current_video", None)

        done = progress.done + 1
        rest_every = current_app.config["REST_EVERY"]
        if done >= progress.total:
            return redirect(url_for("survey.done"))
        if rest_every and done % rest_every == 0:
            return redirect(url_for("survey.rest"))
        return redirect(url_for("survey.trial"))

    return render_template("survey.html", progress=progress, video=video, items=ITEMS,
                           answers={}, missing=[], watched=False, start_time="", end_time="")


def _timestamp(value) -> Optional[int]:
    """브라우저가 보낸 Unix 시각(ms). 숫자가 아니면 None."""
    try:
        number = int(value)
    except (TypeError, ValueError):
        return None
    return number if number > 0 else None


@bp.route("/samtest/rest")
@login_required
def rest():
    progress = UserDAO().get_progress(current_user())
    if progress.finished:
        return redirect(url_for("survey.done"))
    return render_template("rest.html", progress=progress)


@bp.route("/samtest/done")
@login_required
def done():
    progress = UserDAO().get_progress(current_user())
    if not progress.finished:
        return redirect(url_for("survey.intro"))
    return render_template("done.html", progress=progress)
