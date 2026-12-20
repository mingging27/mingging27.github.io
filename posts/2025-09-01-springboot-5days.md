---
title: 스프링부트 5일 학습 정리 (웹 서비스 동작 원리 ~ 댓글 REST API)
date: 2025-09-01 19:04:00
summary: 《코딩 자율학습 스프링 부트 3》로 5일 동안 공부한 내용을 한 편으로 묶었습니다. MVC와 Mustache 뷰, 폼 데이터와 JPA, 리다이렉트와 REST API, 서비스 계층과 트랜잭션·테스트 코드, 댓글 CRUD API까지 날짜별로 정리했습니다.
tags: [스프링부트, JPA, REST API, 백엔드, 스터디]
ai_assisted: false
---

## 1일차: 웹 서비스 동작 원리 ~ 뷰 레이아웃 적용

*2025.8.28*

### 클라이언트 - 서버 구조

**클라이언트가 서버에 요청(Request)을 보내면, 서버는 그 요청에 맞는 응답(Response)을 보냄**

**클라이언트(Client)**

- 서비스를 이용하는 프로그램 / 컴퓨터 (= 웹 브라우저)

**서버(Server)**

- 서비스를 제공하는 프로그램 / 컴퓨터 (= 스프링 부트)
- 실행 중인 서버여야만 응답 가능, 서버가 꺼져 있으면 → "연결할 수 없습니다" 에러 발생

**ProjectApp 실행 시 콘솔에 뜨는 'Tomcat started on port(s): 8080'**

**→ 내장 톰캣 서버가 8080번 포트에서 실행 중임을 의미**

### localhost:8080/index.html 의미

**localhost**

- 내 컴퓨터(로컬) = IP 주소 127.0.0.1

**8080**

- 포트 번호 (프로그램이 사용하는 통신 창구)
- 현재는 톰캣 서버가 8080번 포트에서 실행 중

**index.html**

- 클라이언트가 서버에 요청하는 파일
- 서버는 src/main/resources/static 경로에서 해당 파일을 찾아 반환

**→ 내 컴퓨터에서 8080번 포트로 실행 중인 서버에 index.html 파일을 요청하는 것**

### MVC 패턴

**웹 애플리케이션을 역할에 따라 세 부분으로 나누는 기법**

- M (Model) : 데이터 관리 (DB와 연결, 데이터 저장·전달 담당)
- V (View) : 화면 (템플릿 엔진 → 변수를 삽입해 사용자에게 보여줄 페이지 생성)
- C (Controller) : 클라이언트 요청 처리 (요청을 받고, 처리 후 결과를 View에 전달)

![MVC 패턴 구조: 클라이언트 요청과 응답, 서버 안의 컨트롤러·뷰·모델](/static/images/springboot-5days/day1-mvc.jpg)

→ 클라이언트 요청 → Controller → Model 처리 → View 응답

### View (뷰 템플릿)

- 실습에서는 Mustache 엔진 사용
- 위치: src/main/resources/templates
- 생성: New > File > hello.mustache
- Mustache는 HTML 형식 + 변수 삽입 가능

예시: hello.mustache

```html
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Hello</title>
</head>
<body>
    <h1>Hello, {{username}}!</h1>
</body>
</html>
```

### Controller (컨트롤러)

- 위치: src/main/java/com/example/myapp/controller
- 생성:
    - (패키지 생성) New > Package > com.example.myapp.controller
    - (컨트롤러 생성) New > Java Class > MyController (확장자: java)
- 이름 규칙: ~Controller 로 끝나게 작성
1. @Controller 어노테이션: 이 클래스가 컨트롤러임을 선언 (Spring이 자동 인식)

```java
@Controller
```

2\. 메서드 작성 후 return문 추가 -> 뷰 템플릿(.mustache) 파일 반환

```java
public String greetUser() {
        return "welcome"; //반환값으로 파일 이름만
    }
```

3\. @GetMapping("url") -> 특정 URL 요청을 처리

```java
@GetMapping("/welcome") //localhost:8080/bye로 접속 시 return 이후 나오는 파일 반환
```

### Model (데이터 전달)

- 컨트롤러 메서드의 매개변수로 Model 객체 사용
- model.addAttribute("변수명", 변수값) 으로 데이터 등록
- 뷰 템플릿에서는 {{변수명}} 으로 값 출력

