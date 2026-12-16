"""관리자: 평가 결과 CSV 내보내기."""
from __future__ import annotations

import csv
import io
from datetime import datetime

import logging

from flask import Blueprint, Response, flash, redirect, render_template, request, url_for

from model.UserDAO import UserDAO
from security.password_hash import PasswordHash

from ..web import admin_required, current_user

bp = Blueprint("admin", __name__, url_prefix="/admin")
log = logging.getLogger(__name__)


@bp.route("/")
@admin_required
def home():
    dao = UserDAO()
    return render_template("admin.html", can_export=dao.can_export(),
                           movie_count=len(dao.get_movie()))


@bp.route("/password", methods=["POST"])
@admin_required
def reset_password():
    """참가자가 비밀번호를 잊었을 때 관리자가 새 비밀번호로 바꿔 준다."""
    userid = request.form.get("userid", "").strip()
    password = request.form.get("password", "")
    if not userid or not 8 <= len(password) <= 25:
        flash("아이디와 8~25자 새 비밀번호를 입력해 주세요.", "error")
    elif UserDAO().changepw(userid, PasswordHash().password_hash(password)):
        log.info("password reset user=%s by=%s", userid, current_user())
        flash(f"{userid}님의 비밀번호를 바꿨어요.", "success")
    else:
        flash(f"{userid} 아이디를 찾을 수 없어요.", "error")
    return redirect(url_for("admin.home"))


@bp.route("/export.csv")
@admin_required
def export_csv():
    columns, rows = UserDAO().export_assessments()
    buf = io.StringIO()
    buf.write("﻿")  # 엑셀에서 한글이 깨지지 않도록 BOM 추가
    writer = csv.writer(buf)
    writer.writerow(columns)
    writer.writerows(rows)
    filename = f"sam_assessments_{datetime.now():%Y%m%d_%H%M}.csv"
    return Response(buf.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": f'attachment; filename="{filename}"'})
