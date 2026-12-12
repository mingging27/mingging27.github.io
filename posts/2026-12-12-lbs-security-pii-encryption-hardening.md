---
title: 배포 직전에 다시 연 보안 점검 — 경제 무결성부터 PII 암호화까지
date: 2026-12-12 12:10:00
summary: 기능 구현을 끝낸 LBS 서비스에서 "돌아가는 것"과 "안전한 것"을 분리해 점검한 기록입니다. 원자적 골드 RPC와 테이블 쓰기 잠금, 매직 바이트 업로드 검증과 Private Storage, AES-256-GCM으로 집 주소·행동반경·사적 대화를 암호화한 방식, 그리고 만 14세 확인·게스트 로컬 전용·30일 자동 파기까지 개인정보보호법 대응을 정리했습니다.
tags: [보안, Supabase, NextJS, 개인정보보호]
ai_assisted: true
mode: project-intro
---

현실 지도 위에서 퀘스트를 깨고 2D 광장에서 노는 **Quest-Map**은 기능 구현(Phase 8.6)을 먼저 끝냈습니다. 그 시점에 테스트는 59개였고, 이후 보안 단계를 거치면서 17개 파일 **111개**까지 늘었습니다(라우트 28개, 마이그레이션 13개).

그런데 기능 테스트 111개가 통과한다는 사실은 안전하다는 뜻이 아닙니다. 테스트는 대부분 **정상 경로**를 밟습니다. 로그인한 사람이 버튼을 제대로 누르는 흐름이죠. 공격자는 그 경로로 오지 않습니다. 브라우저 개발자 도구로 DB를 직접 두드리고, 확장자를 `.jpg`로 바꾼 HTML을 올리고, 다른 사람 사진 경로를 찍어 보고, 결제 요청을 두 번 연속 보냅니다.

그래서 배포 직전에 코드 전수 감사를 따로 돌렸습니다. 결과는 High 3건, Medium 3건이었고, 고치는 동안 작업이 `v4.0`부터 `v4.12`까지 13개 묶음으로 늘었습니다. 이 글은 그 과정에서 실제로 내린 판단들입니다.

| 버전 | 무엇을 막았나 | 핵심 수단 |
| --- | --- | --- |
| v4.0 | 동시 요청 이중 차감, 좌표 스푸핑, API 쿼터 남용 | `deduct_gold_atomic` RPC, 서버 POI 검증, Rate Limit |
| v4.5 | 경제 컬럼 직접 조작, 던전 무한 골드 | 권한 회수 + `service_role` 전용 함수 + 보호 트리거 |
| v4.7 | 사진 공개 노출, XSS·CSRF·IDOR | Private 버킷 + Signed URL, `innerHTML` 제거, 미들웨어 |
| v4.8 | 위장 파일 업로드, DevTools 직접 쓰기 | 매직 바이트 검증, 16개 테이블 쓰기 정책 제거 |
| v4.9 | 집 주소 평문 노출, 탈퇴 후 잔존 데이터 | `AES-256-GCM`, `ON DELETE CASCADE` 정비 |
| v4.11 | 생활 반경·사적 대화 유추 | 할 일·Lv.3 목적지·채팅 암호화 + 평문 소거 |
| v4.12 | 아동 개인정보, 게스트 주소 수집 | 만 14세 확인 분리, 게스트 로컬 전용, 30일 파기 |

## 1. 경제: 클라이언트를 믿지 않는 세 겹

### 잔액 차감을 SQL 한 문장으로

가장 먼저 터지는 건 동시 요청입니다. 상점에서 아이템을 사는데 버튼이 두 번 눌리면, 흔한 구현은 이렇게 됩니다.

```ts
const { data: profile } = await supabase.from("profiles").select("gold").eq("id", user.id).single();
if (profile.gold < price) return error("INSUFFICIENT_GOLD");
await supabase.from("profiles").update({ gold: profile.gold - price }).eq("id", user.id);
```

읽고, 검사하고, 쓰는 사이에 다른 요청이 끼어듭니다. 두 요청 모두 "잔액 충분"을 읽고, 둘 다 차감을 씁니다. 실제로는 한 번만 차감되거나(아이템만 두 개), 반대로 마이너스 잔액이 생깁니다. 검사와 쓰기가 **한 문장이 아니어서** 생기는 문제입니다.

