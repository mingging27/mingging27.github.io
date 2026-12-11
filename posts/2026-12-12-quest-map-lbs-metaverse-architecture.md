---
title: 현실 지도 위에 2D 광장을 얹기 — Quest-Map 설계와 막힌 지점 다섯 개
date: 2026-12-12 06:40:00
summary: 카카오맵 기반 현실 퀘스트와 Canvas 2D 광장을 한 서비스로 묶은 하이브리드 LBS 프로젝트입니다. 레이어를 나눈 기준, 경제 밸런스, 외부 음원 없이 코드로 합성한 16비트 BGM, 그리고 연동 과정에서 실제로 막혔던 지점을 정리했습니다.
tags: [프로젝트, NextJS, Supabase, 트러블슈팅]
ai_assisted: true
mode: project-intro
---

동네를 걸으면서 깨는 퀘스트(현실 LBS)와, 접속하면 아바타로 돌아다니는 2D 광장(메타버스)을 한 서비스로 묶은 프로젝트입니다. 이름은 **Quest-Map**, Phase 8.6까지 구현을 마쳤고 테스트는 59개 전부 통과했습니다(라우트 23개).

## 만든 이유

두 요소는 따로 두면 각각 약합니다.

- **지도만 있으면** 퀘스트를 깨고 나서 돌아올 이유가 없습니다. 한 번 걸어 본 동네를 다시 걸을 동기가 사라집니다.
- **광장만 있으면** 화면 안에서 노는 게임이 됩니다. 현실에서 할 일을 대신해 주지 못합니다.

그래서 지도는 **나가야 하는 이유**를, 광장은 **돌아오는 이유**를 맡게 했습니다. 계정과 골드는 하나로 공유합니다. 현실에서 퀘스트를 깨서 얻은 골드로 광장의 텃밭과 장비에 쓰고, 광장에서 얻은 아이템(햇살 방울, 던전 입장권)이 다시 현실 퀘스트를 편하게 만듭니다.

## 전체 구조

| 레이어 | 선택 | 나눈 기준 |
| --- | --- | --- |
| 프레임워크 | Next.js 15 App Router + React 19 + TypeScript strict | 외부 API 키를 브라우저에 두지 않으려고 Route Handler 프록시를 같은 저장소에 둠 |
| 2D 광장 | HTML5 Canvas 2D + 직접 만든 TypeScript 엔진 | 외부 게임 엔진은 SSR과 에셋 로딩에서 충돌. 오프스크린 캔버스에 도트 스프라이트를 절차적으로 그려 에셋 파이프라인 의존을 없앰 |
| 실시간 | Supabase Realtime (Broadcast + Presence) | 아바타 좌표와 채팅만 동기화. 별도 소켓 서버를 두지 않음 |
| 지도 | Kakao Maps JS SDK + Places(`libraries=services`) | 국내 POI 반경 검색(편의점 `CS2`, 카페 `CE7`, 공원)이 필요 |
| 상태 | Zustand (+ `persist`) | Canvas와 지도가 React 외부에서도 상태를 `subscribe` 해야 함 |
| 백엔드 | Supabase (Postgres + Auth + Storage + RLS) | 퀘스트·호감도·농사·던전 영속성과 인증샷 저장을 한 곳에서 |
| 사운드 | Web Audio API (코드로 합성하는 BGM·SFX) | 음원 파일을 저장소에 두지 않으려고. 저역통과 삼각/사인파 신디사이저로 16비트 RPG 트랙 5곡과 효과음 6종을 실시간 합성 |

데이터 흐름은 단방향으로 유지했습니다. `GPS → Zustand → 지도/광장` 순서로만 흐르고, 역방향은 이벤트로만 돌아옵니다. 이 규칙을 어기면 캔버스 루프와 리액트 렌더가 서로를 다시 깨워서 프레임이 무너집니다.

### 지도 SDK는 어댑터 안에만 둡니다

