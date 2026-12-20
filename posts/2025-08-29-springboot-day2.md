---
title: 스프링부트 2일차 (폼 데이터 처리 ~ 데이터 조회)
date: 2025-08-29 18:18:00
summary: 폼 데이터를 DTO로 받아 엔티티로 바꾸고 JPA 리파지터리로 H2 DB에 저장하는 흐름, 롬복 리팩터링, 단일·목록 데이터 조회와 기본 생성자가 필요한 이유를 정리했습니다.
tags: [스프링부트, JPA, 백엔드, 스터디]
ai_assisted: false
---

### 폼 데이터

- HTML의 <form> 태그를 통해 웹 브라우저에서 key=value 형태로 묶여 서버로 전송되는 데이터

→ 서버의 컨트롤러에 의해 DTO 객체에 담김 → DB에 저장

```html
<form action="/users/create" method="post">
    <input type="text" name="username" value="viv">
    <input type="number" name="age" value="27">
    <button type="submit">제출</button>
</form>
```

### 입력 폼 만들기

**뷰 템플릿 페이지 생성 (CSS 적용은 선택 사항)**

- 위치: templates/users/new.mustache
- form 태그에 action, method 속성 추가
- DTO 필드명과 동일한 name 속성을 지정

```html
{{>layouts/header}}
    <h1>회원 등록</h1>
    <form action="/users/create" method="post">
        <label>이름</label>
        <input type="text" name="username">
        <label>나이</label>
        <input type="number" name="age">
        <button type="submit">등록</button>
    </form>
{{>layouts/footer}}
```

**컨트롤러 생성**

- 위치: controller/UserController.java

```java
@Controller
public class UserController {
    @GetMapping("/users/new")
    public String newUserForm() {
        return "users/new"; // templates/users/new.mustache
    }
}
```

### 폼 데이터 받기

### 컨트롤러에 @PostMapping 추가

```java
@PostMapping("/users/create")
public String createUser() {
    return "";
}
```

### DTO (Data Transfer Object)

- 위치: dto/UserForm.java
- DTO는 폼 데이터와 동일한 필드를 가짐
- 전송받은 데이터를 필드에 저장하는 생성자 추가

```java
public class UserForm {
    private String username;
    private int age;
    public UserForm(String username, int age) {
        this.username = username;
        this.age = age;
    }
}
```

### 폼 데이터를 DTO에 담기

컨트롤러 메서드에서 매개변수로 DTO를 받아옴

```java
// 폼 데이터 처리
@PostMapping("/users/create")
public String createUser(UserForm form) {
    System.out.println(form);
    return "";
}
```

### 데이터베이스

- 데이터를 행과 열로 저장해 관리
- 실습에서는 H2 DB 사용

### JPA

- 자바로 DB에 명령을 내릴 수 있는 도구
- 데이터를 객체 지향적으로 관리 가능
- 도구로는 엔티티와 리파지터리가 있음

### 엔티티

- 자바 객체를 DB가 이해할 수 있게 만든 것

```java
@Entity  // @Entity 어노테이션: JPA 제공, 엔티티임을 선언 > 이 클래스를 기반으로 DB 테이블 생성
public class User {
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;
    @Column private String username; // @Column 어노테이션 (각 변수마다 선언)
    @Column private int age;
    public User(Long id, String username, int age) {  // 생성자 추가
        this.id = id;
        this.username = username;
        this.age = age;
    }
    public User() {}
}
```

### DTO를 엔티티로 변환

UserForm에 toEntity() 추가

```java
public User toEntity() {
    return new User(null, username, age);
}
```

### 리포지토리

- 엔티티를 DB에 저장/관리하는 인터페이스
- 위치: repository/UserRepository.java
- CrudRepository 상속 > CrudRepository사 제공하는 DB에 데이터 생성/조회/수정/삭제(CRUD) 기능을 사용 가능

```java
// extends CrudRepository<엔티티 클래스 타입, 대푯값 타입>: JPA에서 제공하는 CrudRepository 상속
public interface UserRepository extends CrudRepository<User, Long> {
    // 기본 CRUD 기능 제공 (save, findAll, delete 등)
}
```

### 리포지토리로 엔티티 저장

컨트롤러에서 DTO → 엔티티 변환 → 저장

```java
@Autowired
private UserRepository userRepository;
@PostMapping("/users/create")
public String createUser(UserForm form) {
    // 1. DTO를 엔티티로 변환
    User user = form.toEntity();
    // 2. 리파지터리로 엔티티를 DB에 저장
    User saved = userRepository.save(user);
    return "";
}
```

### DB 데이터 조회

**H2 DB 접속 방법**

1. application.properties에 설정

