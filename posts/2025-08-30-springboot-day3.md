---
title: 스프링부트 3일차 (링크와 리다이렉트 ~ REST API)
date: 2025-08-30 22:44:00
summary: 링크와 리다이렉트, 데이터 수정·삭제, SQL 기본 문법과 로깅 설정, HTTP 메서드와 상태 코드, REST 컨트롤러로 CRUD API를 구현한 내용을 정리했습니다.
tags: [스프링부트, REST API, 백엔드, 스터디]
ai_assisted: false
---

### 용어 정리

- MVC: 서버의 역할을 분담하는 아키텍처 패턴 (Model, View, Controller)
- JPA: 서버와 DB 간의 데이터 처리(ORM) 담당
- SQL: DB 관리 언어
- HTTP: 웹 통신 규약(프로토콜)

### HTTP 메서드와 CRUD

- POST: 데이터 생성 요청 → SQL INSERT
- GET: 데이터 조회 요청 → SQL SELECT
- PATCH/PUT: 데이터 수정 요청 → SQL UPDATE
- DELETE: 데이터 삭제 요청 → SQL DELETE

### 게시판 내 이동 구현

- 링크: 뷰 파일에서 미리 정해 놓은 요청으로 간편히 전송. HTML <a> 태그 사용.
- POST/PUT 같은 경우는 <form> 태그로 전송
- 리다이렉트: 클라이언트가 보낸 요청을 마친 후, 다음 주소로의 재요청을 지시
- 분리된 기능을 연속적인 흐름으로 연결할 때 사용

**링크 vs 리다이렉트**

- 링크: 사용자가 직접 관여 (클릭 등)
- 리다이렉트: 서버와 클라이언트가 자동적으로 기능 연결

**예시 코드**

- <a> 태그 활용

```html
<a href="/users/{{id}}">Back</a>
```

- <form> 태그 활용

```html
<form action="/users/create" method="post">
  <!-- 입력 필드 -->
</form>
```

- 리다이렉트 활용 (Controller)

```java
return "redirect:/users/" + saved.getId();
```

### 데이터 수정 과정

→ 사용자에게 수정 페이지 보여주기

1. 뷰 페이지에서 Edit 클릭 → 수정 페이지 요청

2. 컨트롤러가 id와 일치하는 DB 데이터 조회 후 모델에 등록

3. 수정 페이지에서 해당 데이터 보여주기

```java
@GetMapping("/users/{id}/edit")
public String edit(@PathVariable Long id, Model model) {
    // 대상(기존) 데이터 불러오기
    User user = userRepository.findById(id).orElse(null);
    // 모델에 데이터(user 객체) 등록
    model.addAttribute("user", user);
    // 수정 페이지 반환
    return "/users/edit";
}
```

→ Edit.mustache 생성 (기존 new.mustache 복사 후 수정)

- form 태그의 action 속성을 /users/update 로 변경
- value 속성에 기존 값 넣어주기

→ 수정 데이터 처리하기

0\. Entity(User)에 id 필드 추가 후, toEntity()에도 id 포함

1. 사용자가 데이터 수정 후 서버로 전송

2. DTO → Entity 변환

3. 기존 데이터 유무 확인 (잘못된 접근 방지)

4. 기존 데이터가 있다면 수정

5. 저장된 엔티티의 getId() 사용 → 상세 페이지로 리다이렉트

```java
@PostMapping("/users/update")
public String update(UserForm form) { // DTO 매개변수
    log.info(form.toString());
    // DTO -> 엔티티 변환
    User user = form.toEntity();
    log.info(user.toString());
    // DB에서 원본 가져오기 (비정상적인 수정 방지)
    User target = userRepository.findById(user.getId()).orElse(null);
    // 값 갱신하기
    if (target != null) {
        userRepository.save(user);
    }
    return "redirect:/users/" + user.getId();
}
```

**SQL로 데이터 수정**

```sql
-- 형식
UPDATE 테이블명
SET 속성명 = 변경할값
WHERE 조건;
-- 여러 속성 수정 시
UPDATE users
SET name='OOO', age=20
WHERE id=1;
```

### 데이터 삭제 과정

1. 클라이언트가 삭제 요청

2. 컨트롤러가 DB에서 id로 조회 후 삭제

3. RedirectAttributes 로 메시지 전달

4. 목록 페이지로 리다이렉트

```java
@GetMapping("/users/{id}/delete") // HTML에는 DELETE 메서드가 없어 GET 사용
public String delete(@PathVariable Long id, RedirectAttributes rttr) {
    // 1. 삭제할 대상 가져오기
    User target = userRepository.findById(id).orElse(null);
    // 2. 대상 엔티티 삭제하기
    if (target != null) {
        // addFlashAttribute가 삭제 코드 꼭 뒤에 나와야 하나? -> 위치는 상관 X. 근데 보통 가독성을 위해 뒤에 놓음
        userRepository.delete(target);
        rttr.addFlashAttribute("msg", "계정이 삭제되었습니다!");
    }
    // 3. 결과 페이지로 리다이렉트하기
    return "redirect:/users";
}
```

