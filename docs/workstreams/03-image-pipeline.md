# 워크스트림 03 — Image Pipeline (제품 사진 처리)

**담당 경로**: `src/image_pipeline/`  
**계약 스키마**: `ImageAsset`  
**독립 실행**: 완전 독립 (잡 ID만 있으면 됨)

---

## 목표
사용자가 직접 촬영한 제품 사진을 수신해 개인정보 제거 + 최적화 후 저장한다.  
(AI 생성 이미지 없음 — 모든 사진은 사용자 직접 촬영)

## 현재 상태
- `ingest()`: Pillow 기반 EXIF 제거 + WEBP 변환 **구현됨**
- `list_assets()`: 파일시스템 기반 조회 **구현됨**

## 구현해야 할 것

### Phase 1 (MVP)
- [ ] 이미지 품질 체크 (최소 해상도 800x600 이상)
- [ ] 파일 크기 검증 강화
- [ ] piexif 라이브러리로 EXIF 완전 제거 검증
  ```python
  import piexif
  exif_dict = piexif.load(img_data)
  # GPS 정보 완전 삭제 확인
  assert "GPS" not in exif_dict or not exif_dict["GPS"]
  ```
- [ ] 업로드 폴더 정적 서빙 확인 (`/static/images/{job_id}/{file}`)

### Phase 2 (v1.0)
- [ ] LLM 기반 alt 텍스트 자동 생성
  - 이미지 → base64 인코딩 → Vision LLM으로 alt 텍스트 생성
- [ ] 이미지 순서 관리 (본문에 삽입할 순서 지정)
- [ ] 이미지별 캡션 편집 UI 연동

### Phase 3 (v2.0)
- [ ] 자동 크롭 (제품 영역 감지)
- [ ] 워터마크 삽입 옵션
- [ ] 여러 이미지 배치 업로드 지원

## 이미지 처리 파라미터
```python
MAX_DIMENSION = 1920  # 네이버 블로그 권장
QUALITY = 85          # WEBP 품질 (용량/화질 균형)
TARGET_FORMAT = "WEBP"  # 파일 크기 약 30% 절감
```

## 수락 기준 (MVP)
- JPG/PNG 업로드 → WEBP로 변환 저장
- EXIF GPS 정보 제거 확인
- `GET /api/images/job/{job_id}` 업로드된 이미지 목록 반환
- 10MB 초과 파일 거부 (413 에러)

## 테스트 방법
```bash
# 테스트 이미지 업로드
curl -X POST http://localhost:8000/api/images/upload \
  -F "job_id=test-job-001" \
  -F "alt_text=제품 전면 사진" \
  -F "file=@product_photo.jpg"

# 결과 확인
curl http://localhost:8000/api/images/job/test-job-001
```

## 범위 외
- AI 초안 생성 — AI Writer 담당
- 네이버 이미지 업로드 — Naver Publisher 담당