→ 컨트롤러에서 등록한 데이터를 View에서 활용할 수 있음

**실습 코드**

```java
package com.example.firstproject.controller;
import org.springframework.stereotype.Controller; //@Controller 선언 시, 자동으로 임포트
import org.springframework.web.bind.annotation.GetMapping; //@GetMapping 선언 시, 자동으로 임포트
import org.springframework.ui.Model; //Model 타입의 model 선언 시, 자동 임포트
@Controller // 이 클래스가 컨트롤러임을 선언
public class UserController {
    @GetMapping("/welcome") //url 설정, 세미콜론 X
    public String greetUser(Model model) {
        model.addAttribute("username", "viv");
        return "welcome";
    }
    @GetMapping("/farewell")
    public String farewellUser(Model model) { //모델 객체를 메서드마다 각각 선언
        //변수를 이용하려면 이 페이지를 반환하는 컨트롤러의 메서드에 변수 등록 필요
        model.addAttribute("username", "viv");
        return "farewell";
    }
}
```

**+ 한글 깨짐 해결**

- application.properties 파일에 아래 설정 추가

```properties
server.servlet.encoding.force=true //서버가 응답을 보낼 때 UTF-8 인코딩을 강제 적용 → 한글이 깨지지 않음
```

### 레이아웃(Layout)

- 화면에 요소를 배치하는 것
- 예: 헤더-푸터 레이아웃 (가장 기본적)
    - 헤더(Header, 네비게이션 바)
    - 콘텐츠(Content, 핵심 내용)
    - 푸터(Footer, 사이트 정보)

#### 부트스트랩(Bootstrap) 활용

- 미리 작성된 CSS/JS 코드 모음을 활용해 빠르게 UI 구성 가능
- 실습 순서
- 1. 스타터 템플릿 사용 (부트스트랩 기본 구조)
- 2. nav바 코드 사용
- 3. footer 태그로 사이트 정보 영역 작성

#### 템플릿화 (중복 제거)

- 반복해서 쓰이는 코드를 하나의 틀로 만들고, 필요한 부분만 불러와 사용
- 실습 순서
- 1. src/main/resources/templates/layouts 디렉터리 생성
- 2. header.mustache, footer.mustache 파일 생성
- 3. 각각에 해당 코드 옮기기 (네비게이션, 푸터)
- 4. 다른 머스테치 파일에서 {{ >파일명 }} 으로 불러오기 (경로 포함)

**예시**

```html
<!-- greeting.mustache -->
{{>layouts/header}} // 같은 레벨이 아닌 경우, 경로 포함하여 작성해야 오류 X
<div class="container">
    <h1>Hello, {{username}}!</h1>
</div>
{{>layouts/footer}}
```

## 2일차: 폼 데이터 처리 ~ 데이터 조회

*2025.8.29*

#### 폼 데이터

- HTML의 <form> 태그를 통해 웹 브라우저에서 key=value 형태로 묶여 서버로 전송되는 데이터

→ 서버의 컨트롤러에 의해 DTO 객체에 담김 → DB에 저장

```html
<form action="/users/create" method="post">
    <input type="text" name="username" value="viv">
    <input type="number" name="age" value="27">
    <button type="submit">제출</button>
</form>
```

#### 입력 폼 만들기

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

#### 폼 데이터 받기

#### 컨트롤러에 @PostMapping 추가

```java
@PostMapping("/users/create")
public String createUser() {
    return "";
}
```

#### DTO (Data Transfer Object)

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

#### 폼 데이터를 DTO에 담기

컨트롤러 메서드에서 매개변수로 DTO를 받아옴

```java
// 폼 데이터 처리
@PostMapping("/users/create")
public String createUser(UserForm form) {
    System.out.println(form);
    return "";
}
```

#### 데이터베이스

- 데이터를 행과 열로 저장해 관리
- 실습에서는 H2 DB 사용

#### JPA

- 자바로 DB에 명령을 내릴 수 있는 도구
- 데이터를 객체 지향적으로 관리 가능
- 도구로는 엔티티와 리파지터리가 있음

#### 엔티티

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

#### DTO를 엔티티로 변환

UserForm에 toEntity() 추가

```java
public User toEntity() {
    return new User(null, username, age);
}
```

#### 리포지토리