지도 SDK는 결합도가 높고 정책도 바뀝니다. 그래서 지도 의존성을 뷰포트 컴포넌트와 장소 검색 어댑터 안으로만 격리했습니다. 카카오의 운영 정책상 검색 결과를 DB에 영구 저장하지 않고 메모리 캐시로만 쓰는데, 나중에 RPG 성격이 강해져 다른 지도 스택(MapLibre GL + OSM + OSRM)으로 갈아야 할 때 **어댑터 하나만 교체**하면 되도록 해 둔 것입니다.

### 실시간 동기화: 10Hz + 보간

광장 채널은 `plaza:main-square` 하나입니다. 좌표는 **100ms 스로틀(10Hz)** 로 보내고, 받는 쪽은 `lerp(current, target, 0.25)` 로 보간합니다. 60fps로 좌표를 쏘면 대역폭과 요청 수가 감당이 안 되고, 그렇다고 이벤트마다 순간이동시키면 이동이 끊깁니다. 송신은 성기게, 수신은 부드럽게 — 이 조합이 모바일에서 가장 안정적이었습니다.

## 소리도 코드로: 16비트 픽셀 RPG BGM 다섯 곡

음원 파일(MP3)은 한 개도 넣지 않았습니다. 스프라이트를 도트로 절차 생성한 것과 같은 이유입니다. 파일을 넣기 시작하면 에셋 파이프라인, 다운로드 용량, 라이선스 확인이 따라붙습니다. 그래서 소리도 브라우저에서 직접 합성합니다. Web Audio API로 저역통과 필터를 건 삼각파·사인파 오실레이터를 조합하면 16비트 게임기 느낌이 충분히 나옵니다.

| 트랙 | 재생되는 순간 |
| --- | --- |
| 광장 — 낮 | 마을 광장에 있을 때, 게임 안 시계가 낮일 때 |
| 광장 — 밤 | 같은 광장, 밤 시간대 |
| 왕궁 | 왕궁 구역에 들어섰을 때 |
| 귀차니즘 숲 | 스타듀밸리형 2D 숲 씬 |
| 던전 배틀 | 몬스터와 전투에 들어갔을 때 |

트랙은 `resolveBgmTrack` 하나에서 우선순위로 정합니다. **배틀 > 숲 > 왕궁 > 광장(시간대별 낮/밤)** 순이라, 전투에 들어가면 구역 음악을 덮고 배틀이 올라옵니다. 전환은 320ms 크로스페이드로 겹쳐서 바꾸기 때문에 곡이 뚝 끊기지 않습니다. 비가 오는 날씨에는 밴드패스 필터를 건 노이즈를 빗소리 레이어로 한 겹 더 깔아서, 같은 광장이라도 날씨에 따라 들리는 소리가 달라집니다.

효과음은 6종입니다. 퀘스트 수주·완료, 공격, 코인, 승리 같은 순간에 짧게 얹습니다. 볼륨·음소거·트랙 직접 선택(미리듣기)·효과음 켜고 끄기는 시간창 옆 `BgmControlHUD`에서 하고, 이 설정은 `useAudioStore`에 저장해 다시 접속해도 유지됩니다.

브라우저는 소리를 마음대로 못 냅니다. 그래서 첫 클릭이나 키 입력 때 오디오 컨텍스트를 여는 언락 절차를 두고, 탭이 뒤로 가면(`visibilitychange`) BGM을 자동으로 멈춥니다. 서버 사이드 렌더링에서는 `window`가 없으므로 오디오 모듈 전체가 No-Op으로 빠집니다.

## 경제 설계: 현실 퀘스트 우선

| 활동 | 위치 | 골드 |
| --- | --- | --- |
| 농사 1회 수확 | 광장 텃밭 | 15 ~ 30 G |
| 던전 1회 클리어 | 광장 남쪽 숲 (턴제) | 20 ~ 40 G |
| 현실 퀘스트 Lv.1 | 스마트폰 메신저 NPC | 60 G (사진 인증 시 78 G) |
| 현실 퀘스트 Lv.2 | 마을 카테고리 NPC | 150 G (사진 인증 시 195 G) |
| 현실 퀘스트 Lv.3 | 왕궁 NPC | 350 G (사진 인증 시 455 G) |

