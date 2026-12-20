---
title: 스프링부트 4일차 (서비스와 트랜잭션 ~ 테스트 코드 작성)
date: 2025-08-31 22:54:00
summary: REST 컨트롤러에서 서비스 계층을 분리하고 @Transactional로 롤백을 확인한 실습, JUnit 테스트 코드로 조회·생성 기능을 검증한 내용을 정리했습니다.
tags: [스프링부트, 트랜잭션, 테스트, 스터디]
ai_assisted: false
---

## 서비스와 트랜잭션

**[ REST 컨트롤러 - 서비스 - 리파지터리 ]**

- REST 컨트롤러: URL 요청 확인 및 응답
- 서비스: 서버의 핵심 기능 처리 (리파지터리에 명령하기 등...)
- 리파지터리
- 트랜잭션: 업무 처리의 최소 단위. 모두 성공해야하는 일련의 과정.
- 롤백: 트랜잭션이 실패했을 때, 해당 트랜잭션 진행 전으로 원상 복구하는 것.

## 서비스 계층 생성

```java
@Autowired
private UserService userService;
```

- 기존 Rest 컨트롤러에 선언한 UserRepository를 UserService로 수정

### UserService 클래스 생성

```java
@Service //서비스 객체 생성
public class UserService {
    //서비스: 요청 처리
    @Autowired
    private UserRepository userRepository;
}
```

project 디렉터리에 service 패키지 생성 > UserState 클래스 생성

- @Service 어노테이션: 서비스 객체임을 선언
- UserRepository 선언 및 주입

### 조회 컨트롤러-서비스 분리

```java
//GET
    // 전체 조회
    @GetMapping("api/users")
    public List<User> index() {
        return userService.index();
    }
    // 개별 조회
    @GetMapping("/api/users/{id}")
    public User show(@PathVariable Long id) {
        return userService.show(id);
    }
```

**UserController**

- 요청 전달 및 응답 클라이언트에 userService의 반환값 전달

```java
//GET
    //전체 조회
    public List<User> index() {
        return userRepository.findAll();
    }
    //개별 조회
    public User show(Long id) {
        return userRepository.findById(id).orElse(null);
    }
```

**UserService**

### 생성 컨트롤러-서비스 분리

```java
//POST
    @PostMapping("api/users")
    public ResponseEntity<User> create(@RequestBody UserForm dto) {
        User created = userService.create(dto);
        //데이터 생성 성공 -> OK(200)와 저장한 데이터 반환, 실패 -> BAD_REQUEST(400) 반환
        return (created != null)?
                ResponseEntity.status(HttpStatus.OK).body(created):
                ResponseEntity.status(HttpStatus.BAD_REQUEST).build();
    }
```

**UserController**

- 상태 코드를 반환하기 위해 반환형을 ResponseEntity<User>로 변경
- 요청 전달
- 삼항 연산자를 사용해 userService 반환값에 따라, 상태 코드와 User객체 전달
    - 삼항 연산자: return (조건)? 참 : 거짓

```java
public User create(UserForm dto) {
        User userEntity = dto.toEntity();
        // 클라이언트로부터 입력받은 데이터에 id값이 있는지 확인
        if (userEntity.getId() != null) return null;
        return userRepository.save(userEntity);
    }
```

**UserService**

- 기존 데이터가 손상되는 것을 방지하여, 입력 받은 데이터가 id가 없는(적절한) 데이터인지 확인

여기서 '엔티티에 id를 자동 부여하는 @GeneratedValue 붙였으니까 엔티티 객체를 생성하면 id가 자동으로 들어가서, toEntity() 이후에 id null 체크해도 그게 DB에서 생성된 건지, 사용자가 조작한 건지 구분 못하는 거 아닌가? DTO 상태에서 id를 확인해야하는 거 아냐?'라는 의문이 생겨 찾아봤습니다...

**@GeneratedValue(strategy = GenerationType.IDENTITY) 는 새로운 엔티티 객체를 생성할 때가 아닌, DB에 insert할 때에 id를 채워주기 때문에 엔티티 생성 직후에는 id값이 null인 것을 확인할 수 있었습니다.**

