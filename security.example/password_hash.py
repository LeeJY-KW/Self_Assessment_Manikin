"""비밀번호 해시. 기존 서버 DB와 호환되도록 sha512 hex를 그대로 쓴다."""
import hashlib


class PasswordHash:
    def password_hash(self, password):
        return hashlib.sha512(password.encode("utf-8")).hexdigest()
