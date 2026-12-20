---
title: 스프링부트 5일차 (댓글 API 설계 ~ 댓글 뷰 페이지 구현)
date: 2025-09-01 19:04:00
summary: 게시글과 댓글의 다대일 관계를 엔티티로 설계하고, 네이티브 쿼리 메서드와 리파지터리 테스트, 댓글 CRUD REST API와 서비스를 구현한 내용을 정리했습니다.
tags: [스프링부트, JPA, REST API, 스터디]
ai_assisted: false
---

### 댓글과 게시글의 관계

- 일대다(1:n) 관계: 게시글 입장
- 다대일(n:1) 관계: 댓글 입장

### Comment 테이블 DB 설계

- 대표키(기본키): 자신을 대표하는 속성, 동일 테이블 내 중복 값 X = Long (댓글의) id
- 외래키: 연관 대상을 가리키는 속성, 연관된 테이블의 대표키 = Long article_id
- String nickname
- String body

## 댓글 엔티티 생성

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

## 댓글 리파지터리 생성

repository 디렉터리 안, CommentRepository 생성

```java
public interface CommentRepository extends JpaRepository<Comment, Long> {
}
```

- JpaRepository를 상속 받음: ListCrudRepository(엔티티 CRUD 기능) + ListPagingAndSortingRepostiory(엔티티 페이징 및 정렬 기능)

### 네이티브 쿼리 메서드

SQL 쿼리를 실행할 수 있게 하는 리파지터리의 메서드

- @Query 어노테이션
- orm.xml 파일

### 특정 게시물의 모든 댓글 조회 (@Query 어노테이션)

```java
    @Query(value = "select * from comment where article_id = :articleId", nativeQuery = true)
    List<Comment> findByArticleId(Long articleId);
```

- @Query 어노테이션:
    - value:  실행하려는 SQL문 (매개변수 앞에는 :(콜론) 필요)
    - nativeQuery = true: (기존) JPQL 객체 지향 언어로 쿼리 처리 → (변경) SQL 쿼리 처리
- List<Comment> 반환

### 특정 닉네임의 모든 댓글 조회 (orm.xml 파일)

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

## 댓글 리파지터리 테스트

### 테스트 파일 생성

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

### findByArticleId() 테스트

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

### findByNickname() 테스트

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

### 댓글 REST API 설계

- 생성: POST /articles/articleId/comments
- 조회: GET /articles/articleId/comments
- 수정: PATCH /comments/id
- 삭제: DELETE /comments/id

## 댓글 컨트롤러와 서비스 생성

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

### 댓글 조회 기능 구현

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

### 댓글 생성 기능 구현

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

### 댓글 수정 기능 구현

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

### 댓글 삭제 기능 구현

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

## 댓글 뷰 페이지 구현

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
> 참고: 《코딩 자율학습 스프링 부트 3 자바 백엔드 개발 입문》(저자: 홍팍)

---

*2025년 9월 1일에 [네이버 블로그](https://blog.naver.com/viva-1a-vida)에 올린 글을 옮겨 왔습니다.*

관련 저장소: [mingging27/springboot_study](https://github.com/mingging27/springboot_study)