**메시지 출력**

```html
<!--msg는 문자열값인데 {{#msg}} 사용하는 이유: 조건부 블록 문법. msg가 있을 때만 해당 블록이 출력됨-->
{{#msg}}
<div class="alert alert-primary">{{msg}}</div>
{{/msg}}
```

**SQL로 데이터 삭제**

```sql
-- 형식
DELETE [FROM] 테이블명 WHERE 조건;
-- 예시
DELETE FROM users WHERE id=1;
```

### SQL 기본 문법

```sql
-- 테이블 생성
CREATE TABLE 테이블명 (
    속성명1 자료형,
    속성명2 자료형,
    PRIMARY KEY (기본키)
);
-- 데이터 생성
INSERT INTO 테이블명 (속성1, 속성2) VALUES
(값1-1, 값1-2),
(값2-1, 값2-2);
```

### DB 관련 기본 설정

- resources/data.sql (더미 데이터 삽입)

```sql
insert into users(id, name, age) values (1,'홍길동',23);
```

- application.properties

```properties
spring.jpa.defer-datasource-initialization=true
# JPA 로깅 설정
logging.level.org.hibernate.SQL=DEBUG
spring.jpa.properties.hibernate.format_sql=true
logging.level.org.hibernate.type.descriptor.sql.BasicBinder=TRACE
# DB URL 설정
spring.datasource.generate-unique-name=false
spring.datasource.url=jdbc:h2:mem:testdb
```

### 로깅 (Logging)

- 쿼리: DB에 정보를 요청하는 구문
- 로깅: 시스템 동작 당시 상태와 정보를 기록하는 것 (총 7단계)

**→ 설정한 레벨 이상의 로그도 함께 출력됨. (숫자가 낮을수록 자세함)**

| 레벨 | 설명 |
| --- | --- |
| TRACE (1단계) | 제일 상세한 정보 |
| DEBUG (2단계) | 개발 단계에서 확인용 |
| INFO (3단계) | 일반 실행 흐름 |
| WARN (4단계) | 잠재적 문제 경고 |
| ERROR (5단계) | 오류 발생 |
| FATAL (6단계) | 치명적 오류 |
| OFF (7단계) | 로깅 꺼짐 |

### REST API

- 응답으로 화면(HTML)이 아닌 JSON 형태의 데이터를 전송
- 서버의 자원을 클라이언트(웹, 앱 등)에 구애받지 않고 사용할 수 있게 하는 설계 방식
- 모든 HTTP 메서드(GET, POST, PUT, PATCH, DELETE 등) 지원
- 실습 도구: JSON Placeholder, Talend API Tester
- REST: HTTP URL로 서버의 데이터(자원)를 명시 후, HTTP 메서드로 해당 데이터를 CRUD하는 것
- API: 클라이언트가 자원을 요청할 수 있도록 하는 서버의 인터페이스

### PUT vs PATCH (수정 메서드)

| 메서드 | 특징 | 예시 |
| --- | --- | --- |
| PUT | 기존 데이터를 전부 새 데이터로 교체<br>데이터가 없다면 새로 생성 | `PUT /users/1 → { "name": "홍길동", "age": 25 }` |
| PATCH | 기존 데이터의 일부 속성만 변경 | `PATCH /users/1 → { "age": 26 }` |

### HTTP 메시지 구조

HTTP 요청과 응답은 다음 4부분으로 구성됨

**1. 시작라인(Start Line)**

- 요청: GET /users HTTP/1.1
- 응답: HTTP/1.1 200 OK

**2. 헤더(Header): 요청/응답에 필요한 부가 정보 포함**

**3. 빈 줄(Blank Line): 헤더와 본문을 구분하기 위한 한 줄 공백**

**4. 본문(Body): 실제 전송되는 데이터**

### HTTP 상태 코드

클라이언트 요청의 결과(성공/실패 여부)를 알려주는 코드.

**응답 메시지의 시작라인에 포함됨.**

- 1XX (정보): 요청이 수신되어 처리 중
- 2XX (성공): 요청 정상 처리
- 3XX (리다이렉션): 요청을 완료하려면 추가 행동 필요
- 4XX (클라이언트 오류): 잘못된 요청으로 수행 불가
- 5XX (서버 오류): 서버 내부 문제로 수행 불가

## REST API 구현

### 주소 설계