- 엔티티를 DB에 저장/관리하는 인터페이스
- 위치: repository/UserRepository.java
- CrudRepository 상속 > CrudRepository사 제공하는 DB에 데이터 생성/조회/수정/삭제(CRUD) 기능을 사용 가능

```java
// extends CrudRepository<엔티티 클래스 타입, 대푯값 타입>: JPA에서 제공하는 CrudRepository 상속
public interface UserRepository extends CrudRepository<User, Long> {
    // 기본 CRUD 기능 제공 (save, findAll, delete 등)
}
```

#### 리포지토리로 엔티티 저장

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

#### DB 데이터 조회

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

#### 데이터 이동 경로

**사용자 입력이 서버로 들어가 DB에 저장되기까지**

#### 리팩터링

- 코드의 기능 변화 없이, 구조 / 성능 개선하는 작업
- 실습에서는 롬복(간소화 라이브러리) 사용

#### 롬복 설치

- build.gradle 파일 dependencies에 다음 코드 추가 후 코끼리 아이콘 클릭

```groovy
compileOnly 'org.projectlombok:lombok'
annotationProcessor 'org.projectlombok:lombok'
```

#### DTO 리팩터링, 엔티티 리팩터링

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

#### 컨트롤러에 로그 생성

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

### 데이터 조회

#### 데이터 조회 과정

1. 사용자가 URL로 데이터를 요청

2. 서버의 컨트롤러가 해당 URL에서 필요한 데이터의 정보를 리포지터리에 전달

3. 리포지터리가 DB에 해당 데이터 조회 요청

4. DB가 데이터를 찾아 엔티티로 반환

5. 반환된 엔티티는 모델을 통해 뷰 템플릿으로 전달

6. 사용자에게 출력

### 단일 데이터 조회

#### 0. 엔티티에 기본 생성자 추가하기

스프링 JPA를 사용하기 위해서는 기본 생성자가 꼭 필요함

이유: JPA가 리플렉션으로 객체를 생성할 때에 매개변수가 없는 생성자를 호출하기 때문

```java
Member member = memberRepository.findById(id).orElse(null);
```

**→ 해결: entity 파일 (User)에 @NoArgsConstructor 어노테이션 추가**

```java
@NoArgsConstructor
```

#### 1. URL 요청 받기

@GetMapping() 어노테이션: URL 받음 (이때, 중괄호: 변수로 사용)

```java
@GetMapping("/users/{id}")
```

#### 2. show() 메서드 생성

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

#### 궁금증!!

#### 앞에서 폼 데이터를 전송할 때는 왜 오류가 나지 않았는가?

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

#### 1. URL 요청 받기

#### 2. index() 메서드 생성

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

## 3일차: 링크와 리다이렉트 ~ REST API

*2025.8.30*

#### 용어 정리

- MVC: 서버의 역할을 분담하는 아키텍처 패턴 (Model, View, Controller)
- JPA: 서버와 DB 간의 데이터 처리(ORM) 담당
- SQL: DB 관리 언어
- HTTP: 웹 통신 규약(프로토콜)

#### HTTP 메서드와 CRUD

- POST: 데이터 생성 요청 → SQL INSERT
- GET: 데이터 조회 요청 → SQL SELECT
- PATCH/PUT: 데이터 수정 요청 → SQL UPDATE
- DELETE: 데이터 삭제 요청 → SQL DELETE

#### 게시판 내 이동 구현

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

#### 데이터 수정 과정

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

#### 데이터 삭제 과정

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

#### SQL 기본 문법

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

#### DB 관련 기본 설정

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

#### 로깅 (Logging)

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

#### REST API

- 응답으로 화면(HTML)이 아닌 JSON 형태의 데이터를 전송
- 서버의 자원을 클라이언트(웹, 앱 등)에 구애받지 않고 사용할 수 있게 하는 설계 방식
- 모든 HTTP 메서드(GET, POST, PUT, PATCH, DELETE 등) 지원
- 실습 도구: JSON Placeholder, Talend API Tester
- REST: HTTP URL로 서버의 데이터(자원)를 명시 후, HTTP 메서드로 해당 데이터를 CRUD하는 것
- API: 클라이언트가 자원을 요청할 수 있도록 하는 서버의 인터페이스

#### PUT vs PATCH (수정 메서드)