**불변 규칙은 하나입니다. 현실 퀘스트 1회 보상이 게임 내 반복 활동보다 압도적으로 높아야 한다.** 반복 활동이 더 효율적인 순간 유저는 밖으로 나가지 않고, 그러면 이 서비스의 존재 이유가 사라집니다. 대신 반복 활동에도 소소한 보상을 남겨서 "오늘은 나가기 싫다"는 날에도 접속할 이유를 만들었습니다.

어뷰징은 구조로 막았습니다. 퀘스트 교체는 레벨당 하루 2회 공유 제한, 일일 보상은 상한(3회, 15 G), 완료 판정은 서버에서 좌표와 시간을 다시 검증합니다. 클라이언트가 보낸 "완료" 값을 그대로 믿지 않습니다.

## 개발 방식: 설계서를 단일 진실 공급원으로

AI 코딩 에이전트에게 구현을 맡겨서 Phase 1부터 8.6까지 진행했습니다. 이때 대화만으로 밀면 길어질수록 앞의 결정이 흐려집니다. 그래서 설계서 한 장을 두고 세 가지를 계속 누적했습니다.

- **Change Log** — 기획이 바뀐 이유와 영향 범위(기능 ID·Phase·DB)
- **Error Log** — 오류마다 ID(`E-01`…)와 원인·조치·상태
- **Prompt Archive** — 실제로 던진 지시문. 나중에 같은 지점에서 다시 막힐 때 그대로 재사용

각 Phase는 끝날 때마다 테스트를 돌려 통과 수를 유지했습니다(마지막 59/59). 오류 로그에 남은 항목은 "재발 방지 체크리스트"로 승격해서, 같은 실수를 두 번 하지 않는 조건으로 씁니다. 이 방식이 실제로 시간을 아낀 지점은 **디버깅**이었습니다. 증상과 원인이 문서에 남아 있으니, 며칠 뒤에 같은 화면을 다시 열어도 어디부터 볼지 고민하지 않아도 됩니다.

## 막혔던 지점 다섯 개

### 1. 카카오맵 SDK가 15초 타임아웃, 그다음엔 403

`next/script`로 SDK를 붙였는데 지도가 뜨지 않고 `15s timeout`이 떨어졌습니다. 로더를 동적으로 바꾸자 이번엔 `403 Forbidden`. 원인이 두 개 겹쳐 있었습니다.

- `next/script`의 `onload` 타이밍이 `autoload=false` 초기화와 어긋남
- 카카오 디벨로퍼스 콘솔에서 **제품 설정 → 카카오맵 사용 설정이 OFF**

로더는 `appendChild` 직전에 `onload`/`onerror`를 직접 거는 방식으로 바꿨습니다.

```ts
// kakaoSdkLoader.ts — next/script 대신 동적 로더
let pending: Promise<void> | null = null;

export function loadKakaoSdk(key: string): Promise<void> {
  if (window.kakao?.maps) return Promise.resolve();
  if (pending) return pending;

  pending = new Promise((resolve, reject) => {
    const script = document.createElement("script");
    script.src =
      `https://dapi.kakao.com/v2/maps/sdk.js?appkey=${key}&autoload=false&libraries=services`;
    script.onload = () => window.kakao.maps.load(() => resolve());
    script.onerror = () => reject(new Error("kakao sdk load failed"));
    document.head.appendChild(script);
  });

  return pending;
}
```

403은 코드 문제가 아니었습니다. 콘솔에서 **JavaScript 키**인지(어드민·REST 키는 안 됩니다), **Web 도메인**에 프로토콜과 포트까지 정확히 등록했는지, 그리고 **카카오맵 사용 설정**이 켜져 있는지를 순서대로 확인해야 합니다. 이 세 개 중 하나만 빠져도 같은 403이 납니다.

### 2. Supabase Route Handler에서 유저를 못 찾음

서버 라우트에서 `supabase.auth.getUser()`를 호출했더니 계속 인증 실패였습니다. 원인은 **토큰을 넘기지 않은 것**이었습니다. 서버 컴포넌트에서는 쿠키 세션이 자동으로 붙지만, Route Handler에서 별도 클라이언트를 만들면 그 맥락이 이어지지 않습니다.

```ts
const supabase = createClient(url, anonKey, {
  global: { headers: { Authorization: `Bearer ${accessToken}` } },
});