그래서 차감 자체를 DB 함수로 옮겼습니다. 조건을 `WHERE` 절에 넣으면 검사와 갱신이 같은 트랜잭션 안에서 원자적으로 처리됩니다.

```sql
CREATE OR REPLACE FUNCTION public.deduct_gold_atomic(p_amount INTEGER)
RETURNS INTEGER
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
  v_remaining INTEGER;
BEGIN
  UPDATE public.profiles
     SET gold = gold - p_amount
   WHERE id = auth.uid()
     AND p_amount > 0
     AND gold >= p_amount        -- 잔액 검사를 WHERE 안으로
  RETURNING gold INTO v_remaining;

  IF v_remaining IS NULL THEN
    RAISE EXCEPTION 'INSUFFICIENT_GOLD';  -- 한 행도 안 바뀌었으면 실패
  END IF;

  RETURN v_remaining;
END;
$$;
```

포인트는 `RETURNING`이 비어 있는지를 실패 신호로 쓰는 것입니다. `UPDATE`가 0행이면 조건이 안 맞았다는 뜻이니, 별도 `SELECT` 없이도 "잔액 부족"과 "동시 요청으로 이미 차감됨"을 같은 방식으로 처리할 수 있습니다.

### 적립은 더 위험합니다

차감은 최악이 마이너스 잔액이지만, 적립은 **원하는 만큼 골드를 만들 수 있는 통로**입니다. 차감용 RPC만 만들고 적립용 RPC를 클라이언트에 열어 두면, RPC 이름만 알면 `credit_gold_atomic(999999)`를 호출할 수 있습니다. 그래서 `008` 마이그레이션에서 적립 함수의 실행 권한을 회수하고, 사용자 ID를 인자로 받는 서버 전용 함수로 분리했습니다.

```sql
-- 클라이언트 역할에서는 호출 자체를 막습니다
REVOKE EXECUTE ON FUNCTION public.credit_gold_atomic(INTEGER)
  FROM PUBLIC, anon, authenticated;

-- 서버(service_role)만 쓰는 함수: 대상 유저를 명시적으로 받습니다
GRANT EXECUTE ON FUNCTION public.credit_gold_for_user(UUID, INTEGER)
  TO service_role;
```

여기서 끝내지 않고 `profiles`에 `BEFORE UPDATE` 트리거를 걸었습니다. 권한을 회수해도 테이블 `UPDATE` 권한이 남아 있으면 `gold`를 직접 고칠 수 있기 때문입니다.

```sql
CREATE OR REPLACE FUNCTION public.protect_profile_economy_columns()
RETURNS trigger
LANGUAGE plpgsql
SECURITY DEFINER
AS $$
BEGIN
  IF auth.role() = 'authenticated'
     AND (NEW.gold IS DISTINCT FROM OLD.gold
          OR NEW.total_exp IS DISTINCT FROM OLD.total_exp) THEN
    RAISE EXCEPTION 'DIRECT_ECONOMY_UPDATE_FORBIDDEN';
  END IF;
  RETURN NEW;
END;
$$;
```

### 쓰기 정책을 아예 없앴습니다

RLS는 "아무나 못 쓰게"까지는 쉽게 하는데, 조건부 정책은 실수하기 쉽습니다. `FOR UPDATE USING (auth.uid() = user_id)` 한 줄이면 본인 행은 다 고칠 수 있으니, 결국 골드와 경험치도 본인이 고칠 수 있는 구조가 됩니다.

그래서 경제·성장에 걸린 6개 테이블(`user_inventory`, `user_cosmetics`, `user_dungeon_progress`, `user_npc_affinity`, `user_npc_episodes`, `user_guild_reputation`)과 길드 의뢰 테이블에서 **클라이언트 쓰기 정책을 전부 제거**했습니다. 본인 `SELECT`만 남겼습니다.

이 선택의 대가도 분명합니다. 이제 서버 라우트가 유일한 쓰기 경로이므로, **검증과 Rate Limit이 곧 방어선**이 됩니다. 그래서 같은 단계에서 쓰기·외부 호출 API 8종(퀘스트 완료, 길드, 채팅, 할 일, 상점, 던전, 농사)에 Rate Limit(`429`)을 함께 넣었습니다. 권한을 좁히면 책임이 서버로 몰리기 때문에, 두 작업은 세트로 봐야 합니다.