| 메서드 | 특징 | 예시 |
| --- | --- | --- |
| PUT | 기존 데이터를 전부 새 데이터로 교체<br>데이터가 없다면 새로 생성 | `PUT /users/1 → { "name": "홍길동", "age": 25 }` |
| PATCH | 기존 데이터의 일부 속성만 변경 | `PATCH /users/1 → { "age": 26 }` |

#### HTTP 메시지 구조

HTTP 요청과 응답은 다음 4부분으로 구성됨

**1. 시작라인(Start Line)**

- 요청: GET /users HTTP/1.1
- 응답: HTTP/1.1 200 OK

**2. 헤더(Header): 요청/응답에 필요한 부가 정보 포함**

**3. 빈 줄(Blank Line): 헤더와 본문을 구분하기 위한 한 줄 공백**

**4. 본문(Body): 실제 전송되는 데이터**

#### HTTP 상태 코드

클라이언트 요청의 결과(성공/실패 여부)를 알려주는 코드.

**응답 메시지의 시작라인에 포함됨.**

- 1XX (정보): 요청이 수신되어 처리 중
- 2XX (성공): 요청 정상 처리
- 3XX (리다이렉션): 요청을 완료하려면 추가 행동 필요
- 4XX (클라이언트 오류): 잘못된 요청으로 수행 불가
- 5XX (서버 오류): 서버 내부 문제로 수행 불가

### REST API 구현

#### 주소 설계

필수는 아니지만, 같은 서버에서 웹 페이지 뷰와 API 모두 제공할 때 명확히 구분하기 위해 앞에 api/를 붙임.

- 조회: GET 메서드 (전체) /api/users, (개별)/api/users/{id}
- 생성: POST 메서드 /api/users
- 수정: PATCH 메서드 /api/users/{id}
- 삭제: DELETE 메서드 /api/users/{id}

#### REST 컨트롤러 생성

```java
@RestController
```

REST 컨트롤러는 클래스 위에 RestController 어노테이션을 사용

#### ResponseEntity와 HttpStatus

- 각각은 별개의 객체
- ResponseEntity: REST 컨트롤러의 반환형. 응답 데이터에 상태  HTTP 상태 코드 및 헤더, 본문 추가.
- HttpStatus: HTTP 상태 관리 클래스.

#### 생성 기능 구현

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

#### 조회 기능 구현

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

#### 수정 기능 구현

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

#### 삭제 기능 구현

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

## 4일차: 서비스와 트랜잭션 ~ 테스트 코드 작성

*2025.8.31*

### 서비스와 트랜잭션

**[ REST 컨트롤러 - 서비스 - 리파지터리 ]**

- REST 컨트롤러: URL 요청 확인 및 응답
- 서비스: 서버의 핵심 기능 처리 (리파지터리에 명령하기 등...)
- 리파지터리
- 트랜잭션: 업무 처리의 최소 단위. 모두 성공해야하는 일련의 과정.
- 롤백: 트랜잭션이 실패했을 때, 해당 트랜잭션 진행 전으로 원상 복구하는 것.

### 서비스 계층 생성

```java
@Autowired
private UserService userService;
```

- 기존 Rest 컨트롤러에 선언한 UserRepository를 UserService로 수정

#### UserService 클래스 생성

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

#### 조회 컨트롤러-서비스 분리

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

#### 생성 컨트롤러-서비스 분리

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

![엔티티 생성 직후 id 확인 코드](/static/images/springboot-5days/day4-create.png)

![로그 출력: Article Entity의 id=null](/static/images/springboot-5days/day4-log.png)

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

#### 수정 컨트롤러-서비스 분리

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

#### 삭제 컨트롤러-서비스 분리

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

#### 트랜잭션 실습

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

### 테스트

- 프로그램이 의도한대로 작동하는지 확인하는 과정
- 문제 예방 및 코드 변경 부작용 최소화

#### 테스트 코드

- 자동으로 반복적인 검증을 수행하는 테스트 도구
- 여러 경우(테스트 케이스, 성공/실패)를 고려하여 작성
- 통과 O: 코드 리팩터링 / 통과 X: 디버깅 (오류를 찾고 수정)
- 구성
    - 예상 데이터
    - 실제 데이터
    - 비교 및 검증

#### 테스트 주도 개발

1. 실패하는 테스트 코드 추가

2. 테스트 통과 위한 최소한의 코드 작성

3. 테스트 통과를 유지하며 리팩터링 및 확장