// 쿠키에 기대지 말고 토큰을 명시해서 넘깁니다
const { data, error } = await supabase.auth.getUser(accessToken);
```

`getUser(accessToken)`처럼 인자를 명시하면 서버에서도 같은 유저로 검증됩니다. RLS 정책을 켜 둔 상태라, 이게 틀리면 모든 쿼리가 빈 결과로 돌아와서 "데이터가 없는 것"처럼 보입니다. 원인을 찾기 어려운 이유입니다.

### 3. 브라우저 GPS 권한 팝업이 계속 다시 뜸

위치 권한을 허용했는데도 몇 초 간격으로 팝업이 다시 뜨고 좌표가 갱신되지 않았습니다. 두 가지가 겹쳤습니다. `watchPosition`이 리렌더마다 중복 등록되고 있었고, OS 쪽 위치 서비스 캐시가 꼬여 있었습니다.

```ts
useEffect(() => {
  if (!navigator.geolocation || watchId.current !== null) return;

  watchId.current = navigator.geolocation.watchPosition(
    onPosition,
    (err) => {
      if (err.code === 1) setPermission("denied"); // 사용자가 거부한 경우만 거부로 처리
      else retryWithLowAccuracy();                 // 2/3은 정확도 낮춰 재시도
    },
    { enableHighAccuracy: true, maximumAge: 3000, timeout: 10000 }
  );

  return () => {
    if (watchId.current !== null) navigator.geolocation.clearWatch(watchId.current);
    watchId.current = null;
  };
}, []);
```

포인트는 **`code === 1`(권한 거부)만 거부로 분기**하는 것입니다. `code 2`(위치 사용 불가), `code 3`(타임아웃)까지 권한 문제로 처리하면, 실내에 있거나 신호가 약할 때 권한을 다시 요구하는 잘못된 흐름이 됩니다. 그 경우는 `enableHighAccuracy: false`로 재시도하는 게 맞습니다. OS 캐시 문제는 시스템 설정에서 브라우저의 위치 서비스를 껐다 켜면 즉시 풀립니다.

### 4. 이모지 하나가 캔버스 말풍선 정렬을 깨뜨림

광장 아바타 머리 위 퀘스트 말풍선 문구가 `Lv.2 전신 폼롤러·요가 스트레칭… 🏋️`였습니다. 그런데 이 말풍선만 텍스트가 박스 중앙에서 시작해 오른쪽 밖으로 크게 삐져나갔습니다.

원인은 macOS WebKit(CoreText)의 Canvas 2D였습니다. 문자열에 Variation Selector(`\uFE0F`)나 ZWJ(`\u200D`)로 조합된 이모지가 섞여 있으면 폭 계산과 실제 그리기 기준이 어긋나서, `textAlign = 'center'`가 해야 할 `-width/2` 이동을 건너뜁니다. 그래서 `centerX`부터 왼쪽 정렬로 그려집니다. 이모지 한 글자가 들어간 순간 정렬이 깨지는 셈입니다.

브라우저 버그는 고칠 수 없으니 정렬을 브라우저에 맡기지 않는 쪽으로 바꿨습니다.

```ts
// drawPillOnCanvas — 중앙 정렬을 직접 계산합니다
ctx.textAlign = "left";
ctx.direction = "ltr";

const m = ctx.measureText(text);
const width = m.actualBoundingBoxLeft + m.actualBoundingBoxRight;
const textDrawX = boxLeft + (boxWidth - width) / 2 + m.actualBoundingBoxLeft;