### 같은 요청이 두 번 와도 한 번만 처리

보상 지급은 "이미 했는지"를 확인해야 합니다. 여기도 read-then-write를 쓰면 똑같이 새어 나갑니다. 조건을 `WHERE`에 넣고, 갱신된 행이 없으면 `409`로 돌려주는 형태로 통일했습니다.

```ts
const { data, error } = await supabase
  .from("user_quest_slots")
  .update({ status: "COMPLETED", completed_at: new Date().toISOString() })
  .eq("id", questId)
  .eq("user_id", user.id)
  .eq("status", "ACTIVE")          // 아직 완료 안 된 행만
  .select("id")
  .maybeSingle();

if (error) return json({ error: "INTERNAL" }, 500);
if (!data) return json({ error: "ALREADY_PROCESSED" }, 409);
// 여기서부터 골드 적립
```

적용 지점은 퀘스트 완료, 텃밭 수확, 길드 수락·취소, 할 일 보상입니다. 던전은 한 겹 더 얹었습니다. 입장할 때 `active_battle_monster_id`를 기록하고, `claim_victory`가 그 기록을 **소비**하며 승리 처리합니다. 입장하지 않고 승리 API만 호출하는 경로를 만들지 않으려는 것입니다.

### 마지막 겹은 DB 제약조건

입력 검증은 클라이언트에서도 하고 서버에서도 합니다. 그런데 이 둘은 모두 **우리가 쓴 코드**입니다. 서버 검증을 한 곳에서 빼먹으면 그대로 뚫립니다. 그래서 게시판의 오픈채팅 URL과 제출 이미지 URL은 DB에도 패턴을 걸었습니다.

```sql
ALTER TABLE public.guild_commissions
  ADD CONSTRAINT guild_open_chat_url_check
  CHECK (open_chat_url ~ '^https://open\.kakao\.com/o/[A-Za-z0-9_-]{4,64}$'),

  ADD CONSTRAINT guild_submission_image_url_check
  CHECK (submission_image_url ~ '^https://'
      OR submission_image_url ~ '^data:image/(jpeg|png|webp|gif);base64,');
```

클라이언트 → 서버 → DB 3중인 이유는 하나가 반드시 뚫린다고 가정하기 때문입니다. 3중이면 코드 두 곳에서 같은 실수를 해야 사고가 납니다.

## 2. 업로드와 웹 공격면

### 사진은 공개 버킷에 두지 않습니다

인증 사진에는 집 앞, 얼굴, 동네 간판이 찍힙니다. 공개 버킷에 올리면 URL을 아는 사람이 곧 볼 수 있는 구조이고, URL은 채팅·게시판·스크린샷으로 쉽게 새어 나갑니다.

`009`에서 버킷을 Private으로 바꾸고(5MB, 이미지 MIME 4종 제한), Storage RLS를 **본인 폴더 전용**으로 다시 걸었습니다.

```sql
CREATE POLICY "quest_photos_own_folder_select"
  ON storage.objects FOR SELECT TO authenticated
  USING (
    bucket_id = 'quest-photos'
    AND (storage.foldername(name))[1] = auth.uid()::text
  );
```

DB에는 공개 URL이 아니라 내부 URI만 남깁니다.

```ts
const path = `${user.id}/${crypto.randomUUID()}.${ext}`;
await admin.storage.from("quest-photos")
  .upload(path, buffer, { contentType, upsert: false });

// 화면에 보여줄 때만, 소유 확인 후 1시간짜리 서명 URL 발급
const { data } = await admin.storage
  .from("quest-photos")
  .createSignedUrl(path, 60 * 60);
```

조회 시에는 경로를 한 번 더 검사합니다. `..`가 들어 있거나 첫 세그먼트가 로그인한 사용자 ID와 다르면 거부합니다. Storage RLS가 있음에도 이 검사를 두는 이유는, 서버가 `service_role`로 서명 URL을 만들 때는 RLS를 우회하기 때문입니다. **RLS는 브라우저를 막고, 경로 검사는 우리 서버 코드를 막습니다.**

### 확장자와 Content-Type은 증거가 아닙니다