**→ 새로운 기능을 추가할 때마다 먼저 테스트를 작성**

#### userService 테스트 코드 작성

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

#### 조회 코드 테스트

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

#### 생성 코드 테스트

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

## 5일차: 댓글 API 설계 ~ 댓글 뷰 페이지 구현

*2025.9.1*

#### 댓글과 게시글의 관계

- 일대다(1:n) 관계: 게시글 입장
- 다대일(n:1) 관계: 댓글 입장

#### Comment 테이블 DB 설계

- 대표키(기본키): 자신을 대표하는 속성, 동일 테이블 내 중복 값 X = Long (댓글의) id
- 외래키: 연관 대상을 가리키는 속성, 연관된 테이블의 대표키 = Long article_id
- String nickname
- String body

### 댓글 엔티티 생성

entity 디렉터리 안, Comment 생성

```java
@ToString
@Getter
@NoArgsConstructor
@AllArgsConstructor
@Entity
public class Comment {
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;
    @Column
    private String nickname;
    @Column
    private String body;
    @JoinColumn(name = "article_id") //외래키 연결
    @ManyToOne //Comment 기준으로 Article과 다대일 관계
    private Article article;
}
```

- @JoinColumn 어노테이션: 외래키 연결 및 외래키 이름 지정
- @ManyToOne 어노테이션: JPA에서 다대일 관계 정의

**→ 외래키와 대표키의 연결로 테이블 간 관계 생성**

**조회 SQL 코드**

- 특정 게시글의 모든 댓글 조회: SELECT * FROM comment WHERE article_id = 1;
- 특정 닉네임의 모든 댓글 조회: SELECT * FROM comment WHERE nickname='호야';

### 댓글 리파지터리 생성

repository 디렉터리 안, CommentRepository 생성

```java
public interface CommentRepository extends JpaRepository<Comment, Long> {
}
```

- JpaRepository를 상속 받음: ListCrudRepository(엔티티 CRUD 기능) + ListPagingAndSortingRepostiory(엔티티 페이징 및 정렬 기능)

#### 네이티브 쿼리 메서드

SQL 쿼리를 실행할 수 있게 하는 리파지터리의 메서드

- @Query 어노테이션
- orm.xml 파일

#### 특정 게시물의 모든 댓글 조회 (@Query 어노테이션)

```java
    @Query(value = "select * from comment where article_id = :articleId", nativeQuery = true)
    List<Comment> findByArticleId(Long articleId);
```

- @Query 어노테이션:
    - value:  실행하려는 SQL문 (매개변수 앞에는 :(콜론) 필요)
    - nativeQuery = true: (기존) JPQL 객체 지향 언어로 쿼리 처리 → (변경) SQL 쿼리 처리
- List<Comment> 반환

#### 특정 닉네임의 모든 댓글 조회 (orm.xml 파일)

**CommentRepository**

```java
    List<Comment> findByNickname(String nickname);
```

- List<Comment> 반환

**orm.xml**

```xml
<?xml version="1.0" encoding="utf-8" ?>
<entity-mappings xmlns="https://jakarta.ee/xml/ns/persistence/orm"
                 xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
                 xsi:schemaLocation="https://jakarta.ee/xml/ns/persistence/orm
                    https://jakarta.ee/xml/ns/persistence/orm/orm_3_0.xsd"
                 version="3.0">
    <named-native-query name="Comment.findByNickname"
                        result-class="com.example.firstproject.entity.Comment">
        <query>
            <![CDATA[
                SELECT * FROM comment WHERE nickname = :nickname
            ]]>
        </query>
    </named-native-query>
</entity-mappings>
```

- named-native-query
    - name 속성: 쿼리 수행 엔티티의 메서드명
    - result-class 속성: 반환하는 타입(여기서는 엔티티)의 경로
- query: <![CDATA[쿼리]]>로 SQL을 문자 그대로 쓰도록 함

### 댓글 리파지터리 테스트

#### 테스트 파일 생성

- 테스팅 라이브러리 JUnit5 사용
- findByArticleId, findByNickname 모두 체크 후 생성

```java
@DataJpaTest //해당 클래스를 JPA와 연동하여 테스트
class CommentRepositoryTest {
    @Autowired
    CommentRepository commentRepository;
}
```

- @DataJpaTest 어노테이션: 리파지터리 테스트이므로 JPA와 연동하여 테스트한다고 선언
- 리파지터리 객체 선언 및 주입

