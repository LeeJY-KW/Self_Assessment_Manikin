// 영상 평가 화면
// - 재생 버튼으로 시작, 탐색 막대 없음 (건너뛰기 방지)
// - 재생 시작·종료 시각(Unix ms)을 숨은 필드에 기록
// - 영상이 끝나야 평가 문항이 열림, 빠진 문항 안내
(function () {
  const video = document.getElementById("stimulus");
  const ratings = document.getElementById("ratings");
  const hint = document.getElementById("watch-hint");
  const playBtn = document.getElementById("play-btn");
  const fill = document.getElementById("playbar-fill");
  const timeLeft = document.getElementById("time-left");
  const startInput = document.getElementById("start-time");
  const endInput = document.getElementById("end-time");
  const form = document.getElementById("rating-form");
  const missingMsg = document.getElementById("missing-msg");
  if (!video || !ratings || !form) return;

  const setHint = (text, done) => {
    hint.lastElementChild.textContent = text;
    hint.classList.toggle("done", !!done);
  };

  function play() {
    video.play().then(() => {
      playBtn.hidden = true;
    }).catch(() => {
      playBtn.hidden = false;
      setHint("재생 버튼을 눌러 영상을 시작해 주세요.");
    });
  }
  playBtn.addEventListener("click", play);

  // 이미 다 본 상태(빠진 문항으로 되돌아온 경우)가 아니면 자동 재생을 시도
  if (ratings.disabled) play();

  video.addEventListener("playing", () => {
    if (!startInput.value) startInput.value = Date.now();
    setHint("영상을 끝까지 봐 주세요.");
  });

  // 재생 중 일시정지되면(탭 전환 등) 다시 재생 버튼을 보여 준다
  video.addEventListener("pause", () => {
    if (!video.ended) playBtn.hidden = false;
  });

  video.addEventListener("timeupdate", () => {
    if (!video.duration) return;
    fill.style.width = (video.currentTime / video.duration) * 100 + "%";
    const left = Math.max(0, Math.ceil(video.duration - video.currentTime));
    timeLeft.textContent = video.ended ? "" : "남은 시간 " + Math.floor(left / 60) + ":" + String(left % 60).padStart(2, "0");
  });

  video.addEventListener("ended", () => {
    endInput.value = Date.now();
    fill.style.width = "100%";
    timeLeft.textContent = "";
    ratings.disabled = false;
    setHint("평가 문항이 열렸어요. 아래로 내려 답해 주세요.", true);
    ratings.scrollIntoView({ behavior: "smooth", block: "start" });
  });

  video.addEventListener("error", () => {
    setHint("영상을 불러오지 못했어요. 아래 '다시 불러오기'를 누르거나 연구 담당자에게 알려 주세요.");
  });

  // 답하면 빨간 표시 해제
  form.addEventListener("change", (e) => {
    const item = e.target.closest(".item");
    if (item) item.classList.remove("is-missing");
    if (!form.querySelector(".item.is-missing")) missingMsg.hidden = true;
  });

  // 제출 전 빠진 문항 확인
  form.addEventListener("submit", (e) => {
    const missing = [...form.querySelectorAll(".item")].filter(
      (item) => !item.querySelector("input[type=radio]:checked")
    );
    missing.forEach((item) => item.classList.add("is-missing"));
    if (missing.length) {
      e.preventDefault();
      missingMsg.hidden = false;
      missing[0].scrollIntoView({ behavior: "smooth", block: "start" });
      return;
    }
    form.querySelector("button[type=submit]").disabled = true;  // 중복 제출 방지
  });
})();
