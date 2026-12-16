"""SAM 평가 문항 정의.

문항·척도·이미지·문구를 바꾸려면 이 파일만 고치면 된다.
image가 None인 칸은 숫자만 보인다. 이미지는 static/img/ 아래에 둔다.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Set, Tuple


@dataclass(frozen=True)
class Point:
    value: str
    image: Optional[str] = None
    label: Optional[str] = None


@dataclass(frozen=True)
class Item:
    name: str                 # 폼 필드 이름
    title: str
    question: str
    points: Tuple[Point, ...]
    low: str = ""             # 왼쪽 끝 설명
    high: str = ""            # 오른쪽 끝 설명
    kind: str = "scale"       # scale | choice
    guide: str = ""           # 안내 화면에 보여 줄 설명

    @property
    def values(self) -> Set[str]:
        return {p.value for p in self.points}


def nine_point(images: Dict[int, str]) -> Tuple[Point, ...]:
    return tuple(Point(str(v), images.get(v)) for v in range(1, 10))


def sam_figures(prefix: str) -> Dict[int, str]:
    """SAM 그림 5장을 홀수 칸(1·3·5·7·9)에 둔다."""
    return {v: f"{prefix}_{i}.svg" for i, v in enumerate((1, 3, 5, 7, 9), start=1)}


ITEMS: Tuple[Item, ...] = (
    Item("valence", "Valence", "영상이 얼마나 긍정적 또는 부정적으로 느껴졌나요?",
         nine_point(sam_figures("Valence")), low="부정적", high="긍정적",
         guide="감정이 얼마나 긍정적인지 또는 부정적인지를 나타냅니다."),
    Item("arousal", "Arousal", "영상을 본 뒤 감정이 얼마나 각성됐나요?",
         nine_point(sam_figures("Arousal")), low="차분한 상태", high="각성한 상태",
         guide="감정의 각성 정도(얼마나 흥분되거나 들떴는지)를 나타냅니다."),
    Item("dominance", "Dominance", "영상을 보고 얼마나 무력감을 느꼈나요?",
         nine_point(sam_figures("Dominance")), low="무력감을 느낌", high="무력감을 안 느낌",
         guide="감정에 압도되어 느낀 무력감의 정도입니다. 무력감이 가장 클 때가 1입니다."),
    Item("liking", "Liking", "영상이 얼마나 좋았나요?",
         nine_point({1: "Unliking.svg", 3: "Semi_unliking.svg", 5: "Neutral.svg",
                     7: "Semi_liking.svg", 9: "Liking.svg"}),
         low="안 좋음", high="좋음",
         guide="영상(음악 장르)을 얼마나 좋아하는지를 나타냅니다."),
    Item("familiarity", "Familiarity", "이 영상을 얼마나 자주 봤나요?",
         tuple(Point(str(v), {1: "fm1.png", 5: "fm2.png"}.get(v)) for v in range(1, 6)),
         low="처음 봄", high="매일 봄",
         guide="뮤직비디오가 얼마나 친숙한지(얼마나 자주 봤는지)를 나타냅니다."),
    Item("emotion", "Emotion", "영상을 보고 어떤 감정이 들었나요?",
         (Point("joy", "Joy.svg", "즐거움"),
          Point("excited", "Excited.svg", "흥분"),
          Point("calm", "Calm.svg", "차분함"),
          Point("sad", "Sad.svg", "슬픔"),
          Point("fearful", "Fearful.svg", "두려움"),
          Point("angry", "Angry.svg", "화남")),
         kind="choice",
         guide="뮤직비디오를 보고 어떤 감정이 들었는지 하나를 고릅니다."),
)


def validate(form) -> Tuple[Dict[str, str], List[str]]:
    """폼 값에서 (유효한 응답, 빠진 문항 이름 목록)을 돌려준다."""
    answers, missing = {}, []
    for item in ITEMS:
        value = form.get(item.name, "")
        if value in item.values:
            answers[item.name] = value
        else:
            missing.append(item.name)
    return answers, missing
