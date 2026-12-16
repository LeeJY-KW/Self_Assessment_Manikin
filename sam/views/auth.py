"""로그인·회원가입·로그아웃."""
from __future__ import annotations

import re
from datetime import date
from typing import List, Optional

from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from model.UserDAO import UserDAO
from security.password_hash import PasswordHash
from security.usertemp import UserTemp

bp = Blueprint("auth", __name__)

ID_RE = re.compile(r"^[A-Za-z0-9_]{6,20}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PHONE_PARTS = (re.compile(r"^\d{2,3}$"), re.compile(r"^\d{3,4}$"), re.compile(r"^\d{4}$"))
GENDERS = {"male": "남", "female": "여"}


def _safe_next(target: Optional[str]) -> str:
    # 다른 사이트로 넘어가지 않도록 같은 사이트 경로만 허용
    if target and target.startswith("/") and not target.startswith("//"):
        return target
    return url_for("survey.index")


@bp.route("/signin", methods=["GET", "POST"])
def signin():
    if request.method == "POST":
        userid = request.form.get("ID", "").strip()
        password = request.form.get("Password", "")
        if userid and password and UserDAO().signin(userid, PasswordHash().password_hash(password)):
            session.clear()
            session["username"] = userid
            flash(f"반갑습니다, {userid}님.", "success")
            return redirect(_safe_next(request.args.get("next")))
        flash("아이디 또는 비밀번호가 맞지 않아요.", "error")
    return render_template("login.html", form=request.form)


def _validate_signup(form) -> List[str]:
    errors = []
    userid = form.get("ID", "").strip()
    password = form.get("Password", "")
    phone = [form.get(f"Phone{i}", "").strip() for i in (1, 2, 3)]

    required = ("ID", "Password", "RepeatPassword", "Name", "Email", "Gender", "Age")
    if any(not form.get(k, "").strip() for k in required) or not all(phone):
        errors.append("모든 항목을 입력해 주세요.")
        return errors
    if not ID_RE.match(userid):
        errors.append("아이디는 영문·숫자·밑줄로 6~20자여야 해요.")
    if not 8 <= len(password) <= 25:
        errors.append("비밀번호는 8~25자여야 해요.")
    if password != form.get("RepeatPassword", ""):
        errors.append("비밀번호 확인이 일치하지 않아요.")
    if not EMAIL_RE.match(form.get("Email", "").strip()):
        errors.append("이메일 형식을 확인해 주세요.")
    if not all(p.match(v) for p, v in zip(PHONE_PARTS, phone)):
        errors.append("전화번호를 숫자로 정확히 입력해 주세요.")
    if form.get("Gender") not in GENDERS:
        errors.append("성별을 선택해 주세요.")
    try:
        birth = date.fromisoformat(form.get("Age", ""))
        if not date(1900, 1, 1) <= birth <= date.today():
            raise ValueError
    except ValueError:
        errors.append("생년월일을 확인해 주세요.")
    return errors


@bp.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        form = request.form
        errors = _validate_signup(form)
        dao = UserDAO()
        if not errors and dao.checkid(form["ID"].strip()):
            errors.append("이미 사용 중인 아이디예요.")
        if not errors and dao.checkEmail(form["Email"].strip()):
            errors.append("이미 가입된 이메일이에요.")
        if errors:
            for e in errors:
                flash(e, "error")
            return render_template("signup.html", form=form, genders=GENDERS)

        phone = "-".join(form.get(f"Phone{i}", "").strip() for i in (1, 2, 3))
        temp = UserTemp()
        temp.setup(form["ID"].strip(), PasswordHash().password_hash(form["Password"]),
                   form["Email"].strip(), form["Name"].strip(), form["Age"], phone, form["Gender"])
        temp.saveuser()
        flash("가입이 완료됐어요. 로그인해 주세요.", "success")
        return redirect(url_for("auth.signin"))
    return render_template("signup.html", form={}, genders=GENDERS)


@bp.route("/forgotpassword")
def forgot_password():
    # 예전 주소로 들어온 경우 안내만 한다. 비밀번호 재설정은 관리자 화면에서 한다.
    flash("비밀번호를 잊었다면 연구 담당자에게 문의해 주세요.", "info")
    return redirect(url_for("auth.signin"))


@bp.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("survey.index"))