즉, DTO→엔티티 변환 직후 id값이 존재 = 클라이언트로부터 전달받은 dto에 id 값이 존재. 따라서, null로 바꿔주면 된다!

**.body(null) vs .build()**

| 작업 유형 | 상태 코드 | 본문 유무 | 사용 이유 |
| --- | --- | --- | --- |
| 조회(GET) | 200 OK | body null 가능 | 요청 성공, 데이터가 없을 수도 있음 |
| 생성(POST) | 201 Created | body null 가능 | 생성 성공, 반환할 내용 없을 수도 있음 |
| 수정(PUT/PATCH) | 200 OK | body null 가능 | 수정 성공, 반환할 내용 없을 수도 있음 |
| 삭제(DELETE) | 204 No Content | body 없음 | 삭제 성공, 본문은 필요 없음 → .build() 사용 |

- 성공 = 상태 코드로 알리고 싶으면 .build()
- 성공 = 데이터 반환 의도가 있으면 .body(null)

### 수정 컨트롤러-서비스 분리

```java
//PATCH
    @PatchMapping("/api/users/{id}")
    public ResponseEntity<User> update(@PathVariable Long id, @RequestBody UserForm dto) {
        User updated = userService.update(id, dto);
        return (updated != null) ?
            ResponseEntity.status(HttpStatus.OK).body(updated):
            ResponseEntity.status(HttpStatus.BAD_REQUEST).build();
    }
```

**UserController**

- 요청 전달
- 삼항 연산자를 사용해 userService 반환값에 따라, 상태 코드와 User객체 전달

```java
public User update(Long id, UserForm dto) {
        log.info(dto.toString());
        //dto->엔티티 변환 및 타겟 유무 확인
        User userEntity = dto.toEntity();
        User target = userRepository.findById(id).orElse(null);
        //잘못된 요청(400) 처리, 타겟이 비어있거나, url 속 id와 엔티티 속 id가 불일치할 때
        if(target == null || id != userEntity.getId()) {
            log.info("잘못된 요청! id:{}, user: {}", userEntity.getId(), userEntity.toString());
            return null;
        }
        //내용 수정 후 업데이트
        target.patch(userEntity);
        User updated = userRepository.save(target);
        return updated;
    }
```

**UserService**

- 반환형을 User로 설정

### 삭제 컨트롤러-서비스 분리

```java
//DELETE
    @DeleteMapping("/api/users/{id}")
    public ResponseEntity<User> delete(@PathVariable Long id) {
        User deleted = userService.delete(id);
        return (deleted != null)?
                ResponseEntity.status(HttpStatus.NO_CONTENT).build():
                ResponseEntity.status(HttpStatus.BAD_REQUEST).build();
    }
```

**UserController**

- 요청 전달
- 삼항 연산자를 사용해 userService 반환값에 따라, 성공 시 NO_CONTENTS를, 실패 시 BAD_REQUEST를 전달

```java
public User delete(Long id) {
        //대상 확인
        User target = userRepository.findById(id).orElse(null);
        //잘못된 요청 처리
        if(target == null) {
            return null;
        }
        //삭제 후 정상 응답(200)
        userRepository.delete(target);
        return target;
    }
```

**UserService**

- 반환형을 User로 설정

### 트랜잭션 실습

1. 여러 개의 데이터 생성 요청

2. 중간에 의도적으로 오류 발생 시킴

3. 롤백 확인

```java
//트랜잭션
    @PostMapping("/api/users/transaction")
    public UserEntity<List<User>> transationTest(@RequestBody List<UserForm> dtos) {
        List<User> userList = userService.transactionTest(dtos);
        return (userList != null)?
                ResponseEntity.status(HttpStatus.OK).body(userList):
                ResponseEntity.status(HttpStatus.BAD_REQUEST).build();
    }
```

**UserController**

- User 객체를 담은 리스트와 상태코드를 반환 → 메서드의 반환형 UserEntity<List<User>>
- 여러 데이터를 받아오므로 List<UserForm>형 매개변수 dtos