```properties
spring.h2.console.enabled=true
```

1. http://localhost:8080/h2-console 접속

2. JDBC URL 입력 후 Connect

**SQL 예시**

```sql
SELECT username, age FROM USER;
INSERT INTO USER(username, age) VALUES('viv', 27);
```

### 데이터 이동 경로

**사용자 입력이 서버로 들어가 DB에 저장되기까지**

### 리팩터링

- 코드의 기능 변화 없이, 구조 / 성능 개선하는 작업
- 실습에서는 롬복(간소화 라이브러리) 사용

### 롬복 설치

- build.gradle 파일 dependencies에 다음 코드 추가 후 코끼리 아이콘 클릭

```groovy
compileOnly 'org.projectlombok:lombok'
annotationProcessor 'org.projectlombok:lombok'
```

### DTO 리팩터링, 엔티티 리팩터링

- 생성자 메소드 삭제 -> @AllArgsConstructor 어노테이션: 클래스의 모든 필드를 매개변수로 한 생성자
- toString 메소드 삭제 -> @ToString 어노테이션

```java
import com.example.firstproject.entity.Member;
import lombok.AllArgsConstructor;
import lombok.ToString;
@AllArgsConstructor  // 모든 필드를 매개변수로 갖는 생성자 자동 생성
@ToString  // toString 자동 생성
public class MemberForm {
    private String username;
    private int age;
    public User toEntity() {  // 엔티티 변환
        return new User (null, username, age);
    }
}
```

### 컨트롤러에 로그 생성

- @Slf4j 어노테이션 추가: 로깅(프로그램 수행 과정 기록) 기능 사용
- 기System.out.println() -> log.info() 수정: form.toString(), user.tiString(), saved.toString() 기록

```java
@Slf4j  // 위치 주의!!
@Controller
public class MemberController {
    // 중간 코드 생략
    @PostMapping("/users/create")
      public String createUser(UserForm form) {
          log.info(form.toString());
          // System.out.println(form.toString());
          // 1.DTO를 엔티티로 변환
          User user = form.toEntity();
          log.info(user.toString());
          // System.out.println(user.toString());
          // 2.리파지터리로 엔티티를 DB에 저장
          User saved = userRepository.save(user);
          log.info(saved.toString());
          // System.out.println(saved.toString());
          return "";
      }
}
```

## 데이터 조회

### 데이터 조회 과정

1. 사용자가 URL로 데이터를 요청

2. 서버의 컨트롤러가 해당 URL에서 필요한 데이터의 정보를 리포지터리에 전달

3. 리포지터리가 DB에 해당 데이터 조회 요청

4. DB가 데이터를 찾아 엔티티로 반환

5. 반환된 엔티티는 모델을 통해 뷰 템플릿으로 전달

6. 사용자에게 출력

## 단일 데이터 조회

### 0. 엔티티에 기본 생성자 추가하기

스프링 JPA를 사용하기 위해서는 기본 생성자가 꼭 필요함

이유: JPA가 리플렉션으로 객체를 생성할 때에 매개변수가 없는 생성자를 호출하기 때문

```java
Member member = memberRepository.findById(id).orElse(null);
```

**→ 해결: entity 파일 (User)에 @NoArgsConstructor 어노테이션 추가**

```java
@NoArgsConstructor
```

### 1. URL 요청 받기

@GetMapping() 어노테이션: URL 받음 (이때, 중괄호: 변수로 사용)

```java
@GetMapping("/users/{id}")
```

### 2. show() 메서드 생성

@PathVariable 어노테이션: URL로 들어온 전달값을 컨트롤러의 매개변수로 가져옴

```java
@GetMapping("/users/{id}")
    public String show(@PathVariable Long id, Model model) {
        log.info("id="+id);  // 받은 id 확인하는 로그
        // 1. id 조회해 데이터 가져오기
        User user = userRepository.findById(id).orElse(null);
        // 2. 모델에 데이터 등록
        model.addAttribute("user", user);
        // 3. 뷰 페이지 반환
        return "users/show";
    }
```

**(1) id 조회해 데이터 가져오기**

- findById(id) → Optional<User> 타입 반환 (Optional<T> = 값이 있을 수도, 없을 수도 있는 객체를 감싸는 컨테이너)
- .orElse(null) → Optional 안에 값이 있으면 그 값을 꺼내고, 없으면 null 반환. 즉, User 타입 엔티티가 있다면 해당 엔티티를 반환.

**(2) 모델에 데이터 등록**

메서드의 매개변수로 model 객체 받아와 addAttribute() 메서드로 user 객체(데이터) 등록

**(3) 뷰 페이지 반환**

데이터를 머스테치 파일에서 사용하기 위해서는 다음 형식으로 작성한다.

