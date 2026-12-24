# 갤럭시 Z 폴드 8에서 인터넷 없이 코딩 에이전트 돌리기

기준일 2026-12-21. 출발점은 Paolo Rosson(@redp314)이 2026-12-20 X에 올린 글이다([원문](https://x.com/redp314/status/2134637189506236817)). 그는 비행기 모드의 폴드 8에서 Termux 안의 코딩 에이전트 pi를 자작 NPU 엔진에 붙여 Qwen4-35B-A3B를 초당 약 20토큰으로 돌렸다고 썼다. **그 엔진은 공개되지 않았다.** 그가 "오픈소스냐"는 답글에 "Not yet! Still working on some fine tuning!"이라고 답했고([답글](https://x.com/redp314/status/2134659874189705226)), 그의 GitHub(`pangoleen`)에도 해당 저장소가 없다. 그래서 이 문서는 같은 구성을 **공개된 부품만으로** 최대한 가깝게 만드는 절차다.

## 한눈에 보기

| 층 | 원글의 구성 | 이 문서의 기본 경로 | 상태 |
|---|---|---|---|
| 기기 | 폴드 8, 램 16GB | 폴드 8 (12GB·16GB 둘 다 다룬다) | 16GB는 1TB 모델에만 있다 |
| 터미널 | Termux + tmux | Termux 0.118.3 (F-Droid) + tmux | [확인] |
| 에이전트 | pi | pi (`@earendil-works/pi-coding-agent` 1.10.0) | [확인] Termux 공식 문서 있음 |
| 추론 엔진 | 자작 순수 C Hexagon NPU 엔진 (비공개) | llama.cpp `llama-server` (Termux 패키지, CPU) | [미검증] 기기에서 미실행 |
| 모델 | Qwen4-35B-A3B, 약 2.5bpw 자작 양자화, 램 약 10GB | 16GB: Unsloth `Qwen4-35B-A3B` UD-IQ2_XXS / UD-IQ1_S GGUF · 12GB: Unsloth `Qwen3.5-9B` / `Qwen3.5-4B` Q4_0 | [확인] 파일·크기 |
| 연결 | pi → 로컬 엔드포인트 (`fold8-npu`) | pi `models.json` → `http://127.0.0.1:9931/v1` | [미검증] |
| 속도 | 초당 약 20토큰 (본인 보고) | **초당 약 8~12토큰으로 추정**, 첫 응답까지 수 분 | [미검증] 폴드 8 실측 없음 |

상태 표기:
- **[확인]** 인용한 공식 문서·저장소·모델 페이지에 그대로 있다.
- **[미검증]** 폴드 8 실기에서 돌려 보지 않았다. 문서의 명령·플래그를 이 문서가 엮었거나, 근거 문서가 없거나, 다른 기기의 수치에서 추정했다.

**이 문서의 명령은 실제 폴드 8에서 한 번도 실행하지 않았다.** 속도는 모두 남의 기기에서 잰 값이거나 그 값에서 낸 추정이다. 내 폰의 숫자는 8단계의 `llama-bench`로 직접 잰다.

### 먼저 알아 둘 세 가지

1. **같은 속도는 공개 부품으로 안 나온다.** 원글의 약 20토큰은 NPU 전용 자작 엔진의 결과다. 공개된 llama.cpp CPU 경로는 직전 세대 칩(Snapdragon 8 Elite, 램 24GB)에서 같은 모델로 디코드 11.25 tok/s, 프롬프트 읽기 약 60 tok/s를 냈다([Kyoufi 포크 README의 CPU 기준선](https://github.com/Kyoufi/llama.cpp-sm8750-hexagon)). pi는 시스템 프롬프트와 도구 결과로 수천 토큰을 보내므로 첫 응답까지 몇 분이 걸린다.
2. **램이 관건이다.** 폴드 8은 256GB·512GB·1TB 모델이 12GB, 1TB 한 가지만 16GB다([GSMArena](https://m.gsmarena.com/samsung_galaxy_z_fold8-ampp-14673.php)). 원작자는 "12GB면 안드로이드가 램을 너무 먹어 쓸 수 있는 게 6GB 정도"라고 답했다.
3. **Opus급은 아니다.** Artificial Analysis Intelligence Index에서 Qwen4-35B-A3B는 24(xhigh), Claude Opus 5.5는 55(max)다([비교 페이지](https://artificialanalysis.ai/models/comparisons/qwen4-35b-a3b-vs-claude-opus-5-5)). 게다가 폰에 들어가는 1~2비트 양자화본은 원 정밀도보다 품질이 더 낮다. 작은 스크립트·웹 페이지·리팩터링 수준을 기대한다.

## 준비물

- 폴드 8, Android 개발자 옵션을 켤 수 있는 상태.
- 저장 공간 약 25GB 이상. Qwen4 UD-IQ2_XXS는 두 파일 합계 23.40GB다.
- 처음 한 번은 Wi-Fi. 패키지·pi·모델을 미리 받아 둔다. 이후로는 네트워크가 필요 없다.
- 충전기. 작성자도 "배터리가 평소보다 훨씬 빨리 닳는다"고 답했다.

내 폰의 램은 Termux 설치 후 이렇게 본다.

```sh
grep MemTotal /proc/meminfo
```

16GB 모델이면 약 15GB, 12GB 모델이면 약 11GB가 나온다. 이 값으로 4단계의 모델을 고른다.

## 1. Termux 설치 [확인]

Google Play판이 아니라 **F-Droid 또는 GitHub 릴리스**에서 받는다. pi 문서가 "Do not use the deprecated Google Play build"라고 적었고([pi termux.md](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/termux.md)), Termux README도 Play판을 기능이 빠진 실험 브랜치로 소개한다([termux-app](https://github.com/termux/termux-app)).

- 안정판은 v0.118.3이다([F-Droid](https://f-droid.org/en/packages/com.termux/), [GitHub 릴리스](https://github.com/termux/termux-app/releases)).
- Termux와 플러그인(Termux:API 등)은 같은 출처에서 받는다. 출처마다 서명 키가 달라 섞어 설치할 수 없다.

## 2. 안드로이드가 Termux를 죽이지 않게 하기 [확인]

Android 12 이상은 자식 프로세스가 32개를 넘거나 CPU를 오래 쓰는 프로세스를 죽인다. 터미널에 `[Process completed (signal 9)]`가 찍힌다([Termux README](https://github.com/termux/termux-app)). 추론 서버가 바로 그 대상이다.

- **설정 화면에서 끄기(Android 14 이상)**: 설정의 휴대전화 정보에서 빌드번호를 7번 눌러 개발자 옵션을 켠다. 개발자 옵션에서 **"Disable child process restrictions"**를 켠다. 한국어 One UI에서 이 항목의 표기는 확인하지 못했다. 개발자 옵션을 끄면 이 값도 원래대로 돌아간다([설명 문서](https://github.com/agnostic-apollo/Android-Docs/blob/master/en/docs/apps/processes/phantom-cached-and-empty-processes.md)).
- **PC의 adb로 끄기**: 같은 문서의 명령이다.

  ```sh
  adb shell "settings put global settings_enable_monitor_phantom_procs false"
  ```

- Termux 앱의 배터리 최적화를 끈다. Termux README가 권하는 조치다.
- 작업할 때는 Termux에서 화면이 꺼져도 CPU가 잠들지 않게 잡는다([termux-wake-lock](https://github.com/termux/termux-tools/blob/master/scripts/termux-wake-lock.in)).

  ```sh
  termux-wake-lock      # 끝나면 termux-wake-unlock
  ```

## 3. 패키지와 pi 설치 [확인]

```sh
pkg update && pkg upgrade
pkg install nodejs git tmux curl llama-cpp
npm install -g --ignore-scripts @earendil-works/pi-coding-agent
pi --version
```

- `pkg update` 줄과 npm 줄은 pi의 Termux 문서 그대로다. pi 문서의 설치 패키지는 `nodejs git`이고, 나머지는 이 문서가 더했다([pi termux.md](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/termux.md)). `llama-cpp`와 `tmux`는 Termux 공식 패키지다([llama-cpp build.sh](https://github.com/termux/termux-packages/blob/master/packages/llama-cpp/build.sh), 2026-12-21 기준 llama-cpp 1.2.0 · nodejs 26.15.1 · tmux 3.8a).
- pi는 패키지 이름이 바뀌었다. 옛 `@mariozechner/pi-coding-agent`는 0.73.1에서 멈췄다. 지금은 `@earendil-works/pi-coding-agent` 1.10.0이고 Node.js 22.19 이상이 필요하다([npm](https://www.npmjs.com/package/@earendil-works/pi-coding-agent), [저장소](https://github.com/earendil-works/pi)).
- pi 문서에 따르면 Termux에서 텍스트 입력·파일 도구·셸 명령이 된다. 클립보드 이미지 붙여넣기는 안 된다.

tmux 안에서 pi를 쓰면 Shift+Enter와 Enter가 구별되지 않는다. pi의 tmux 문서대로 `~/.tmux.conf`에 두 줄을 넣는다([pi tmux.md](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/tmux.md)).

```sh
cat >> ~/.tmux.conf <<'EOF'
set -g extended-keys on
set -g extended-keys-format csi-u
EOF
tmux kill-server; tmux
```

설치된 llama.cpp 실행 파일 이름을 확인한다. 업스트림 문서는 `llama-server`와 `llama serve` 두 이름을 쓴다. Termux 패키지가 어느 쪽을 깔았는지는 확인하지 못했다 [미검증].

```sh
ls $PREFIX/bin | grep -i llama
```

이 문서의 명령은 `llama-server`로 적는다. 목록에 `llama-server`가 없고 `llama`만 있으면 `llama-server` 자리에 `llama serve`를 쓴다.

## 4. 모델 받기 (Wi-Fi에서)

Qwen4-35B-A3B는 총 35B 파라미터 중 토큰마다 3B만 쓰는 MoE 모델이다. 여기에 20B짜리 n-gram 임베딩 표("engram")가 따로 붙는다([모델 카드](https://huggingface.co/Qwen/Qwen4-35B-A3B)). Unsloth GGUF는 이 표를 두 번째 파일로 떼어 두었다. llama.cpp는 이 표를 램에 올리지 않고 저장소에서 필요한 줄만 읽을 수 있다([Unsloth Qwen4 가이드](https://unsloth.ai/docs/models/qwen4)). 그래서 램에 올라가야 하는 것은 첫 번째 파일 크기다.

| 양자화 | 첫 파일(램에 올라갈 부분) | 둘째 파일(engram, 저장소에서 읽음) | 합계 | 맞는 기기 |
|---|---|---|---|---|
| UD-IQ1_S | 9.75GB | 11.52GB | 21.27GB | 16GB 기본값. 원작자의 "약 10GB"와 가장 가깝다 |
| UD-IQ2_XXS | 11.88GB | 11.52GB | 23.40GB | 16GB에서 품질 우선. 램이 빠듯하다 |

크기는 Hugging Face 파일 목록의 값(10진 GB)이다([unsloth/Qwen4-35B-A3B-GGUF](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/tree/main)) [확인]. Unsloth가 잰 원본 대비 첫 토큰 일치율은 UD-IQ1_S 80.10%, UD-IQ2_XS 85.42%다. 1~2비트 양자화본은 같은 말을 반복하는 일이 있어서 Unsloth는 `min_p=0.01`, `presence_penalty=1.5`를 권한다.

**16GB 폴드 8 — UD-IQ1_S로 시작한다.**

```sh
mkdir -p ~/models/qwen4 && cd ~/models/qwen4
B=https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/resolve/main/UD-IQ1_S
curl -L -C - -O $B/Qwen4-35B-A3B-UD-IQ1_S-00001-of-00002.gguf
curl -L -C - -O $B/Qwen4-35B-A3B-UD-IQ1_S-00002-of-00002.gguf
```

UD-IQ2_XXS를 쓰려면 위의 `UD-IQ1_S` 세 군데를 `UD-IQ2_XXS`로 바꾼다. 두 URL 모두 2026-12-21에 HTTP 200을 돌려준다. `-C -`는 끊긴 다운로드를 이어 받는다.

모델 파일은 Termux 홈(`~/`) 안에 둔다. `/sdcard` 쪽은 안드로이드의 공유 저장소 계층을 거쳐 읽기가 느려질 수 있다 [미검증].

**12GB 폴드 8 — Qwen3.5-9B 또는 4B의 Q4_0 한 파일을 쓴다.** 원글의 모델은 아니지만 파일 하나가 통째로 램에 들어가는 크기다. Q4_0은 llama.cpp Hexagon 백엔드의 지원 현황표에서 행렬곱(`MUL_MAT`)이 HTP 지원으로 나오는 형식이라([Hexagon.csv](https://github.com/ggml-org/llama.cpp/blob/master/docs/ops/Hexagon.csv)) 9단계의 NPU 시험에도 같은 파일을 쓴다.

| 파일 | 크기(바이트) | 크기(10진 GB) | 고르는 기준 |
|---|---|---|---|
| `unsloth/Qwen3.5-9B-GGUF` / `Qwen3.5-9B-Q4_0.gguf` | 5,379,417,312 | 5.38GB | 품질 우선. 원작자가 말한 "쓸 수 있는 6GB"에 빠듯하다 |
| `unsloth/Qwen3.5-4B-GGUF` / `Qwen3.5-4B-Q4_0.gguf` | 2,583,221,408 | 2.58GB | 안정 우선. 컨텍스트와 다른 앱에 램이 남는다 |

크기는 Hugging Face 파일 목록 API의 값이다([9B 목록](https://huggingface.co/unsloth/Qwen3.5-9B-GGUF/tree/main), [4B 목록](https://huggingface.co/unsloth/Qwen3.5-4B-GGUF/tree/main), 2026-12-21 조회) [확인].

```sh
mkdir -p ~/models/qwen35 && cd ~/models/qwen35
curl -L -C - -O https://huggingface.co/unsloth/Qwen3.5-9B-GGUF/resolve/main/Qwen3.5-9B-Q4_0.gguf
# 또는 4B
curl -L -C - -O https://huggingface.co/unsloth/Qwen3.5-4B-GGUF/resolve/main/Qwen3.5-4B-Q4_0.gguf
```

받은 뒤 `ls -l`의 바이트 수가 위 표와 같은지 본다. 이 두 모델을 폴드 8에서 돌려 본 기록은 없다 [미검증].

12GB에서 원글의 모델(Qwen4)에 더 가까이 가 보려면 다음 두 가지가 있다. 둘 다 확인된 경로가 아니다 [미검증]. 원작자의 2026-12-07 첫 시연은 12GB 폴드 8에서 램 6GB만 쓰고 나머지를 저장소에서 읽는 자작 엔진이었고, 공개 엔진으로 같은 일을 한 기록은 찾지 못했다.

- 위의 Qwen4 UD-IQ1_S를 그대로 쓰고, llama.cpp의 mmap이 안 쓰는 전문가 가중치를 저장소에서 다시 읽게 둔다. 저장소 읽기가 잦아지면 디코드가 크게 느려진다.
- engram이 없는 이전 세대 MoE 한 파일을 쓴다. `unsloth/Qwen3-Coder-30B-A3B-Instruct-GGUF`의 UD-IQ1_S는 8.91GB, UD-IQ2_XXS는 10.33GB다([파일 목록](https://huggingface.co/unsloth/Qwen3-Coder-30B-A3B-Instruct-GGUF/tree/main)). 이 모델은 파일 전체가 램에 올라가야 한다.

## 5. 추론 서버 띄우기 [미검증]

tmux 창 하나를 서버에 쓴다.

```sh
tmux new -s llm
llama-server \
  -m ~/models/qwen4/Qwen4-35B-A3B-UD-IQ1_S-00001-of-00002.gguf \
  -lm mmap -lzm on -ot per_layer_token_embd=CPU \
  -c 16384 -ctk q8_0 -ctv q8_0 --cache-ram 512 \
  --host 127.0.0.1 --port 9931 -a qwen4
```

- `-m`에는 첫 파일만 준다. 둘째 파일은 같은 폴더에서 자동으로 읽는다(Unsloth 가이드의 `--model …-00001-of-00002.gguf` 예와 같다).
- `-lm mmap -lzm on -ot per_layer_token_embd=CPU`는 Unsloth 가이드가 engram을 저장소에서 필요할 때만 읽게 하는 플래그 묶음이다([Unsloth](https://unsloth.ai/docs/models/qwen4)).
- `-c 16384`는 컨텍스트 길이다. llama.cpp Android 문서는 처음에 컨텍스트를 작게 잡으라고 경고한다. 크게 잡으면 메모리가 튀어 터미널이 죽는다([android.md](https://github.com/ggml-org/llama.cpp/blob/master/docs/android.md)). 원작자의 pi 화면은 66k였지만 그건 자작 엔진의 값이다.
- `-ctk q8_0 -ctv q8_0`은 KV 캐시를 8비트로 줄인다. `--cache-ram 512`는 프롬프트 캐시의 기본값 8192MiB를 512MiB로 줄인다. 폰의 저메모리 킬러를 피하려는 값이다. Kyoufi 포크의 실행 스크립트도 같은 값을 쓴다.
- 플래그 이름은 [llama.cpp server README](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md)에 있다. 기본 포트도 9931이다. 이 조합을 폴드 8에서 돌려 보지는 않았다.

12GB 폴드 8에서 4단계의 Qwen3.5 Q4_0을 쓸 때는 한 파일이고 engram이 없으므로 engram 플래그를 뺀다 [미검증].

```sh
llama-server \
  -m ~/models/qwen35/Qwen3.5-9B-Q4_0.gguf \
  -c 8192 -ctk q8_0 -ctv q8_0 --cache-ram 512 \
  --host 127.0.0.1 --port 9931 -a qwen35
```

이 경우 6단계 `models.json`의 `id`를 `qwen35`, `contextWindow`를 `8192`로 맞춘다. `samplingParams`는 Unsloth가 Qwen4 저비트 양자화에 권한 값이라 Q4_0에서는 빼도 된다.

서버가 떴는지 다른 tmux 창(`Ctrl-b c`)에서 확인한다.

```sh
curl http://127.0.0.1:9931/health
```

## 6. pi를 로컬 서버에 연결 [미검증]

pi는 사용자 정의 OpenAI 호환 엔드포인트를 `~/.pi/agent/models.json`에서 읽는다([models.md](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/models.md), [필드 표](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/models-configuration.md)). 원작자의 화면에 보인 `(fold8-npu)`도 이렇게 붙인 공급자 이름이다.

```sh
mkdir -p ~/.pi/agent
cat > ~/.pi/agent/models.json <<'EOF'
{
  "$schema": "https://pi.dev/schemas/models.schema.json",
  "providers": {
    "fold8-local": {
      "baseUrl": "http://127.0.0.1:9931/v1",
      "api": "openai-completions",
      "apiKey": "local",
      "models": [
        {
          "id": "qwen4",
          "contextWindow": 16384,
          "maxTokens": 4096,
          "samplingParams": { "min_p": 0.01, "presence_penalty": 1.5 }
        }
      ]
    }
  }
}
EOF
```

- `apiKey`는 아무 문자열이나 넣는다. 비워 두면 모델이 목록에 안 나온다.
- `contextWindow`는 5단계의 `-c` 값과 맞춘다. pi 기본값은 128000이라 그대로 두면 서버 한도를 넘는 요청을 보낸다.
- `samplingParams`는 모든 요청 본문에 합쳐진다. Unsloth가 저비트 양자화에 권한 값을 여기 넣었다.

작업 폴더에서 pi를 열고 `/model`로 `fold8-local / qwen4`를 고른다. `/model`을 열 때 `models.json`을 다시 읽는다.

```sh
mkdir -p ~/work/hello && cd ~/work/hello && pi
```

pi에는 llama.cpp 전용 공급자도 있다(`/login llama.cpp`, 기본 주소 `http://127.0.0.1:9931`). 단 이 경로는 서버를 `-m` 없이 라우터 모드(`--models-dir ~/models`)로 띄워야 한다([pi llama-cpp.md](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/llama-cpp.md)). 라우터 모드가 두 파일짜리 모델과 위의 engram 플래그를 어떻게 넘기는지는 확인하지 못해서 [미검증] 이 문서는 `models.json` 경로를 기본으로 둔다.

## 7. 비행기 모드 시험

1. Wi-Fi가 켜진 상태에서 5단계 서버와 6단계 pi가 한 번 응답하는지 본다.
2. 비행기 모드를 켠다. Wi-Fi·블루투스도 끈다.
3. `curl http://127.0.0.1:9931/health`가 여전히 응답하는지 본다. 루프백 주소라 네트워크와 무관해야 한다.
4. pi에 작은 일을 시킨다. 예: "이 폴더에 index.html 하나와 python3 -m http.server로 띄우는 start.sh를 만들어 줘." 원작자의 영상에서 pi가 한 일(폰 센서 대시보드 웹 페이지를 만들어 Chrome으로 여는 일)과 같은 크기다.
5. `termux-open http://127.0.0.1:8000` 또는 Chrome에서 결과를 연다.

pi 문서는 모델 목록 캐시가 오프라인에서도 남는다고 적었다. pi + 로컬 서버 경로 전체를 비행기 모드에서 돌린 기록은 이 문서의 출처에 없다 [미검증].

## 8. 기대할 속도와 손볼 곳 [미검증]

| 구성 | 디코드 | 프롬프트 읽기 | 출처 |
|---|---|---|---|
| 원작자 자작 엔진, 폴드 8 NPU | 약 20 tok/s (12-20 글), 22 tok/s (12-07 글) | 약 520 tok/s (12-07 글) | 본인 보고, 제3자 재현 없음 |
| llama.cpp CPU, Snapdragon 8 Elite(직전 세대), 램 24GB, UD-IQ2_XXS | 11.25 tok/s | 약 60 tok/s | [Kyoufi 포크](https://github.com/Kyoufi/llama.cpp-sm8750-hexagon) |
| 같은 포크, Hexagon NPU + MTP 초안 | 18~20 tok/s | 약 500 tok/s | 같은 곳 |
| 이 문서의 경로, 폴드 8 CPU | **8~12 tok/s 추정** | **수십 tok/s 추정** | 위 두 줄에서 추정 |

- 프롬프트 읽기가 느린 것이 체감의 대부분이다. pi의 첫 요청이 4,000토큰이면 초당 60토큰으로 1분 넘게 걸린다.
- 폰이 뜨거워지면 속도가 떨어진다. 원작자도 "꽤 뜨거워진다"고 답했다. 쿨링 패드를 쓰는 사례(APEX 문서)가 있다.
- 램이 부족하면 Termux가 통째로 죽는다. 그러면 `-c`를 8192로 줄이거나 UD-IQ1_S로 내린다.

**내 폰에서 직접 재기.** 스레드 수에 따라 속도가 크게 달라지므로 먼저 잰다. `-t 2,4,6,8`처럼 쉼표로 주면 조합마다 잰다(`pp` = 프롬프트 읽기, `tg` = 생성, 단위 tok/s) [미검증].

```sh
llama-bench -m ~/models/qwen4/Qwen4-35B-A3B-UD-IQ1_S-00001-of-00002.gguf -ngl 0 \
  -lm mmap -lzm on -ot per_layer_token_embd=CPU -t 4,6 -p 256 -n 64 -r 2
# 12GB 경로
llama-bench -m ~/models/qwen35/Qwen3.5-9B-Q4_0.gguf -ngl 0 -t 2,4,6,8 -p 512 -n 64 -r 3
```

가장 빠른 `-t` 값을 5단계 `llama-server`에 `-t N`으로 넣는다. 서버 응답의 `timings.predicted_per_second`도 생성 속도다([server README](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md)).

## 9. 원글에 더 가까이 — NPU 경로 (고급, 위험 있음)

원작자의 핵심은 NPU다. 공개된 선택지는 셋이고 셋 다 폴드 8에서 검증된 적이 없다.

| 선택지 | 무엇인가 | 폴드 8 상태 |
|---|---|---|
| llama.cpp 업스트림 Hexagon 백엔드 | 공식 Snapdragon 백엔드. PC의 Docker에서 교차 컴파일해 `adb push`로 `/data/local/tmp`에 올려 돌린다. 예시 수치 gpt-oss-20B 18.39 tok/s(기기 미표기) ([snapdragon README](https://github.com/ggml-org/llama.cpp/blob/master/docs/backend/snapdragon/README.md)) | 공식 문서는 adb 절차만 다룬다. Termux `llama-cpp` 패키지에는 Hexagon 백엔드가 없다. 다만 같은 칩(SM8850)의 OnePlus 15에서 이 빌드를 Termux로 돌린 보고가 있다(아래) [미검증] |
| Kyoufi/llama.cpp-sm8750-hexagon | Termux 안에서 Hexagon NPU로 Qwen4-35B-A3B를 돌리는 커뮤니티 포크. 18~20 tok/s(MTP) ([저장소](https://github.com/Kyoufi/llama.cpp-sm8750-hexagon)) | **직전 세대 SM8750(8 Elite, Hexagon V79) 전용.** 폴드 8의 8 Elite Gen 5에서 된다는 주장이 없다. 램 24GB 기기에서만 쟀다 |
| APEX-Qwen4-35B-A3B-Phone | Termux용 GPU+NPU 엔진. `http://127.0.0.1:28744/v1`(모델 `qwen4-35b-a3b`)로 OpenAI 호환 API를 연다. 8 Elite Gen 5에 맞췄다고 쓴다 ([모델 페이지](https://huggingface.co/Yoyojojo/APEX-Qwen4-35B-A3B-Phone)) | 램 24GB 폰에서만 쟀다(18~27 tok/s). 12~16GB는 "not yet measured" |

APEX는 공개 부품 중 원글과 가장 비슷하다. 쓰기 전에 다음을 알고 판단한다.
- 런타임이 컴파일된 바이너리로만 배포된다. 소스가 없다.
- 설치가 `curl … | bash` 한 줄이다. 익명 게시자 한 명이 올렸다.
- 가중치가 **abliterated**(안전 거절을 제거한) 변형이다.
- 설치 스크립트가 Qualcomm QNN 라이브러리를 받아 온다.

APEX를 쓴다면 6단계 `models.json`의 `baseUrl`을 `http://127.0.0.1:28744/v1`, `id`를 `qwen4-35b-a3b`로 바꾸면 된다 [미검증].

### 9-1. 공식 Hexagon 백엔드를 Termux에서 — 같은 칩 OnePlus 15의 보고 [미검증]

llama.cpp [issue #27677](https://github.com/ggml-org/llama.cpp/issues/27677)(2026-08 작성, 활동이 없어 2026-10 자동 종료)의 작성자는 공식 Snapdragon 빌드를 adb 스크립트 대신 Termux에서 돌렸다. 기기는 "OnePlus 15 (CPH2747), Snapdragon 8 Elite Gen 5 (SM8850), Hexagon v81, Android 16 (SDK 36) … No root"라고 적었다. 폴드 8과 같은 칩이다. 폴드 8에서 이 경로를 돌린 기록은 없다.

이슈에 적힌 내용은 이만큼이다.

- **PC 없이 받는 길.** llama.cpp는 릴리스마다 같은 프리셋의 빌드본 `llama-<태그>-bin-android-arm64-snapdragon.tar.gz`를 올린다(2026-12-21 최신 `b13565`, [릴리스 목록](https://github.com/ggml-org/llama.cpp/releases)) [확인]. Termux에서 바로 받아 풀 수 있다. 이 빌드본을 Termux에서 돌린 보고는 찾지 못했다 [미검증].

  ```sh
  cd ~ && T=b13565   # 최신 태그로 바꾼다
  curl -L -O https://github.com/ggml-org/llama.cpp/releases/download/$T/llama-$T-bin-android-arm64-snapdragon.tar.gz
  tar xzf llama-$T-bin-android-arm64-snapdragon.tar.gz && cd llama-$T && ls bin lib
  ```

- **이슈 작성자는 빌드를 PC에서 했다.** 공식 툴체인 Docker 이미지(`ghcr.io/snapdragon-toolchain/arm64-android:v0.7`)에서 `arm64-android-snapdragon-release` 프리셋으로 빌드했다(commit f280b26). 빌드 절차는 [snapdragon README](https://github.com/ggml-org/llama.cpp/blob/master/docs/backend/snapdragon/README.md)의 "Manual CMake Build"와 같다. 결과물 `pkg-android/llama.cpp`의 `bin/`과 `lib/`를 폰에 옮긴다. 이슈는 Termux로 어떻게 옮겼는지 적지 않았다. 실행 파일은 `/sdcard`에서 실행되지 않으므로 Termux 홈으로 복사하고 `chmod +x`한다 [미검증].
- **실행 명령(이슈 원문).** 패키지 폴더에서 실행한다.

  ```sh
  GGML_HEX_VERBOSE=1 LD_LIBRARY_PATH=$PWD/lib:/vendor/lib64 ADSP_LIBRARY_PATH=$PWD/lib \
    ./bin/llama-bench -m gguf/Llama-3.2-1B-Instruct-Q4_0.gguf -dev HTP0 -ngl 99 -p 32 -n 8
  ```

- **함정: `/vendor/lib64`를 `LD_LIBRARY_PATH`에 넣으면 HTP 세션이 안 열린다.** 작성자의 표현으로 "If `/vendor/lib64` is on `LD_LIBRARY_PATH`, the Hexagon backend can't open a session. Take it off and it works." 실패하면 `failed to open session 0 : error 0x72`와 `GGML_ASSERT(device) failed`가 찍히고 종료 코드 134로 끝난다. 그래서 Termux에서는 아래처럼 패키지 `lib`만 넣는다.

  ```sh
  LD_LIBRARY_PATH=$PWD/lib ADSP_LIBRARY_PATH=$PWD/lib \
    ./bin/llama-bench -m ~/models/qwen35/Qwen3.5-4B-Q4_0.gguf -dev HTP0 -ngl 99 -p 32 -n 8
  ```

  성공하면 `ggml-hex: Hexagon Arch version v81`과 `HTP0 new session` 줄이 나온다. 위 명령의 모델 경로는 이 문서가 4단계 파일로 바꾼 것이다 [미검증].
- **대가: OpenCL(Adreno GPU)과 함께 못 쓴다.** `libggml-opencl.so`가 `/vendor/lib64`의 `libOpenCL.so`를 필요로 해서 "I can have OpenCL or I can have Hexagon, not both." 작성자는 `libcdsprpc.so`, `vendor.qti.hardware.dsp@1.0.so`, `vendor.qti.hardware.dsp-V1-ndk.so`, `libvmmem.so`, `libOpenCL.so`를 패키지의 `lib/`로 복사해 둘 다 살렸다고 썼다. 한 사람의 보고다 [미검증].
- **원인에 대한 작성자의 추정.** 앱 uid가 `/dev/fastrpc-cdsp`를 직접 못 여는 기기에서만 생기는 문제로 본다. 그런 기기에서는 `libcdsprpc.so`가 HAL을 거치는데, `/vendor/lib64`가 그 HAL 조회를 깨뜨린다는 것이다. 폴드 8의 권한이 어떤지는 확인하지 못했다.
- **이슈에 나온 수치.** Llama-3.2-1B Q4_0 프롬프트 읽기(pp32)가 Termux에서 698.21 tok/s였다. 같은 이슈의 댓글(다른 사용자, 같은 OnePlus 15)은 Qwen3-8B Q4_K_M 디코드에서 Adreno OpenCL 11.14, HTP 6.66, CPU 5.10 tok/s를 보고했다. 이 모델에서는 NPU가 GPU보다 느렸다.

미리 알아 둘 한계(snapdragon README). NPU 세션 하나의 가상 주소 공간은 약 3.5GB다. 이보다 큰 모델(예: Qwen3.5-9B Q4_0 5.38GB)은 백엔드가 실행 중에 가중치 버퍼를 매핑했다 풀었다 하며 돌린다. 시험은 3.5GB 안에 드는 Qwen3.5-4B Q4_0(2.58GB)부터 하는 편이 간단하다 [미검증].

NPU로 서버를 띄우려면 5단계의 `llama-server` 명령을 패키지의 `./bin/llama-server`로 바꾸고 `-dev HTP0 -ngl 99`를 더한다 [미검증]. 6단계 `models.json`은 그대로 쓴다.

## 10. 원문과의 차이

이 문서대로 하면 원글 영상과 같은 **모양**(폰 하나, 비행기 모드, Termux 속 pi가 파일을 쓰고 로컬 웹 서버를 띄움)은 나온다. 같지 않은 것은 다음과 같다.

| 항목 | 원글 (@redp314, 2026-12-20) | 이 문서 |
|---|---|---|
| 추론 엔진 | 자작 순수 C 엔진, Hexagon NPU, llama.cpp·QNN 미사용. 비공개 | llama.cpp. 기본은 CPU, 선택으로 NPU(9-1, 실험) |
| 모델 파일 | Qwen4-35B-A3B 자작 약 2.5bpw 양자화, 16GB 폰에서 약 10GB. 비공개 | 16GB: Unsloth 공개 GGUF UD-IQ1_S(첫 파일 9.75GB + engram 11.52GB) 또는 UD-IQ2_XXS. 12GB: Qwen3.5-9B/4B Q4_0(원글과 다른 모델) |
| 12GB 폰 | 램 약 6GB만 쓰는 구성으로 Qwen4를 돌렸다고 보고(12-07) | 같은 일을 한 공개 엔진 없음 |
| 속도 | 약 20 tok/s(12-20), 22 tok/s(12-07). 본인 보고 | CPU 경로 8~12 tok/s **추정**. 프롬프트 읽기가 훨씬 느려 첫 응답까지 수 분 |
| pi 공급자 이름 | `fold8-npu`, 모델 `Qwen4-35B-A3B-Fold8-NPU`(영상 상태줄) | `fold8-local`, 모델 `qwen4` 또는 `qwen35` |
| 작업 품질 | "대략 Claude Code / Opus급" | Opus급 아님. AA 지능 지수 24 대 55, Terminal-Bench 4.1 21.2% 대 59.1%. 1비트대 양자화는 더 낮다(Unsloth 표: UD-IQ1_S 정확도 89.6%, 원본 대비 −5.8점) |
| "폰에서 처음" | 본인 주장 | 사실 아님. 본인의 12-07 글, 12-08 아이폰 Qwen4 35B 시연, 12-15 iQOO 11 공개 패키지([Local-LLM-on-your-phone](https://github.com/Bimobudimantoro/Local-LLM-on-your-phone))가 먼저 있다 |

## 11. 문제 해결

| 증상 | 원인 후보 | 조치 |
|---|---|---|
| `[Process completed (signal 9)]` | 안드로이드의 프로세스 제한 | 2단계의 자식 프로세스 제한 해제, 배터리 최적화 해제 |
| 서버가 모델을 읽다가 Termux가 꺼진다 | 램 부족 | `-c 8192`, UD-IQ1_S, 다른 앱 종료 |
| `unknown model architecture`류 오류 | Qwen4 지원 전 빌드 | `pkg upgrade`. Qwen4 지원은 llama.cpp에 2026-12-03 병합됐고([PR #33626](https://github.com/ggml-org/llama.cpp/pull/33626)) Termux 패키지 1.2.0은 그 뒤 버전이다 [미검증] |
| pi `/model`에 모델이 안 보인다 | `apiKey` 비었음 / JSON 문법 | `apiKey`에 아무 문자열, `node -e 'JSON.parse(require("fs").readFileSync(process.env.HOME+"/.pi/agent/models.json"))'` |
| pi가 같은 말을 되풀이한다 | 저비트 양자화의 반복 | `samplingParams`의 `presence_penalty` 확인, UD-IQ2_XXS로 올리기 |
| Shift+Enter가 Enter로 먹힌다 | tmux 키 설정 | 3단계 `~/.tmux.conf` 두 줄 |
| 처음 모델을 읽는 데 아주 오래 걸린다 | 리눅스·안드로이드의 mmap은 `MAP_POPULATE`로 시작할 때 파일 전체를 읽는다. 바꾸는 PR은 아직 미병합([PR #28055](https://github.com/ggml-org/llama.cpp/pull/28055)) | 기다리거나 작은 모델로 |
| Hexagon을 쓰면 배터리가 유난히 빨리 닳는다 | HTP 전원 투표가 풀리지 않는다는 보고([issue #35320](https://github.com/ggml-org/llama.cpp/issues/35320)), 기본 전원 모드 burst는 "may thermal-throttle on sustained workloads"(snapdragon README) | `GGML_HEXAGON_POWER_MODE=balanced`를 앞에 붙이고, 끝나면 서버를 끈다 [미검증] |
| Hexagon에서 `failed to open session 0 : error 0x72`, `GGML_ASSERT(device) failed` | `LD_LIBRARY_PATH`에 `/vendor/lib64`가 있다 | 9-1의 명령처럼 패키지 `lib`만 넣는다([issue #27677](https://github.com/ggml-org/llama.cpp/issues/27677)) |

## 출처

- 원글: [Paolo Rosson, X, 2026-12-20](https://x.com/redp314/status/2134637189506236817) · 같은 작성자의 첫 시연 [2026-12-07](https://x.com/redp314/status/2130027338125721705)
- 기기: [GSMArena — Galaxy Z Fold8](https://m.gsmarena.com/samsung_galaxy_z_fold8-ampp-14673.php) · [Android Central](https://www.androidcentral.com/phones/samsung-galaxy/samsung-galaxy-z-fold-8)
- Termux: [termux-app](https://github.com/termux/termux-app) · [F-Droid](https://f-droid.org/en/packages/com.termux/) · [termux-packages llama-cpp](https://github.com/termux/termux-packages/blob/master/packages/llama-cpp/build.sh) · [phantom process 문서](https://github.com/agnostic-apollo/Android-Docs/blob/master/en/docs/apps/processes/phantom-cached-and-empty-processes.md)
- pi: [earendil-works/pi](https://github.com/earendil-works/pi) · [termux.md](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/termux.md) · [tmux.md](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/tmux.md) · [models.md](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/models.md) · [llama-cpp.md](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/llama-cpp.md)
- llama.cpp: [server README](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md) · [android.md](https://github.com/ggml-org/llama.cpp/blob/master/docs/android.md) · [OpenCL(Adreno)](https://github.com/ggml-org/llama.cpp/blob/master/docs/backend/OPENCL.md) · [Snapdragon/Hexagon](https://github.com/ggml-org/llama.cpp/blob/master/docs/backend/snapdragon/README.md) · [Hexagon 지원 연산표](https://github.com/ggml-org/llama.cpp/blob/master/docs/ops/Hexagon.csv) · [issue #27677 (OnePlus 15, Termux + Hexagon)](https://github.com/ggml-org/llama.cpp/issues/27677)
- 모델: [Qwen/Qwen4-35B-A3B](https://huggingface.co/Qwen/Qwen4-35B-A3B) · [unsloth/Qwen4-35B-A3B-GGUF](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF) · [Unsloth Qwen4 가이드](https://unsloth.ai/docs/models/qwen4) · [unsloth/Qwen3-Coder-30B-A3B-Instruct-GGUF](https://huggingface.co/unsloth/Qwen3-Coder-30B-A3B-Instruct-GGUF) · [unsloth/Qwen3.5-9B-GGUF](https://huggingface.co/unsloth/Qwen3.5-9B-GGUF) · [unsloth/Qwen3.5-4B-GGUF](https://huggingface.co/unsloth/Qwen3.5-4B-GGUF)
- 성능 비교: [Artificial Analysis — Qwen4-35B-A3B vs Claude Opus 5.5](https://artificialanalysis.ai/models/comparisons/qwen4-35b-a3b-vs-claude-opus-5-5)
- NPU 대안: [Kyoufi/llama.cpp-sm8750-hexagon](https://github.com/Kyoufi/llama.cpp-sm8750-hexagon) · [APEX-Qwen4-35B-A3B-Phone](https://huggingface.co/Yoyojojo/APEX-Qwen4-35B-A3B-Phone)
