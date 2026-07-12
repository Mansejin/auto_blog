# 서드파티 오픈소스

## naver-blog-research (MIT)

| 항목 | 내용 |
|------|------|
| 저장소 | [nomadamas/k-skill](https://github.com/nomadamas/k-skill) |
| 스킬 경로 | `naver-blog-research/scripts/` |
| 라이선스 | MIT |
| 적용 파일 | `src/topic_engine/naver_blog_crawl.py` |

네이버 블로그 검색·원문 파싱 로직을 httpx/async 방식으로 적응했습니다.
원본은 Python 표준 라이브러리(urllib) 기반이며 API 키가 필요 없습니다.

### 사용 목적

- 플레이스 리뷰 작성 전 **경쟁 블로그 제목·요약** 수집
- Gemini 프롬프트에 SEO·제목 스타일 참고 자료로 전달

### 주의 (ToS)

- 네이버 검색·블로그 HTML을 직접 요청합니다.
- **소량·비상업적 리서치** 용도로만 사용하세요.
- 대량 자동화 시 IP 차단·이용약관 위반 위험이 있습니다.
- 네이버 마크업 변경 시 파서가 동작하지 않을 수 있습니다.

### MIT License (요약)

Copyright (c) nomadamas/k-skill contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.