```java
//트랜젝션
    @Transactional
    public List<User> transactionTest(List<UserForm> dtos) {
        // dtos -> Entitys
        List<User> users = dtos.stream()
                .map(dto -> dto.toEntity())
                .collect(Collectors.toList());
        // DB에 저장
        users.stream()
                .forEach(user -> userRepository.save(user));
        // 예외 발생
        User target = userRepository.findById(-1L) //L이 붙는 이유: 리터럴 (기본이 int인데 id는 long타입이니까)
                .orElseThrow(() -> new IllegalArgumentException("예외 발생"));
        return users;
    }
```

**UserService**

- @Transaction 어노테이션: 이 메서드가 하나의 트랜잭션임을 선언하여, 수행 중 실패하면 롤백함
- 스트림 문법: 리스트 같은 자료구조에서 하나씩 순회하며 처리 (반복문 같은 것)
    - .map(dto -> dto.toEntity()): dto를 하나씩 엔티티로 매핑 (형변환, 반환값 O)
    - .collect(Collectors.toList()): 매핑한 것들을 하나의 리스트로 만듦
    - .forEach(user -> userRepository.save(user)): user(요소)를 하나씩 DB에 저장 (코드 수행, 반환값X)
- 유효하지 않은 id로 DB 데이터를 찾는 요청을 보내어 의도적으로 예외 발생
    - .orElseThrow(): 값이 있으면 해당 값 반환, 없으면 전달값의 예외 발생
    - () -> new IllegalArgumentException("예외 발생"): 람다 표현식
    - () : 매개변수가 없음
    - -> : 람다 화살표
    - new IllegalArgumentException("예외 발생") : 실행될 코드 (예외 객체 생성)

**.orElse() vs .orElseThrow()**

| 메서드 | 용도 | 값이 없을 때 |
| --- | --- | --- |
| `.orElse(T other)` | Optional 안에 값이 있으면 그 값을, 없으면 기본값을 반환 | other를 반환 |
| `.orElseThrow(Supplier<? extends X> exceptionSupplier)` | Optional 안에 값이 있으면 그 값을 반환 | 값이 없으면 지정한 예외를 던짐 |

→ .orElse 사용 시 null인지 판단했던 과정을 안 거치고 바로 예외 처리

## 테스트

- 프로그램이 의도한대로 작동하는지 확인하는 과정
- 문제 예방 및 코드 변경 부작용 최소화

### 테스트 코드

- 자동으로 반복적인 검증을 수행하는 테스트 도구
- 여러 경우(테스트 케이스, 성공/실패)를 고려하여 작성
- 통과 O: 코드 리팩터링 / 통과 X: 디버깅 (오류를 찾고 수정)
- 구성
    - 예상 데이터
    - 실제 데이터
    - 비교 및 검증

### 테스트 주도 개발

1. 실패하는 테스트 코드 추가

2. 테스트 통과 위한 최소한의 코드 작성

3. 테스트 통과를 유지하며 리팩터링 및 확장

**→ 새로운 기능을 추가할 때마다 먼저 테스트를 작성**

### userService 테스트 코드 작성

```java
@SpringBootTest //스프링부트와 연동해 통합 테스트 수행
class UserServiceTest {
    @Autowired
    UserService userService;
}
```

**UserServiceTest 생성**

- @SpringBootTest 어노테이션 선언: 스프링부트와 연동하여 테스트를 수행
- userService 객체 선언

### 조회 코드 테스트

```java
    @Test   //테스트를 위한 코드임
    void index() {
        //예상 데이터
        User a = new User(1L, "홍길동", "23");
        User b = new User(2L, "김ㅁㅁ", "34");
        User c = new User(3L, "권ㅇㅇ", "11");
        // 여기서 생성되는 expected 리스트는 정적 리스트로, add()나 remove() 메서드 사용 불가
        // 수정하기 위해서는 동적 리스트로 전환해야함 new ArrayList<>(expected)
        List<User> expected = new ArrayList<User>(Arrays.asList(a, b, c));
        //실제 데이터
        List<User> users = userService.index();
        //비교 및 검증
        assertEquals(expected.toString(), users.toString());
    }
```

