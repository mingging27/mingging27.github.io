---
title: 스프링부트 1일차 (웹 서비스 동작 원리 ~ 뷰 레이아웃 적용)
date: 2025-08-28 23:32:00
summary: 클라이언트-서버 구조와 MVC 패턴, Mustache 뷰 템플릿, 컨트롤러와 모델로 데이터를 넘기는 방법, 헤더·푸터 레이아웃 템플릿화를 정리했습니다.
tags: [스프링부트, 백엔드, 스터디]
ai_assisted: false
---

## 클라이언트 - 서버 구조

**클라이언트가 서버에 요청(Request)을 보내면, 서버는 그 요청에 맞는 응답(Response)을 보냄**

**클라이언트(Client)**

- 서비스를 이용하는 프로그램 / 컴퓨터 (= 웹 브라우저)

**서버(Server)**

- 서비스를 제공하는 프로그램 / 컴퓨터 (= 스프링 부트)
- 실행 중인 서버여야만 응답 가능, 서버가 꺼져 있으면 → "연결할 수 없습니다" 에러 발생

**ProjectApp 실행 시 콘솔에 뜨는 'Tomcat started on port(s): 8080'**

**→ 내장 톰캣 서버가 8080번 포트에서 실행 중임을 의미**

## localhost:8080/index.html 의미

**localhost**

- 내 컴퓨터(로컬) = IP 주소 127.0.0.1

**8080**

- 포트 번호 (프로그램이 사용하는 통신 창구)
- 현재는 톰캣 서버가 8080번 포트에서 실행 중

**index.html**

- 클라이언트가 서버에 요청하는 파일
- 서버는 src/main/resources/static 경로에서 해당 파일을 찾아 반환

**→ 내 컴퓨터에서 8080번 포트로 실행 중인 서버에 index.html 파일을 요청하는 것**

## MVC 패턴

**웹 애플리케이션을 역할에 따라 세 부분으로 나누는 기법**

- M (Model) : 데이터 관리 (DB와 연결, 데이터 저장·전달 담당)
- V (View) : 화면 (템플릿 엔진 → 변수를 삽입해 사용자에게 보여줄 페이지 생성)
- C (Controller) : 클라이언트 요청 처리 (요청을 받고, 처리 후 결과를 View에 전달)

→ 클라이언트 요청 → Controller → Model 처리 → View 응답

## View (뷰 템플릿)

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

## Controller (컨트롤러)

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

## Model (데이터 전달)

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

## 레이아웃(Layout)

- 화면에 요소를 배치하는 것
- 예: 헤더-푸터 레이아웃 (가장 기본적)
    - 헤더(Header, 네비게이션 바)
    - 콘텐츠(Content, 핵심 내용)
    - 푸터(Footer, 사이트 정보)

### 부트스트랩(Bootstrap) 활용

- 미리 작성된 CSS/JS 코드 모음을 활용해 빠르게 UI 구성 가능
- 실습 순서
- 1. 스타터 템플릿 사용 (부트스트랩 기본 구조)
- 2. nav바 코드 사용
- 3. footer 태그로 사이트 정보 영역 작성

### 템플릿화 (중복 제거)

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
> 참고: 《코딩 자율학습 스프링 부트 3 자바 백엔드 개발 입문》(저자: 홍팍)

---

*2025년 8월 28일에 [네이버 블로그](https://blog.naver.com/viva-1a-vida)에 올린 글을 옮겨 왔습니다.*

관련 저장소: [mingging27/springboot_study](https://github.com/mingging27/springboot_study)