필수는 아니지만, 같은 서버에서 웹 페이지 뷰와 API 모두 제공할 때 명확히 구분하기 위해 앞에 api/를 붙임.

- 조회: GET 메서드 (전체) /api/users, (개별)/api/users/{id}
- 생성: POST 메서드 /api/users
- 수정: PATCH 메서드 /api/users/{id}
- 삭제: DELETE 메서드 /api/users/{id}

### REST 컨트롤러 생성

```java
@RestController
```

REST 컨트롤러는 클래스 위에 RestController 어노테이션을 사용

### ResponseEntity와 HttpStatus

- 각각은 별개의 객체
- ResponseEntity: REST 컨트롤러의 반환형. 응답 데이터에 상태  HTTP 상태 코드 및 헤더, 본문 추가.
- HttpStatus: HTTP 상태 관리 클래스.

### 생성 기능 구현

```java
//POST
    @PostMapping("/api/users")
    public User create(@RequestBody UserForm dto) {
        //dto->엔티티
        User user = dto.toEntity();
        //저장한 엔티티 값 리턴
        return userRepository.save(user);
    }
```

- 메서드의 수행 결과로 단일 User을 반환하므로 반환형 User
- 요청으로부터 JSON 데이터를 받아와야하기 때문에 dto 앞에 @RequestBody 추가

### 조회 기능 구현

```java
//GET
    //전체 데이터 조회
    @GetMapping("/api/users")
    public List<User> index() {
        return userRepository.findAll();
    }
    //개별 데이터 조회
    @GetMapping("/api/users/{id}")
    public User show(@PathVariable Long id) {
        return userRepository.findById(id).orElse(null);
    }
```

- 전체 데이터 조회: 메서드의 수행 결과로 User 묶음을 반환하므로 반환형 List<User>
- 개별 데이터 조회: 메서드의 수행 결과로 단일 User을 반환하므로 반환형 User

### 수정 기능 구현

```java
//PATCH
    @PatchMapping("/api/users/{id}")
    public ResponseEntity<User> update(@PathVariable Long id, @RequestBody UserForm dto) {
        //dto->엔티티
        User user = dto.toEntity();
        //기존 데이터 조회
        User target = userRepository.findById(id).orElse(null);
        //잘못된 접근인지 확인 후 잘못된 요청(400) 반환
        if (target == null | id != user.getId()) {return ResponseEntity.status(HttpStatus.BAD_REQUEST).body(null);}
        //수정 후 정상 응답(200) 리턴
        target.patch(user);
        User updated = userRepository.save(target);
        return ResponseEntity.status(HttpStatus.OK).body(updated);
    }
```

- User을 ResponseEntity에 담아 반환하므로 반환형 ResponseEntity<User>
- 요청으로부터 JSON 데이터를 받아와야하기 때문에 dto 앞에 @RequestBody 추가
- 잘못된 요청인지 확인: 기존 데이터가 없거나, URL의 id와 dto 속 id가 일치하지 않는 경우 → 상태 코드 400(BAD_REQUEST) 반환기존 데이터 중 일부를 수정 요청받은 데이터로 교체 후, DB 수정 → 수정 후 데이터와 상태코드 200(OK) 반환
    - 기존 데이터 수정: 엔티티의 PATCH() 메소드

```java
public void patch(User user) {
        if (user.name != null) {this.name = user.name;}  //수정 요청 데이터에 name이 있다면 교체
        if (user.age!= null) {this.age= user.age;}  //수정 요청 데이터에 age가 있다면 교체
    }
```

### 삭제 기능 구현

```java
//DELETE
    @DeleteMapping("/api/users/{id}")
    public ResponseEntity<User> delete(@PathVariable Long id) {
        //기존 데이터 가져오기
        User target = userRepository.findById(id).orElse(null);
        //기존 데이터 유무 확인
        if (target == null) {
            return ResponseEntity.status(HttpStatus.BAD_REQUEST).body(null);
        }
        //삭제 후 상태 코드 리턴
        userRepository.delete(target);
        return ResponseEntity.status(HttpStatus.OK).body(null);
    }
```

- User을 ResponseEntity에 담아 반환하므로 반환형 ResponseEntity<User>
- 잘못된 요청인지 확인: 기존 데이터가 없는 경우 → 상태 코드 400(BAD_REQUEST) 반환
- 삭제 후 데이터와 상태코드 200(OK) 반환

> 참고: 《코딩 자율학습 스프링 부트 3 자바 백엔드 개발 입문》(저자: 홍팍)

---

*2025년 8월 30일에 [네이버 블로그](https://blog.naver.com/viva-1a-vida)에 올린 글을 옮겨 왔습니다.*

관련 저장소: [mingging27/springboot_study](https://github.com/mingging27/springboot_study)