파일 이름은 클라이언트가 정합니다. `photo.jpg`라고 보내면서 내용은 HTML이나 SVG일 수 있습니다. 브라우저가 `Content-Type`을 믿고 렌더링하면 그 순간 저장형 XSS가 됩니다.

그래서 업로드 바이너리의 앞부분(매직 바이트)을 직접 읽어 실제 형식을 확인합니다.

```ts
type Signature = { mime: string; bytes: number[] };

const SIGNATURES: Signature[] = [
  { mime: "image/jpeg", bytes: [0xff, 0xd8, 0xff] },
  { mime: "image/png",  bytes: [0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a] },
  { mime: "image/gif",  bytes: [0x47, 0x49, 0x46, 0x38] },
];

function sniffImage(buffer: Uint8Array): string | null {
  for (const sig of SIGNATURES) {
    if (sig.bytes.every((b, i) => buffer[i] === b)) return sig.mime;
  }
  // WEBP은 RIFF....WEBP 형태라 두 군데를 같이 봅니다
  const riff = [0x52, 0x49, 0x46, 0x46].every((b, i) => buffer[i] === b);
  const webp = [0x57, 0x45, 0x42, 0x50].every((b, i) => buffer[8 + i] === b);
  return riff && webp ? "image/webp" : null;
}
```

선언한 형식과 실제 바이트가 다르면 거부하고, SVG는 목록에서 아예 뺐습니다. SVG는 `<script>`를 담을 수 있어서, 이미지 허용 목록에 넣는 순간 XSS 통로가 다시 열립니다. 저장 파일명도 원본 이름을 쓰지 않고 `crypto.randomUUID()`로 새로 만듭니다. 경로 조작과 파일명 기반 충돌을 같이 없애는 셈입니다.

### `innerHTML` 하나가 DOM-XSS 통로

지도 위 오버레이 문구에 사용자가 넣은 별명이 들어갑니다. 처음에는 문자열 템플릿을 `innerHTML`로 넣었는데, 별명에 태그를 넣으면 그대로 실행됩니다. 이 경로를 없애고 DOM API로 요소를 만들어 `textContent`로 넣도록 바꿨습니다. 색상 값은 `#RRGGBB` 형식인지 정규식으로 확인한 뒤에만 스타일에 씁니다.

게시판의 외부 링크도 같은 이유로 손봤습니다. 스킴을 검사한 뒤 `window.open(url, "_blank", "noopener,noreferrer")`로 엽니다. 헤더 쪽에는 CSP와 HSTS를 추가하고 `poweredByHeader`도 껐습니다.

### 교차 출처 상태 변경 차단

세션은 쿠키로 오갑니다. 그래서 다른 사이트에서 `/api/*`로 `POST`를 쏘면, 브라우저가 쿠키를 붙여 주는 구조에서는 그 요청이 로그인한 사용자의 요청처럼 도착합니다. 미들웨어에서 상태 변경 메서드만 골라 출처를 확인합니다.

```ts
const MUTATING = new Set(["POST", "PUT", "PATCH", "DELETE"]);

export function middleware(req: NextRequest) {
  const isApi = req.nextUrl.pathname.startsWith("/api/");
  if (isApi && MUTATING.has(req.method)) {
    const origin = req.headers.get("origin");
    const site = req.headers.get("sec-fetch-site");

    const sameOrigin = origin ? origin === req.nextUrl.origin : site !== "cross-site";
    const isServerCall = req.headers.get("authorization")?.startsWith("Bearer ");

    if (!sameOrigin && !isServerCall) {
      return new NextResponse("Forbidden", { status: 403 });
    }
  }
  return NextResponse.next();
}
```

크론과 서버 간 호출은 `Authorization: Bearer`를 쓰므로 이 검사를 통과합니다. 반대로 브라우저에서 온 교차 출처 요청은 `Origin`이 다르거나 `Sec-Fetch-Site`가 `cross-site`라 걸립니다. `/auth/callback`은 쿼리 길이에 상한도 걸었습니다. 긴 쿼리로 파싱 비용을 만드는 요청을 미리 자르는 것입니다.

### 서버가 외부 URL을 대신 열어 줄 때

