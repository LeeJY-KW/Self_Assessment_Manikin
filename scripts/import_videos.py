"""static/Video/<감정>/*.mp4 를 sam_movie 테이블에 등록한다.

    python scripts/import_videos.py            # 새 영상만 등록
    python scripts/import_videos.py --dry-run  # 등록할 목록만 보기

이미 등록된 영상(이름 기준)은 건너뛴다. 감정은 폴더 이름을 그대로 쓴다.
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "security"))
sys.path.insert(0, str(ROOT))

from model.UserDAO import UserDAO  # noqa: E402

VIDEO_DIR = ROOT / "static" / "Video"
EXTENSIONS = {".mp4", ".webm"}


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dry-run", action="store_true", help="DB에 쓰지 않고 목록만 출력")
    args = parser.parse_args()

    if not VIDEO_DIR.is_dir():
        sys.exit(f"영상 폴더가 없습니다: {VIDEO_DIR}")

    dao = UserDAO()
    registered = {row[0] for row in dao.get_movie()}
    added = skipped = 0
    for emotion_dir in sorted(p for p in VIDEO_DIR.iterdir() if p.is_dir()):
        for video in sorted(emotion_dir.iterdir()):
            if video.suffix.lower() not in EXTENSIONS:
                continue
            name = video.stem
            if name in registered:
                skipped += 1
                continue
            path = video.relative_to(ROOT / "static").as_posix()
            print(f"+ {emotion_dir.name:8} {path}")
            if not args.dry_run:
                dao.movie_save(name, path, emotion_dir.name)
            registered.add(name)
            added += 1
    print(f"새로 등록 {added}개, 이미 있음 {skipped}개" + (" (dry-run)" if args.dry_run else ""))


if __name__ == "__main__":
    main()