#### findByArticleId() 테스트

```java
    @Test
    @DisplayName("특정 게시글의 모든 댓글 조회")    //메서드명을 직접 수정하지 않고 테스트 이름 붙일 때
    void findByArticleId() {
        /*Case 1: 4번 게시글의 모든 댓글 조회*/
        {
            //1. 입력 데이터 준비
            Long articleId = 4L;
            //2. 실제 데이터
            List<Comment> comments = commentRepository.findByArticleId(articleId);
            //3. 예상 데이터
            Article article = new Article(4L, "저녁메뉴투표좀", "떡볶이vs치킨");
            Comment a = new Comment(1L,"루미", "떡볶이 ㄱㄱ", article);
            Comment b = new Comment(2L,"치킨프로텍터", "치킨이지", article);
            Comment c = new Comment(3L,"뽀로로", "피자마싯겟다", article);
            List<Comment> expected = Arrays.asList(a,b,c);
            //4. 비교 및 검증
            assertEquals(comments.toString(), expected.toString(), "4번 글의 모든 댓글을 출력!");
        }
    }
```

**성공 1**

- @DisplayName 어노테이션: 메서드명을 직접 수정하지 않고, 테스트에 이름 붙임

```java
/*Case 2: 댓글이 없는 게시글의 댓글 조회 */
        {
            //1. 입력 데이터 준비
            Long articleId = 1L;
            //2. 실제 데이터
            List<Comment> comments = commentRepository.findByArticleId(articleId);
            //3. 예상 데이터
            List<Comment> expected = Arrays.asList();
            //4. 비교 및 검증
            assertEquals(comments.toString(), expected.toString(), "1번 글은 댓글이 없음");  //반환값이 빈 배열이므로 toString() ㄱㄴ
        }
```

**실패 1**

```java
 /*Case 5: -1번 게시글의 모든 댓글 조회*/
        {
            //1. 입력 데이터 준비
            Long articleId = -1L;
            //2. 실제 데이터
            List<Comment> comments = commentRepository.findByArticleId(articleId);
            //3. 예상 데이터
            List<Comment> expected = Arrays.asList();
            //4. 비교 및 검증
            assertEquals(comments.toString(), expected.toString(), "-1번 글이 없음");
        }
```

**실패 2**

#### findByNickname() 테스트

```java
    @Test
    @DisplayName("특정 닉네임의 모든 댓글 조회")    //메서드명을 직접 수정하지 않고 테스트 이름 붙일 때
    void findByNickname() {
        /*Case 1: 루미의 모든 댓글 조회*/
        {
            //1. 입력 데이터 준비
            String nickname = "루미";
            //2. 실제 데이터
            List<Comment> comments = commentRepository.findByNickname(nickname);
            //3. 예상 데이터
            Comment a = new Comment(1L,"루미", "떡볶이 ㄱㄱ", new Article(4L, "저녁메뉴투표좀", "떡볶이vs치킨"));
            List<Comment> expected = Arrays.asList(a);
            //4. 비교 및 검증
            assertEquals(comments.toString(), expected.toString(), "루미의 모든 댓글 출력");
        }
    }
```

**성공 1**

```java
/*Case 4: Park의 모든 댓글 조회*/
        {
            //1. 입력 데이터 준비
            String nickname = null;
            //2. 실제 데이터
            List<Comment> comments = commentRepository.findByNickname(nickname);
            //3. 예상 데이터
            List<Comment> expected = Arrays.asList();
            //4. 비교 및 검증
            assertEquals(comments.toString(), expected.toString(), "null의 댓글은 없음");
        }
```

**실패 1**

```java
/*Case 5: ""의 모든 댓글 조회*/
        {
            //1. 입력 데이터 준비
            String nickname = "";
            //2. 실제 데이터
            List<Comment> comments = commentRepository.findByNickname(nickname);
            //3. 예상 데이터
            List<Comment> expected = Arrays.asList();
            //4. 비교 및 검증
            assertEquals(comments.toString(), expected.toString(), "닉네임 없음");
        }
```

**실패 2**

#### 댓글 REST API 설계

- 생성: POST /articles/articleId/comments
- 조회: GET /articles/articleId/comments
- 수정: PATCH /comments/id
- 삭제: DELETE /comments/id

### 댓글 컨트롤러와 서비스 생성