길드 의뢰에는 오픈채팅 링크가 붙습니다. 없는 방 링크가 올라오면 의뢰가 성립하지 않으니, 서버가 링크를 열어 실제 방인지 확인합니다. 여기서 서버가 아무 URL이나 열면 SSRF가 됩니다. 내부 주소로 요청을 보내게 만들 수 있기 때문입니다.

그래서 호스트를 `open.kakao.com`으로 고정하고, 포트와 `user:pass@` 형태를 거부하고, 리다이렉트가 나면 목적지 호스트를 다시 검사합니다. 응답은 3초 타임아웃, 64KB 상한으로 자릅니다. 카카오 쪽이 일시 장애일 때는 "확인 불가"로 두고 통과시킵니다. 검증 실패로 정상 사용자를 막는 쪽이 더 나쁘기 때문입니다.

### 에러 메시지도 정보 유출입니다

DB 오류를 그대로 클라이언트에 돌려주면 테이블 이름, 컬럼 이름, SQL 조각이 그대로 나갑니다. 스키마를 알려 주는 셈입니다. `errorSanitizer`를 두고 원문은 서버 로그로만 남기고, 클라이언트에는 일반화한 코드와 메시지만 보냅니다.

## 3. PII 암호화: AES-256-GCM

### 왜 GCM인가

DB 컬럼 암호화에서 흔한 실수는 "암호화했으니 안전하다"고 믿는 것입니다. 하지만 암호문을 조작할 수 있으면, 복호화 결과가 쓰레기로 나오거나(패딩 오류) 의도한 값으로 바뀔 수 있습니다. GCM은 AEAD라서 **암호화와 무결성 검증을 한 번에** 합니다. 16바이트 인증 태그가 맞지 않으면 복호화가 예외로 끝납니다.

- 키: 32바이트(AES-256), 서버 환경변수 전용
- IV: 레코드마다 `randomBytes(12)`. GCM 표준 nonce 길이(96비트)
- 태그: 16바이트를 암호문 뒤에 붙여 저장
- 저장 형식: `enc:v1:` + base64(IV ‖ TAG ‖ CIPHERTEXT)

`enc:v1:` 접두사를 붙인 이유는 나중에 키를 바꾸거나 알고리즘을 올릴 때 **읽기 쪽에서 버전을 구분**하기 위해서입니다. 버전이 없으면 회전할 때 전체 행을 한 번에 바꿔야 합니다.

```ts
import { createCipheriv, createDecipheriv, randomBytes } from "node:crypto";

const PREFIX = "enc:v1:";
const IV_LEN = 12;
const TAG_LEN = 16;

export function encryptPii(payload: unknown): string {
  const iv = randomBytes(IV_LEN);
  const cipher = createCipheriv("aes-256-gcm", getPiiKey(), iv);
  const plain = Buffer.from(JSON.stringify(payload), "utf8");
  const body = Buffer.concat([cipher.update(plain), cipher.final()]);
  const tag = cipher.getAuthTag();          // 16바이트
  return PREFIX + Buffer.concat([iv, tag, body]).toString("base64");
}

export function decryptPii<T>(value: string | null): T | null {
  if (!value) return null;
  // 접두사가 없으면 예전 평문 행입니다 (레거시 호환)
  if (!value.startsWith(PREFIX)) return JSON.parse(value) as T;

  const raw = Buffer.from(value.slice(PREFIX.length), "base64");
  const iv = raw.subarray(0, IV_LEN);
  const tag = raw.subarray(IV_LEN, IV_LEN + TAG_LEN);
  const body = raw.subarray(IV_LEN + TAG_LEN);

  const decipher = createDecipheriv("aes-256-gcm", getPiiKey(), iv);
  decipher.setAuthTag(tag);
  const plain = Buffer.concat([decipher.update(body), decipher.final()]);
  return JSON.parse(plain.toString("utf8")) as T;
}
```

### 암호화만 하면 반쪽입니다 — 평문 컬럼 소거

처음엔 `home_encrypted`만 추가하고 기존 `home_lat`/`home_lng`/`home_address`를 그대로 두었습니다. 그런데 그러면 암호화는 **장식**이 됩니다. 관리자 콘솔, 백업 덤프, 분석용 쿼리, 장애 로그 어디서든 평문이 보이기 때문입니다.

