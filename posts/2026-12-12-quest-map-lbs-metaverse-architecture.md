---
title: 현실 지도 위에 2D 광장을 얹기 — Quest-Map 설계와 막힌 지점 세 개
date: 2026-12-12 06:40:00
summary: 카카오맵 기반 현실 퀘스트와 Canvas 2D 광장을 한 서비스로 묶은 하이브리드 LBS 프로젝트입니다. 레이어를 나눈 기준, 경제 밸런스, 연동 과정에서 실제로 막혔던 지점을 정리했습니다.
tags: [프로젝트, NextJS, Supabase, 트러블슈팅]
ai_assisted: true
mode: project-intro
---

동네를 걸으면서 깨는 퀘스트(현실 LBS)와, 접속하면 아바타로 돌아다니는 2D 광장(메타버스)을 한 서비스로 묶은 프로젝트입니다. 이름은 **Quest-Map**, Phase 8.5까지 구현하고 테스트 46개를 유지한 상태입니다.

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

데이터 흐름은 단방향으로 유지했습니다. `GPS → Zustand → 지도/광장` 순서로만 흐르고, 역방향은 이벤트로만 돌아옵니다. 이 규칙을 어기면 캔버스 루프와 리액트 렌더가 서로를 다시 깨워서 프레임이 무너집니다.

### 지도 SDK는 어댑터 안에만 둡니다

지도 SDK는 결합도가 높고 정책도 바뀝니다. 그래서 지도 의존성을 뷰포트 컴포넌트와 장소 검색 어댑터 안으로만 격리했습니다. 카카오의 운영 정책상 검색 결과를 DB에 영구 저장하지 않고 메모리 캐시로만 쓰는데, 나중에 RPG 성격이 강해져 다른 지도 스택(MapLibre GL + OSM + OSRM)으로 갈아야 할 때 **어댑터 하나만 교체**하면 되도록 해 둔 것입니다.

### 실시간 동기화: 10Hz + 보간

광장 채널은 `plaza:main-square` 하나입니다. 좌표는 **100ms 스로틀(10Hz)** 로 보내고, 받는 쪽은 `lerp(current, target, 0.25)` 로 보간합니다. 60fps로 좌표를 쏘면 대역폭과 요청 수가 감당이 안 되고, 그렇다고 이벤트마다 순간이동시키면 이동이 끊깁니다. 송신은 성기게, 수신은 부드럽게 — 이 조합이 모바일에서 가장 안정적이었습니다.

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

AI 코딩 에이전트에게 구현을 맡겨서 Phase 1부터 8.5까지 진행했습니다. 이때 대화만으로 밀면 길어질수록 앞의 결정이 흐려집니다. 그래서 설계서 한 장을 두고 세 가지를 계속 누적했습니다.

- **Change Log** — 기획이 바뀐 이유와 영향 범위(기능 ID·Phase·DB)
- **Error Log** — 오류마다 ID(`E-01`…)와 원인·조치·상태
- **Prompt Archive** — 실제로 던진 지시문. 나중에 같은 지점에서 다시 막힐 때 그대로 재사용

각 Phase는 끝날 때마다 테스트를 돌려 통과 수를 유지했습니다(마지막 46/46). 오류 로그에 남은 항목은 "재발 방지 체크리스트"로 승격해서, 같은 실수를 두 번 하지 않는 조건으로 씁니다. 이 방식이 실제로 시간을 아낀 지점은 **디버깅**이었습니다. 증상과 원인이 문서에 남아 있으니, 며칠 뒤에 같은 화면을 다시 열어도 어디부터 볼지 고민하지 않아도 됩니다.

## 막혔던 지점 세 개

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

### 그 밖에 짧게

- Supabase URL에 `/rest/v1`이나 끝 슬래시가 붙으면 `PGRST125 (Invalid path specified in request URL)`가 납니다. `https://<ref>.supabase.co` 형태만 씁니다.
- 마이그레이션 SQL을 저장소에만 추가하고 원격 SQL Editor에서 실행하지 않으면, 컬럼이 없는 상태로 앱이 돌아 `profiles.gold` 같은 오류가 납니다. 스키마 변경은 "파일 추가 + 원격 실행"을 한 세트로 봐야 합니다.

## 정리

이 프로젝트에서 남은 판단 두 개입니다.

- **경계를 먼저 그으면 교체가 쉬워집니다.** 지도 SDK를 어댑터에 가둔 덕분에, 정책이나 과금이 바뀌어도 앱 전체를 손대지 않아도 됩니다.
- **오류를 기록하는 비용이 디버깅 비용보다 쌉니다.** 증상·원인·조치를 ID로 남기는 습관이, 같은 문제를 두 번째 만났을 때 가장 빠른 길이었습니다.

남은 작업은 Phase 9(지도 영토 개척, 주간 보스)와 실제 배포 환경에서의 지도 정책 확인입니다.
