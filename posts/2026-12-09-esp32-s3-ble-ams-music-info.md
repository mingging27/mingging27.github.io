---
title: ESP32-S3에서 BLE AMS로 아이폰 음악 정보 읽기
date: 2026-12-09 21:40:00
summary: AMS 구독은 성공했는데 알림이 한 번도 오지 않았습니다. 원인은 엔티티 속성 플래그를 쓰지 않은 것과, iOS 쪽에 남아 있던 본딩 캐시였습니다.
tags: [ESP32, BLE, 트러블슈팅]
ai_assisted: false
---

작은 OLED에 지금 재생 중인 곡을 띄우려고 ESP32-S3를 BLE 중앙(Central) 역할로 돌렸습니다. 아이폰의 미디어 정보를 읽는 표준 경로가 **AMS(Apple Media Service)** 라서 그쪽으로 붙었는데, 구독까지는 성공한다고 나오는데 알림이 한 번도 오지 않았습니다.

## 문제

스캔 → 연결 → 서비스 검색 → 특성(characteristic) 구독 순서로 진행했고, `subscribe()` 는 `true` 를 반환했습니다. 그런데 콜백이 호출된 적이 없습니다. 시리얼 로그에는 구독 성공만 찍혀 있었습니다.

AMS 구성은 다음과 같습니다.

| 항목 | UUID |
| --- | --- |
| 서비스 | `89D3502B-0F36-433A-8EF4-C502AD55F8DC` |
| Entity Update (Notify) | `2F7CABCE-808D-411F-9A0C-BB92BA96C102` |
| Entity Attribute (Write) | `C6B2F38C-23AB-46D8-A6AB-A3A870BBD5D7` |
| Remote Command (Write) | `9B3C81D8-57B1-4A8A-B8DF-0E56F7CA51C2` |

## 원인을 좁히는 순서

확인할 것을 세 가지로 나눴습니다.

1. **알림이 아예 안 오는가, 와서 빈 값인가** — 콜백 첫 줄에 로그를 찍어 구분했습니다. 아예 안 왔습니다.
2. **구독만으로 값을 주는 서비스인가** — AMS는 아닙니다. Entity Attribute에 *어떤 속성을 받을지* 플래그를 써야 그 속성이 Entity Update로 흘러나옵니다.
3. **iOS가 이전 연결을 기억하고 있는가** — 같은 이름으로 여러 번 페어링을 반복하면 서비스 목록이 갱신되지 않는 경우가 있었습니다.

실제 원인은 2번이었습니다. 플래그를 쓰지 않았으니 iOS 입장에서는 보낼 속성이 지정되지 않은 상태였고, 구독은 걸려 있어도 알림이 발생하지 않았습니다.

## 해결

플래그를 **먼저 쓰고**, 그 다음 구독을 겁니다. 반대 순서면 첫 값을 놓칠 수 있습니다.

```cpp
static BLEUUID svcAMS("89D3502B-0F36-433A-8EF4-C502AD55F8DC");
static BLEUUID chUpdate("2F7CABCE-808D-411F-9A0C-BB92BA96C102");
static BLEUUID chAttr("C6B2F38C-23AB-46D8-A6AB-A3A870BBD5D7");

// 첫 바이트: 엔티티 ID (0x00 = Player)
// 둘째 바이트: 받을 속성 비트 플래그 (이름 | 타입 | 재생 상태)
uint8_t flags[2] = {0x00, 0x07};
attrChar->writeValue(flags, sizeof(flags), true);

updateChar->registerForNotify([](BLERemoteCharacteristic *, uint8_t *data,
                                 size_t len, bool) {
  if (len < 2) return;
  const uint8_t entityId = data[0];   // 0x00 Player, 0x01 Queue, 0x02 Track
  const uint8_t attrId   = data[1];   // 0x00 Name, 0x01 Type, 0x02 PlaybackInfo
  if (entityId != 0x00 || attrId != 0x00) return;

  // 나머지가 값. Name 은 UTF-8 문자열입니다.
  std::string title(reinterpret_cast<const char *>(data) + 2, len - 2);
  Serial.printf("now playing: %s\n", title.c_str());
});
```

`writeValue(..., true)` 의 마지막 인자는 응답 요청 여부입니다. 응답을 기다리면 연결이 끊긴 뒤 콜백이 늦게 오는 경우가 있어 로그를 남겨 두는 편이 낫습니다.

## 며칠 더 써 보고 알게 된 것

- **연결이 끊기면 플래그도 초기화됩니다.** 재연결 때마다 Attribute에 다시 써야 합니다. 안 쓰면 "가끔 되는" 상태가 됩니다.
- **앨범 아트는 AMS로 오지 않습니다.** 이름·아티스트·재생 상태·볼륨만 옵니다. 커버를 띄우려면 다른 경로가 필요합니다.
- **Track 엔티티는 Player와 별개입니다.** 곡이 바뀔 때 Player의 Name만 갱신되는 경우가 있어, 트랙 정보가 필요하면 엔티티 ID별로 따로 처리해야 합니다.
- 아이폰 쪽에서 기기를 지우고 다시 붙이면 3번(캐시) 문제가 사라집니다. 원인 후보에서 지우기 전에 한 번은 시도해 볼 만합니다.

## 남은 것

재생/일시정지는 Remote Command에 명령 바이트를 쓰면 됩니다. 다만 어떤 명령을 지원하는지는 아이폰이 알려 주는 목록을 읽어야 해서, 그 부분은 아직 정리하지 못했습니다.