그래서 저장할 때 평문 컬럼을 `NULL`로 지웁니다. 원래 `NOT NULL`이 걸린 컬럼은 자리표시자를 씁니다. 할 일 제목은 `'[encrypted]'`, 좌표는 `NULL`입니다.

```ts
await admin.from("user_todos").update({
  pii_encrypted: encryptPii({ title, placeName, lat, lng }),
  title: "[encrypted]",   // NOT NULL이라 자리표시자
  place_name: null,
  lat: null,
  lng: null,
}).eq("id", todoId).eq("user_id", user.id);
```

읽을 때는 암호문이 있으면 복호화하고, 없으면(마이그레이션 전 행) 평문 컬럼으로 폴백합니다. 배포 순서를 맞추기 위한 장치입니다. 스키마를 먼저 올리고 코드를 나중에 올려도, 그 반대로 해도 중간 상태에서 깨지지 않습니다.

### 어디까지 암호화했나

LBS 서비스에서 위치 이력은 곧 **생활 패턴**입니다. 집 주소만 가리면 절반입니다. 집에서 회사까지의 경로, 자주 가는 병원, 저녁에 들르는 편의점이 남아 있으면 같은 정보를 다른 각도에서 복원할 수 있습니다.

| 테이블 | 암호화 대상 | 평문 처리 |
| --- | --- | --- |
| `profiles` | `{ lat, lng, address }` 집 주소 | `home_lat`/`home_lng`/`home_address` → `NULL` |
| `user_todos` | `{ title, placeName, lat, lng }` | `title='[encrypted]'`, 위치 `NULL` |
| `user_quest_slots` | Lv.3 목적지 `{ targetPoiId, targetLat, targetLng }` | 타겟 컬럼 `NULL` |
| `lv1_chat_messages` | `content` (NPC와의 사적 대화) | 컬럼에 암호문만 |
| `quest_photo_logs` | `npc_reaction` (사진에 대한 반응) | 컬럼에 암호문만 |
| `user_visited_sanctuaries` | `pii_encrypted` (Phase 9 단골 성소 도감 대비) | 컬럼 신설만 |

할 일 제목을 암호화한 건 과해 보일 수 있습니다. 그런데 "치과 예약", "OO약국 들르기" 같은 제목은 위치보다 더 직접적으로 건강 정보를 드러냅니다. 사진에 대한 NPC 반응도 마찬가지입니다. 사진 자체는 Private 버킷에 있는데, 그 사진을 설명하는 텍스트가 평문이면 의미가 없습니다.

### 트레이드오프: 검색이 안 됩니다

암호화한 컬럼은 SQL로 검색·정렬·집계할 수 없습니다. `LIKE`도, `ORDER BY`도, 인덱스도 걸 수 없습니다. 그래서 대상을 좁게 잡았습니다.

- **암호화**: 본인만 조회하는 개인 기록(주소, 할 일, 목적지, 사적 대화)
- **평문 유지**: 게임 진행과 통계에 필요한 값(레벨, 골드, 퀘스트 상태, 길드 상태)

조회는 항상 본인 JWT를 검증한 서버 라우트를 거치고, 그 자리에서 복호화합니다. 브라우저가 Supabase 테이블을 직접 읽는 경로는 0건으로 확인했습니다. 복호화 대상이 "본인 행 몇 개"로 한정되니 성능 부담도 사실상 없습니다. 만약 "모든 유저의 할 일을 지역별로 집계" 같은 요구가 생기면, 그때는 암호화를 푸는 게 아니라 집계용 값을 별도로 설계해야 합니다.

### 키 관리가 암호화의 절반입니다

`PII_ENCRYPTION_KEY`는 32바이트 랜덤 값을 서버 환경변수에만 둡니다. `NEXT_PUBLIC_` 접두사를 붙이는 순간 브라우저 번들에 실려 나가므로 절대 금지입니다.

여기에는 되돌릴 수 없는 조건이 하나 붙습니다. **키를 잃으면 기존 암호문은 복호화할 수 없습니다.** 백업이 없으면 사용자 데이터가 영구히 쓰레기가 됩니다. 그래서 키 백업을 배포 체크리스트에 넣고, `enc:v1:` 버전 접두사로 회전 경로를 미리 열어 두었습니다. 새 키로 `enc:v2:`를 쓰고, 읽을 때 두 버전을 모두 받은 뒤, 백그라운드에서 재암호화하는 순서입니다.