```java
@RestController
public class CommentApiController {
    @Autowired
    CommentService commentService;
}
```

**api 디렉터리 안, CommentApiController 생성**

```java
@Service
public class CommentService {
    @Autowired
    CommentRepository commentRepository;
    @Autowired
    ArticleRepository articleRepository;
}
```

**service 디렉터리 안, CommentService 생성**

- ArticleRepository: 클라이언트로부터 전달받는 Long articleId로 Article을 조회해야하므로 선언

#### 댓글 조회 기능 구현

```java
@GetMapping("/api/articles/{articleId}/comments")
    public ResponseEntity<List<CommentDto>> comments(@PathVariable Long articleId) {
        //서비스에 전달
        List<CommentDto> dtos = commentService.comments(articleId);
        //결과 응답
        return ResponseEntity.status(HttpStatus.OK).body(dtos);
    }
```

**CommentApiController**

```java
//댓글 조회
    public List<CommentDto> comments(Long articleId) {
        //댓글 조회 -> dto 변환 -> 리턴
        return commentRepository.findByArticleId(articleId)
                .stream()
                .map(comment -> CommentDto.createCommentDto(comment))
                .collect(Collectors.toList());
    }
```

**CommentRepository**

- findByArticleId() 메서드로 해당 게시글의 댓글 모두 가져옴 (List<Comment>형)
- 스트림화 및 매핑: createCommentDto() 메서드로 엔티티 리스트 → DTO 리스트

```java
public static CommentDto createCommentDto(Comment c) {
        return new CommentDto(c.getId(), c.getNickname(), c.getBody(), c.getArticle().getId());
    }
```

**CommentDto (dto 디렉터리 안 = 이전의 Form 파일들과 비슷한 역할)**

- createCommentDto(): DTO 생성 (이때, 마지막 필드는 Long articleId이므로, 엔티티의 article에서 id만 얻어 넣음)

#### 댓글 생성 기능 구현

```java
@PostMapping("/api/articles/{articleId}/comments")
    public ResponseEntity<CommentDto> create(@PathVariable Long articleId, @RequestBody CommentDto dto) {
        CommentDto created = commentService.create(articleId, dto);
        return ResponseEntity.status(HttpStatus.OK).body(created);
    }
```

**CommentApiService**

```java
//댓글 생성
    @Transactional
    public CommentDto create(Long articleId, CommentDto dto) {
        //게시글 조회 및 예외 발생
        Article article = articleRepository.findById(articleId).orElseThrow(() -> new IllegalArgumentException("댓글 생성 실패. 대상 게시글이 존재하지 않음"));
        //댓글 엔티티 생성
        Comment comment = Comment.createComment(dto, article);
        //댓글 엔티티를 DB에 저장
        Comment saved = commentRepository.save(comment);
        //DTO로 변환해 반환
        return CommentDto.createCommentDto(saved);
    }
```

**CommentService**

- articleRepository로 Article 조회 후, 존재하지 않을 경우 바로 예외 처리
- createComment(): DTO → 엔티티 변환 (엔티티 생성 시, Article 객체 필요)
- 저장 후 전달 받은 엔티티를 DTO로 변환하여 리턴

```java
public static Comment createComment(CommentDto dto, Article article) {
        //예외
        if (dto.getId() != null)
            throw new IllegalArgumentException("댓글 생성 실패. 댓글의 id가 없어야 합니다.");
        if (dto.getArticleId() != article.getId())
            throw new IllegalArgumentException("댓글 생성 실패. 게시글의 id가 잘못되었습니다.");
        //반환
        return new Comment(dto.getId(), dto.getNickname(), dto.getBody(), article);
    }
```

**Comment**

- createComment(): 클라이언트로 전달받은 DTO → 엔티티 변환
    - 예외처리: DTO에 id가 있을 때 / DTO의 articleId와 article(URL 매개변수로 조회한 Article)의 id가 일치하지 않을 때
    - → throw new IllegalArgumentException()로 예외처리

#### 댓글 수정 기능 구현

```java
@PatchMapping("/api/comments/{id}")
    public ResponseEntity<CommentDto> update(@PathVariable Long id, @RequestBody CommentDto dto) {
        CommentDto updated = commentService.update(id, dto);
        return ResponseEntity.status(HttpStatus.OK).body(updated);
    }
```

**CommentApiService**

