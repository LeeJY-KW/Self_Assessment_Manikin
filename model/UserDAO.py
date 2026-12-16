"""MySQL 접근 계층.

SQL 문은 저장소에 포함되지 않는 ``security/sql.py``에서 가져온다.
함수 이름과 인자 순서는 서버에서 쓰는 버전(NEW_sam)과 같다.
"""
from __future__ import annotations

import logging
import random
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import List, Optional, Set, Tuple

import pymysql

from security import config, sql

log = logging.getLogger(__name__)


def _assessment_number(assessment_id) -> int:
    """'아이디/번호' 형식의 평가 ID에서 번호를 꺼낸다. 형식이 다르면 0."""
    try:
        return int(str(assessment_id).rsplit("/", 1)[1])
    except (IndexError, ValueError):
        return 0


@dataclass
class Progress:
    """참가자 한 명의 평가 진행 상황."""

    done: int                       # 평가를 마친 영상 수 (중복 제외)
    total: int                      # 전체 영상 수
    next_number: int                # 다음 평가 ID 번호 (기존 최대 번호 + 1)
    done_names: Set[str] = field(default_factory=set)
    remaining: List[tuple] = field(default_factory=list)  # (movie_name, movie_path, movie_emotion)

    @property
    def finished(self) -> bool:
        return not self.remaining

    @property
    def percent(self) -> float:
        return round(self.done / self.total * 100, 1) if self.total else 0.0


class UserDAO:
    @contextmanager
    def _cursor(self, commit: bool = False):
        db = config.DATABASE
        conn = pymysql.connect(
            host=db["HOST"],
            port=int(db.get("PORT", 3306)),
            user=db["USER"],
            passwd=db["PASSWORD"],
            db=db["DATABASE"],
            charset=db.get("CHARSET", "utf8mb4"),
        )
        try:
            with conn.cursor() as cur:
                yield cur
            if commit:
                conn.commit()
        finally:
            conn.close()

    # ── 회원 ─────────────────────────────────────────────
    def signin(self, userid: str, password_hash: str) -> bool:
        with self._cursor() as cur:
            cur.execute(sql.signin_sql(), (userid,))
            row = cur.fetchone()
        return row is not None and row[0] == password_hash

    def signup(self, userid, password, email, name, age, phone, gender):
        with self._cursor(commit=True) as cur:
            cur.execute(sql.signup_sql(), (userid, password, email, name, age, phone, 0, gender))

    def checkid(self, userid: str) -> bool:
        with self._cursor() as cur:
            cur.execute(sql.check_id_sql(), (userid,))
            return cur.fetchone() is not None

    def checkEmail(self, email: str) -> bool:
        # 예전 코드는 아이디 확인 SQL로 이메일을 검사해서 중복 이메일을 못 걸렀다.
        with self._cursor() as cur:
            cur.execute(sql.check_email_sql(), (email,))
            return cur.fetchone() is not None

    def changepw(self, user_id: str, password_hash: str) -> bool:
        """비밀번호를 바꾼다. 해당 아이디가 없으면 False.

        MySQL은 값이 그대로인 행을 '바뀐 행'으로 세지 않으므로 rowcount 대신 아이디 존재로 판단한다.
        """
        with self._cursor(commit=True) as cur:
            cur.execute(sql.check_id_sql(), (user_id,))
            if cur.fetchone() is None:
                return False
            cur.execute(sql.change_pwd_sql(), (password_hash, user_id))
        return True

    # ── 영상 ─────────────────────────────────────────────
    def movie_save(self, movie_name, movie_path, movie_emotion):
        with self._cursor(commit=True) as cur:
            cur.execute(sql.save_movie_sql(), (movie_name, movie_path, movie_emotion))

    def get_movie(self):
        with self._cursor() as cur:
            cur.execute(sql.get_movie_sql())
            return cur.fetchall()

    def get_movie_path(self):
        with self._cursor() as cur:
            cur.execute(sql.get_movie_path_sql())
            return cur.fetchall()

    def get_progress(self, userid: str) -> Progress:
        with self._cursor() as cur:
            cur.execute(sql.get_user_success_movie_sql(), (userid,))
            success_rows = cur.fetchall()          # (assessment_movie, assessment_id)
            cur.execute(sql.get_movie_sql())
            movies = cur.fetchall()                # (movie_name, movie_path, movie_emotion)
        done_names = {row[0] for row in success_rows}
        remaining = [m for m in movies if m[0] not in done_names]
        last = max((_assessment_number(row[1]) for row in success_rows), default=0)
        return Progress(
            done=len(movies) - len(remaining),
            total=len(movies),
            next_number=last + 1,
            done_names=done_names,
            remaining=remaining,
        )

    @staticmethod
    def pick_next(progress: Progress) -> Optional[tuple]:
        return random.choice(progress.remaining) if progress.remaining else None

    # ── 평가 ─────────────────────────────────────────────
    def save_movie_assessment(self, assessment_id, userid, movie_name, valance, arousal, dominance,
                              liking, familiarity, emotion, video_start, video_end) -> bool:
        """평가를 저장한다. 이미 평가한 영상이면 저장하지 않고 False."""
        with self._cursor(commit=True) as cur:
            cur.execute(sql.get_user_success_movie_sql(), (userid,))
            if any(row[0] == movie_name for row in cur.fetchall()):
                log.warning("duplicate assessment skipped user=%s movie=%s", userid, movie_name)
                return False
            vals = (assessment_id, userid, movie_name, valance, arousal, dominance,
                    liking, familiarity, emotion, 0, video_start, video_end)
            try:
                cur.execute(sql.save_movie_assessment_sql(), vals)
            except pymysql.IntegrityError:
                log.warning("duplicate assessment id skipped id=%s", assessment_id)
                return False
        return True

    def can_export(self) -> bool:
        return hasattr(sql, "export_assessment_sql")

    def export_assessments(self) -> Tuple[List[str], tuple]:
        """(열 이름 목록, 행 목록)을 돌려준다. security/sql.py에 export_assessment_sql()이 필요하다."""
        with self._cursor() as cur:
            cur.execute(sql.export_assessment_sql())
            columns = [d[0] for d in cur.description]
            return columns, cur.fetchall()
