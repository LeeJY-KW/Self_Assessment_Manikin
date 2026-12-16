"""UserDAO가 쓰는 SQL 문. 테이블 구조는 deploy/schema.sql 참고."""


def signup_sql():
    return 'INSERT INTO sam_user VALUES (%s, %s, %s, %s, %s, %s, %s, %s)'


def signin_sql():
    return 'SELECT user_password FROM sam_user WHERE user_id = %s'


def change_pwd_sql():
    return 'UPDATE sam_user SET user_password = %s WHERE user_id = %s'


def check_id_sql():
    return 'SELECT user_id FROM sam_user WHERE user_id = %s'


def check_email_sql():
    return 'SELECT user_email FROM sam_user WHERE user_email = %s'


def save_movie_sql():
    return 'INSERT INTO sam_movie(movie_name, movie_path, movie_emotion) VALUES (%s, %s, %s)'


def get_movie_sql():
    return 'SELECT movie_name, movie_path, movie_emotion FROM sam_movie'


def get_movie_path_sql():
    return 'SELECT movie_path FROM sam_movie'


def get_user_success_movie_sql():
    return 'SELECT assessment_movie, assessment_id FROM sam_assessment WHERE assessment_user = %s'


def save_movie_assessment_sql():
    return ('INSERT INTO sam_assessment(assessment_id, assessment_user, assessment_movie, '
            'assessment_valence, assessment_arousal, assessment_dominance, assessment_liking, '
            'assessment_familiarity, assessment_emotion, assessment_session, '
            'assessment_video_start, assessment_video_end) '
            'VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)')


def export_assessment_sql():
    # 관리자 CSV 내보내기. 열 이름이 CSV 머리글이 된다.
    return ('SELECT a.*, m.movie_emotion AS movie_label '
            'FROM sam_assessment a LEFT JOIN sam_movie m ON m.movie_name = a.assessment_movie '
            'ORDER BY a.assessment_user, a.assessment_video_start')