```java
//댓글 수정
    @Transactional
    public CommentDto update(Long id, CommentDto dto) {
        Comment target = commentRepository.findById(id).orElseThrow(()->new IllegalArgumentException("댓글 수정 실패. 대상 댓글이 없습니다."));
        target.patch(dto, id);
        Comment updated = commentRepository.save(target);
        return CommentDto.createCommentDto(updated);
    }
```

**CommentService**

- URL로부터 받아온 id로 해당 Comment 엔티티 조회 후 존재하지 않으면 바로 예외 처리
- patch(): DTO의 내용을 기반으로 target(Comment 엔티티) 수정 (nickname, body만 확인하므로 엔티티 변환 필요 X)

```java
public void patch(CommentDto dto, Long commentId) {
        if (dto.getId() != commentId) throw new IllegalArgumentException("댓글 생성 실패. 댓글의 id가 잘못되었습니다.");
        if (dto.getNickname() != null) this.nickname = dto.getNickname();
        if (dto.getBody() != null) this.body = dto.getBody();
    }
```

**Comment**

- patch(): 클라이언트로부터 전달받은 DTO에 내용이 있으면 덮어씀
    - 예외처리: DTO의 아이디가 (URL의 id로 조회한)Comment의 id와 일치하지 않을 때

#### 댓글 삭제 기능 구현

```java
@DeleteMapping("/api/comments/{id}")
    public ResponseEntity<CommentDto> delete(@PathVariable Long id) {
        CommentDto deleted = commentService.delete(id);
        return ResponseEntity.status(HttpStatus.NO_CONTENT).build();
    }
```

**CommentApiService**

```java
@Transactional
    //댓글 삭제
    public CommentDto delete(Long id) {
        Comment target = commentRepository.findById(id).orElseThrow(()->new IllegalArgumentException("댓글 삭제 실패. 대상 댓글이 없습니다."));
        commentRepository.delete(target);
        return CommentDto.createCommentDto(target);
    }
```

**CommentService**

- URL로부터 받아온 id로 해당 Comment 엔티티 조회 후 존재하지 않으면 바로 예외 처리

### 댓글 뷰 페이지 구현

HTML, CSS, JS (프론트엔트) 관련 내용이 대부분이라 학습은 했으나, 생략합니다.

**트리거 버튼 속성**

- data-bs-toggle="modal": 모달의 토글(ON/OFF 제어)
- data-bs-target="#modalId": 해당 id의 모달 실행

**트리거 데이터 전달**

'data-'(데이터 속성): HTML 요소에 추가 정보 저장

- data-bs-id: 현재 댓글의 id 값을 요소에 저장

→ target.getAttribute()로 가져옴

**모달**

- "show.bs.modal": 모달이 열리기 직전 발생하는 이벤트
- "shown.bs.modal": 모달이 표시된 후 실행되는 이벤트
- "hide.bs.modal": 모달이 숨겨지기 직전 실행되는 이벤트
- "hidden.bs.modal": 모달이 숨겨진 후 실행되는 이벤트
- window.location.reload(): 웹 페이지 새로 고침

꺄아아 교재 하나 끝냈어...

되게 자세하고 반복적으로 알려주는 교재였지만, 내가 알고 싶은 부분의 25% 정도만 있어서 다른 책도 샀어

실제 프로젝트 개발을 위해서는 외부 DB 연동이나, 보안(회원 관리...토큰 이런 거)도 더 공부해야할 것 같아

그래두 REST API 구현하고 DB 데이터 수정할 수 있게 된 것만으로도 너무 기쁘다...

---

> 참고: 《코딩 자율학습 스프링 부트 3 자바 백엔드 개발 입문》(저자: 홍팍)

*2025년 8월 28일부터 9월 1일까지 네이버 블로그에 하루 한 편씩 올린 글을 한 편으로 묶어 옮겨 왔습니다. 원문: [1일차](https://blog.naver.com/viva-1a-vida/223987123251) · [2일차](https://blog.naver.com/viva-1a-vida/223988085810) · [3일차](https://blog.naver.com/viva-1a-vida/223989259088) · [4일차](https://blog.naver.com/viva-1a-vida/223990272040) · [5일차](https://blog.naver.com/viva-1a-vida/223991384808)*

관련 저장소: [mingging27/springboot_study](https://github.com/mingging27/springboot_study)