ctx.save();
ctx.beginPath();
ctx.rect(boxLeft, boxTop, boxWidth, boxHeight);
ctx.clip(); // 계산이 틀려도 말풍선 밖으로 나가지 않게
ctx.fillText(text, textDrawX, baselineY);
ctx.restore();
```

같이 넣은 장치는 세 가지입니다. `textAlign = 'left'`로 고정하고 `actualBoundingBox`(글리프가 실제로 차지하는 영역)까지 포함해 폭을 재서 좌표를 직접 계산했습니다. 폭을 넘는 문구는 `Intl.Segmenter`로 그래핌 단위를 지키며 잘라냅니다. `Array.from`으로 자르면 이모지가 반토막 나는데, Segmenter는 조합 문자를 한 글자로 봅니다. 마지막으로 말풍선 영역에 `ctx.clip()`을 걸어 두어 박스 밖으로는 절대 나가지 않게 했습니다. 액터마다 `save()`/`restore()`로 상태를 격리한 것도 함께 했습니다. 이모지 하나가 다음 캐릭터의 스타일까지 바꾸지 않도록요.

### 5. 같은 자리의 퀘스트 카드가 서로를 가림

집(아지트)에 서서 Lv.1 퀘스트와 Lv.2 퀘스트를 동시에 들고 있으면, 현재 GPS에 붙은 Lv.1 카드가 집 좌표에 붙은 Lv.2 카드를 완전히 덮었습니다. 두 카드가 같은 `yAnchor: 1.35`를 쓰는 독립된 `CustomOverlay`라서, 지도 SDK는 둘을 같은 픽셀 위치에 그립니다. 캔버스였다면 그리기 순서를 직접 정하겠지만, DOM 오버레이는 순서도 지도 SDK가 쥐고 있습니다.

그래서 겹침을 "그리는 단계"가 아니라 "배치 단계"에서 풀었습니다. `overlayStacking.ts`를 따로 두고, 오버레이의 뷰포트 투영 픽셀 크기(165×48px)와 좌표 간 거리(95m)로 충돌을 판정합니다. 충돌로 묶인 클러스터는 `flex-direction: column-reverse`로 세로로 쌓습니다. 아래 카드가 현재 위치에 붙고, 위로 갈수록 멀리 있는 퀘스트가 됩니다. 카카오맵과 시뮬레이터 양쪽에서 겹침 0건을 확인했습니다.

여기서 배운 건, 지도 위 UI에는 "겹치면 알아서 처리되겠지"가 통하지 않는다는 점입니다. 좌표가 같아도 퀘스트는 여러 개일 수 있으니, 겹침은 데이터 단계에서 미리 계산해 두는 게 맞았습니다.

### 그 밖에 짧게

- Supabase 소셜 로그인은 `flowType: 'pkce'`와 `detectSessionInUrl: false`를 명시해야 합니다. 기본 implicit 방식은 `/auth/callback` 라우트 핸들러에서 해시가 유실될 수 있고, React StrictMode에서는 `?code=` 교환 콜백이 두 번 돌아 두 번째가 실패합니다. 교환 전에 처리 여부를 `ref`로 막고, 대시보드의 `Allow manual linking`과 각 Provider 활성화까지 같이 확인해야 "계정 연동이 비활성화되어 있습니다" 오류가 사라집니다.
- Supabase URL에 `/rest/v1`이나 끝 슬래시가 붙으면 `PGRST125 (Invalid path specified in request URL)`가 납니다. `https://<ref>.supabase.co` 형태만 씁니다.
- 마이그레이션 SQL을 저장소에만 추가하고 원격 SQL Editor에서 실행하지 않으면, 컬럼이 없는 상태로 앱이 돌아 `profiles.gold` 같은 오류가 납니다. 스키마 변경은 "파일 추가 + 원격 실행"을 한 세트로 봐야 합니다.

## 정리

이 프로젝트에서 남은 판단 세 개입니다.

- **경계를 먼저 그으면 교체가 쉬워집니다.** 지도 SDK를 어댑터에 가둔 덕분에, 정책이나 과금이 바뀌어도 앱 전체를 손대지 않아도 됩니다.
- **오류를 기록하는 비용이 디버깅 비용보다 쌉니다.** 증상·원인·조치를 ID로 남기는 습관이, 같은 문제를 두 번째 만났을 때 가장 빠른 길이었습니다.
- **플랫폼 버그는 재현 조건을 좁히면 피해 갈 수 있습니다.** 이모지 정렬 문제도 "특정 문자 조합에서만, 특정 브라우저에서만" 난다는 것까지 좁히고 나니 표준 API 조합으로 우회로가 보였습니다.

남은 작업은 Phase 9(지도 영토 개척, 주간 보스)와 실제 배포 환경에서의 지도 정책 확인입니다.