객체: (시작) {{ #객체명 }}, (종료) {{/객체명}}

변수: {{ 변수명 }}

```html
{{>layouts/header}}
<table class="table">
    <thead>
    <tr>
        <th scope="col">Id</th>
        <th scope="col">UserName</th>
        <th scope="col">Age</th>
    </tr>
    </thead>
    <tbody>
    {{#user}}
    <tr>
        <td>{{id}}</td>
        <td>{{username}}</td>
        <td>{{age}}</td>
    </tr>
    {{/user}}
    </tbody>
</table>
{{>layouts/footer}}
```

### 궁금증!!

### 앞에서 폼 데이터를 전송할 때는 왜 오류가 나지 않았는가?

```java
Member member = form.toEntity();
Member saved = memberRepository.save(member);
```

이 코드에서도 member 엔티티를 선언하는 것은 동일하다.

하지만 toEntity() 코드를 보면

```java
public Member toEntity() {  // 엔티티 변환
        return new Member(null, email, password);
    }
```

**1. new 키워드를 사용해 새로운 Member 객체를 생성 = 내(개발자)가 객체를 생성**

2\. member가 해당 객체 참조

**3. save(member)는 DB에 저장된 해당 객체를 참조 →  saved도 member와 같은 객체를 참조**

따라서 member나 saved는 그저 C에서의 포인터 같은 거고, toEntity에서 new를 통해 선언한 엔티티(알맹이)가 member에 연결되었다가, 그 후 saved에 연결된 것이다.

반면, DB에서 데이터를 가져오는 이 코드는 다르다. JPA가 객체를 생성하는 경우이다.

```java
Member member = memberRepository.findById(id).orElse(null);
```

1. JPA가 DB에서 데이터 가져오기

**2. 리플렉션으로 새 Member 객체를 생성**

```java
Member m = Member.class.getDeclaredConstructor().newInstance();
```

3\. DB 컬럼 값 필드에 주입 → 객체 완성

4\. Optional에 담아 반환 → orElse(null)로 꺼내서 member 변수에 연결

**즉, 여기서의 member 변수는 JPA가 새로 만든 객체를 가리키는 참조**

**그러므로 개발자가 객체를 생성하는 전자는 기본 생성자가 필요하지 않았고, JPA가 객체를 생성하는 후자는 기본 생성자가 필요한 것이다! 데이터 목록 조회하기**

데이터 목록 조회 시, 리파지터리가 엔티티의 묶음인 리스트 반환

### 1. URL 요청 받기

### 2. index() 메서드 생성

```java
@GetMapping("/users")
    public String index(Model model) {
        // 1. DB에서 모든 User 데이터 가져오기
        List userList = userRepository.findAll();  // 상위 타입인 List로 업캐스팅
        // 2.  모델에 가져온 User 리스트 등록
        model.addAttribute("userList", userList);
        // 3. 뷰 페이지 반환
        return "users/index";
    }
```

**(1) DB에서 모든 User 데이터 가져오기**

- findAll(): 해당 리파지터리에 있는 모든 데이터 가져옴 -> Iterable 타입으로 반환 (상하관계: Iterable-Collection-List-ArrayList)
    - 해결 방법 1: 반환값을 다운캐스팅(형변환)

```java
List<User> userList = (List<User>) userRepository.findAll();
```

- 해결 방법 2: userList를 업캐스팅(형변환)

```java
Iterable<User> userList = userRepository.findAll();
```

- 해결 방법 3: 리파지터리의 findAll() 메서드 오버라이딩(상위 클래스의 메서드를 하위 클래스에서 재정의)

```java
public interface UserRepository extends CrudRepository<User, Long> {
    @Override
    ArrayList<User> findAll();
}
```

**(2) 모델에 가져온 User 리스트 등록**

**(3) 뷰 페이지 반환**

앞서 했던 방식과 동일, 값만 넣어주면 자동으로 반복되어 여러 컴포넌트 생성

휴학하면서 자바를 많이 까먹어서 자바 문법이 조금 헷갈린다... 스프링 공부와 병행하며 자바 공부도 다시 해야할 것 같다.

엔티티 타입 vs 엔티티 클래스 타입 같은 개념도 아직까지 확실하게 와닿진 않아서 조금 더 생각해봐야겠오...
> 참고: 《코딩 자율학습 스프링 부트 3 자바 백엔드 개발 입문》(저자: 홍팍)

---

*2025년 8월 29일에 [네이버 블로그](https://blog.naver.com/viva-1a-vida)에 올린 글을 옮겨 왔습니다.*

관련 저장소: [mingging27/springboot_study](https://github.com/mingging27/springboot_study)