로컬 개발에서는 키가 없으면 평문으로 폴백합니다. 편의를 위한 선택이지만, 배포 환경에서 키가 비어 있으면 암호화가 조용히 꺼진다는 뜻이기도 합니다. 그래서 프로덕션에서는 키 미설정 시 기동 단계에서 경고가 남도록 했습니다.

## 4. 개인정보보호법 대응

### 만 14세 확인을 동의와 분리

개인정보보호법 제22조의2는 만 14세 미만 아동의 개인정보 처리에 법정대리인 동의를 요구합니다. 실무에서 흔한 실수는 이걸 "약관 동의" 체크박스 하나에 섞는 것입니다.

그래서 `/auth`의 체크박스를 두 개로 나눴습니다.

- `[필수] 만 14세 이상입니다`
- `[필수] 이용약관·개인정보 처리방침·위치정보 수집에 동의합니다`

하나로 합치면 나중에 "연령 확인을 받았는가"를 증빙할 수 없습니다. 소셜 로그인 시작, 게스트 시작, 이메일 가입 세 경로 모두 같은 고지를 거치게 했습니다. 위치기반 서비스라 위치정보 수집 동의는 별도로 받습니다.

### 가장 강한 보호는 수집하지 않는 것

게스트 모드가 있습니다. 가입 없이 광장을 둘러보고 퀘스트를 한두 개 해 보는 상태입니다. 문제는 집 주소입니다. 게스트가 집 주소를 등록하면 서비스는 편해지지만, 그 사람의 집 좌표를 DB에 쌓을 근거(동의)가 없습니다. 게스트에게 처리방침 동의를 받았다고 해도, "가입 전 체험" 단계에서 집 위치를 영구 저장하는 건 과합니다.

그래서 게스트의 집 주소는 **서버로 보내지 않습니다**. `POST /api/user/home`은 익명 세션이면 `403`으로 거절하고, 클라이언트는 `localStorage`에만 임시로 둡니다.

```ts
const { data: { user } } = await supabase.auth.getUser(token);
if (!user || user.is_anonymous) {
  return NextResponse.json(
    { error: "GUEST_LOCAL_ONLY", localOnly: true },
    { status: 403 }
  );
}
```

정식 계정으로 연동하는 순간, 로컬에 있던 값이 한 번 암호화되어 서버로 이관됩니다. 사용자 입장에서는 "등록한 집 주소"가 그대로 유지되고, 서버 입장에서는 동의 없이 좌표를 보관한 기간이 0이 됩니다.

### 30일 미접속 게스트는 남기지 않습니다

게스트가 만든 사진과 기록도 쌓입니다. 목적이 끝난 데이터를 무기한 두면 그 자체가 리스크입니다. 일일 크론에서 다음 조건을 모두 만족하는 계정만 파기합니다.

- `is_anonymous = true` (게스트)
- 외부 identity 연동 없음 (정식 전환 안 됨)
- 마지막 활동이 30일 이전

Storage의 사진과 DB 행을 함께 지웁니다. 정식 계정은 이 조건에 걸리지 않으므로 크론이 건드리지 않습니다. 삭제 조건을 코드가 아니라 **쿼리의 필터로** 명시해 둔 게 중요합니다. 나중에 조건이 하나 늘어나도 여기만 보면 됩니다.

### 탈퇴는 세 곳을 동시에 지웁니다

회원 탈퇴는 "계정 행 하나 지우기"가 아닙니다. 데이터가 세 곳에 나뉘어 있기 때문입니다.

1. **Storage** — 인증 사진 (`quest-photos/{userId}/...` 전부)
2. **DB** — 프로필, 퀘스트, 할 일, 길드, 인벤토리…
3. **Auth** — 로그인 수단과 소셜 연동

셋 중 하나라도 남으면 "탈퇴했는데 남아 있다"가 됩니다. 그래서 `DELETE /api/account`가 순서대로 처리합니다. 확인 문구(`회원탈퇴`)를 입력받고, 분당 3회로 제한하고, 진행 중이거나 승인 대기 중인 길드 의뢰가 있으면 `409`로 보류합니다(보상이 오갈 수 있는 상태에서 지우면 상대방이 피해를 봅니다).

