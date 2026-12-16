"""회원가입 정보를 모아 DB에 저장한다."""
from model.UserDAO import UserDAO


class UserTemp:
    def __init__(self):
        self.userid = self.password = self.email = self.username = None
        self.age = self.phone = self.gender = None

    def setup(self, userid, password, email, username, age, phone, gender):
        self.userid, self.password, self.email = userid, password, email
        self.username, self.age, self.phone, self.gender = username, age, phone, gender

    def saveuser(self):
        UserDAO().signup(self.userid, self.password, self.email, self.username,
                         self.age, self.phone, self.gender)