**전체 조회**

- @Test 어노테이션: 테스트 코드 선언
- Arrays.asList(a, b, c): a, b, c를 요소로 한 정적 리스트 생성
    - 이 코드에서는 add, remove가 필요없기 때문에 이 상태로 List<User> expected = Arrays.asList(a, b, c); 해도 됨
- String 상태로 두 데이터 비교, 검증

```java
    @Test
    void show_성공_존재하는_id_입력() {
        //예상 데이터
        Long id = 1L;
        User expected = new User(id, "홍길동", "23");
        //실제 데이터
        User user = userService.show(id);
        //비교 및 검증
        assertEquals(expected.toString(), user.toString());
    }
```

**개별 조회 (성공)**

```java
    @Test
    void show_실패_존재하지_않는_id_입력() {
        //예상 데이터
        Long id = -1L;
        User expected = null;  //존재하지 않는 id를 입력하면 null이 반환되니까
        //실제 데이터
        User user = userService.show(id);
        //비교 및 검증
        assertEquals(expected, user);
    }
```

**개별 조회 (실패)**

### 생성 코드 테스트

```java
// 전체 테스트 시, create의 성공으로 인해 DB에 새로운 data를 추가하기 때문에 데이터가 오염되어 index 테스트가 제대로 작동하지 X
// -> create_성공() 메소드를 트랜젝션 처리하여, 테스트가 끝나면 롤백 시켜야함
    @Test
    @Transactional
    void create_성공_name과_age만_있는_dto_입력() {
        //예상 데이터
        String name = "홍길동";
        int age = 23;
        UserForm dto = new UserForm(null, name, age);
        User expected = new User(4L, name, age);
        //실제 데이터
        User user = userService.create(dto);
        //비교 및 검증
        assertEquals(expected.toString(), user.toString());
    }
```

**생성 (성공)**

- DB를 변경하는 테스트 코드(생성, 삭제, 수정 등)는 트랜잭션 선언을 하여, 실행이 끝나면 다시 롤백되어 DB에 변동이 없도록 함.

```java
@Test
    void create_실패_id가_포함된_dto_입력() {
        //예상 데이터
        Long id = 1L;
        String name = "홍길동";
        int age = 23;
        UserForm dto = new UserForm(id, name, age);
        User expected = null;
        //실제 데이터
        User user = userService.create(dto);
        //비교 및 검증
        assertEquals(expected, user);
    }
```

**생성 (실패)**

**서비스 계층 vs 테스트 계층 트랜잭션 비교**

| 구분 | 서비스 계층 (실제 운영) | 테스트 계층 (Spring Boot Test) |
| --- | --- | --- |
| 목적 | 비즈니스 로직에 따라 실제 데이터 반영 | 테스트 격리, DB 상태 원복 |
| 정상 종료 | Commit (DB 반영됨) | Rollback (DB 원래대로 복구) |
| 예외 발생 | Rollback (DB 반영 안 됨) | Rollback (DB 원래대로 복구) |
| @Transactional 의미 | 성공 시 commit / 실패 시 rollback | 성공/실패 관계없이 rollback |
| DB 상태 | 실행 결과가 그대로 DB에 남음 | 테스트 실행 전 상태로 유지 |
| 이유 | 현실 서비스라 데이터가 살아 있어야 함 | 테스트들이 서로 간섭하지 않게 하기 위함 |

**Q: 실패 테스트에서도 트랜잭션이 필요한가?**

A: 실패하는 로직이라도 DB에 일부 데이터가 반영될 수 있음 → 실패/예외 상황 테스트에도 @Transactional을 붙여서 롤백되게 하는 게 안전
> 참고: 《코딩 자율학습 스프링 부트 3 자바 백엔드 개발 입문》(저자: 홍팍)

---

*2025년 8월 31일에 [네이버 블로그](https://blog.naver.com/viva-1a-vida)에 올린 글을 옮겨 왔습니다.*

관련 저장소: [mingging27/springboot_study](https://github.com/mingging27/springboot_study)