```ts
const paths = await listUserPhotos(user.id);          // {userId}/ 아래 전부
if (paths.length) await admin.storage.from("quest-photos").remove(paths);
await admin.auth.admin.deleteUser(user.id);           // FK CASCADE로 나머지 정리
```

`deleteUser`가 실패하지 않으려면 외래키가 정리되어 있어야 합니다. `011`에서 `auth.users`와 `profiles`를 참조하는 외래키 16개의 `ON DELETE CASCADE`/`SET NULL`을 점검했습니다. 이게 빠져 있으면 삭제가 막히거나 고아 행이 남는데, 두 경우 모두 "탈퇴가 안 된 것처럼 보이는" 상태가 됩니다.

### 고지 문서도 코드처럼 관리합니다

`/legal/terms`, `/legal/privacy`, `/legal/location` 세 문서를 두고, 코드 변경과 같이 갱신합니다.

- **국외 이전**(제28조의8): 어떤 항목이 어느 리전으로 가는지 표로
- **아동 보호**(제22조의2): 만 14세 미만 처리 제한
- **암호화**(제29조): 어떤 항목을 어떤 방식으로 암호화하는지
- **보호책임자**: 연락 창구

여기서 하나 조심한 게 있습니다. 저장소가 공개라서 실제 담당자 이메일을 코드에 넣으면 스팸 수집 대상이 됩니다. 그래서 기본값만 두고 배포 환경변수(`NEXT_PUBLIC_PRIVACY_CONTACT_EMAIL`)로 주입합니다. 처리방침 링크는 계정 모달과 단축키 도움말에 상시 노출합니다. 가입 화면에서만 보이면, 나중에 찾을 때 못 찾습니다.

## 5. 정리 — 남은 판단 다섯 개

- **"돌아간다"와 "안전하다"는 다른 테스트가 필요합니다.** 기능 테스트 111개를 통과한 코드에서 감사로 High 3건이 나왔습니다. 정상 경로만 밟는 테스트는 공격 경로를 검사하지 않습니다.
- **권한은 UI가 아니라 DB에 둡니다.** 버튼을 숨기는 건 UX이고, `REVOKE`와 RLS와 트리거가 보안입니다. 클라이언트 코드는 언제든 바뀔 수 있습니다.
- **평문 컬럼을 지우는 일이 암호화만큼 중요합니다.** 암호문을 옆에 두고 평문을 남기면, 그 평문이 새는 모든 경로(콘솔·백업·로그)가 그대로 구멍입니다.
- **게이트는 하나로 충분하지 않습니다.** 클라이언트·서버·DB 3중으로 걸어 두면, 코드 두 곳에서 같은 실수를 해야 사고가 납니다.
- **수집하지 않는 게 가장 강한 보호입니다.** 게스트 집 주소를 서버에서 거절한 건 구현이 귀찮아서가 아니라, 보관하지 않으면 유출될 것도 없기 때문입니다.

## 남은 숙제

- **Rate Limit을 인메모리에서 꺼내기.** 지금은 프로세스 메모리 기반이라 인스턴스가 늘어나면 한도가 인스턴스 수만큼 늘어납니다. Redis(Upstash)로 옮기는 게 다음 단계입니다.
- **키 회전 절차 문서화.** `enc:v2:` 이중 읽기 → 백그라운드 재암호화 → 구 키 폐기 순서를 런북으로 남겨야 합니다.
- **의존성 검사 자동화.** `npm audit`과 패키지 이름 사칭(slopsquatting) 확인은 아직 손으로 합니다. CI에 넣어야 합니다.
- **Storage 고아 파일 정리.** DB 행이 지워졌는데 파일이 남는 경우를 주기적으로 훑어야 합니다.
- **실제 침투 테스트.** 지금까지는 코드 감사와 자체 검증입니다. 밖에서 두드려 보는 단계가 남았습니다.

보안은 기능처럼 "완료"가 되는 지점이 없습니다. 그래서 이번에 남긴 건 체크리스트가 아니라 **경계**입니다. 어디까지가 서버 책임이고, 어디부터가 DB가 마지막으로 막아 주는지 정해 두면, 다음 기능을 붙일 때 어느 쪽을 손봐야 하는지 헷갈리지 않습니다.
