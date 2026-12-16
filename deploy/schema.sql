-- SAM 데이터베이스 테이블 (MySQL 8 / MariaDB)
-- 실행: sudo mysql sam < deploy/schema.sql
-- 열 순서는 security/sql.py의 INSERT 문과 맞춰야 한다.

CREATE TABLE IF NOT EXISTS sam_user (
    user_id        VARCHAR(20)  NOT NULL,
    user_password  CHAR(128)    NOT NULL,          -- sha512 hex
    user_email     VARCHAR(255) NOT NULL,
    user_name      VARCHAR(50)  NOT NULL,
    user_age       VARCHAR(10)  NOT NULL,          -- 생년월일 YYYY-MM-DD
    user_phone     VARCHAR(20)  NOT NULL,          -- 010-1234-5678
    user_check     TINYINT      NOT NULL DEFAULT 0,
    user_gender    VARCHAR(10)  NOT NULL,
    PRIMARY KEY (user_id),
    UNIQUE KEY uq_user_email (user_email)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS sam_movie (
    movie_name     VARCHAR(255) NOT NULL,          -- 확장자를 뺀 파일 이름
    movie_path     VARCHAR(500) NOT NULL,          -- static/ 기준 경로. 예: Video/Joy/abc.mp4
    movie_emotion  VARCHAR(20)  NOT NULL,          -- 폴더 이름(Angry, Calm, Excited, Fearful, Joy, Sad)
    PRIMARY KEY (movie_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS sam_assessment (
    assessment_id          VARCHAR(50)  NOT NULL,  -- 아이디/번호
    assessment_user        VARCHAR(20)  NOT NULL,
    assessment_movie       VARCHAR(255) NOT NULL,
    assessment_valence     VARCHAR(10)  NOT NULL,
    assessment_arousal     VARCHAR(10)  NOT NULL,
    assessment_dominance   VARCHAR(10)  NOT NULL,
    assessment_liking      VARCHAR(10)  NOT NULL,
    assessment_familiarity VARCHAR(10)  NOT NULL,
    assessment_emotion     VARCHAR(20)  NOT NULL,
    assessment_session     INT          NOT NULL DEFAULT 0,
    assessment_video_start BIGINT       NULL,      -- 재생 시작 (Unix ms, 브라우저 시각)
    assessment_video_end   BIGINT       NULL,      -- 재생 종료 (Unix ms, 브라우저 시각)
    PRIMARY KEY (assessment_id),
    UNIQUE KEY uq_user_movie (assessment_user, assessment_movie),
    KEY ix_assessment_user (assessment_user)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
