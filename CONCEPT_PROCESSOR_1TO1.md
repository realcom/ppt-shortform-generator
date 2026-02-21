# 컨셉-프로세서 1:1 대응 구조

## 📋 개요

각 컨셉은 고유한 대본 생성 프로세서를 가지며, 컨셉 JSON에 명시적으로 정의됩니다.

## 🎯 설계 원칙

**컨셉과 프로세서는 1:1 대응 관계**

- 각 컨셉은 자신만의 프로세서를 가집니다
- 컨셉 JSON에 `script_processor` 필드로 명시
- 복잡한 규칙 기반 선택 로직 제거

## 📝 컨셉별 프로세서 매핑

| 컨셉 ID | 컨셉 이름 | 프로세서 |
|---------|----------|---------|
| `doctor_genie` | 닥터 지니 시리즈 | `doctor_genie_processor` |
| `forensic_csi` | 고병리학 수사대 | `default` |
| `discovery_doc` | 인류 생존 다큐 | `default` |
| `future_archivist` | 2050년 AI 아키비스트 | `default` |

## 🔧 컨셉 JSON 구조

각 컨셉 JSON 파일에 `script_processor` 필드를 추가:

```json
{
  "concept_id": "doctor_genie",
  "name": "닥터 지니 시리즈",
  ...
  "script_processor": "doctor_genie_processor"  // 명시적 프로세서 지정
}
```

### 프로세서 선택 우선순위

1. **컨셉 JSON의 `script_processor` 필드** (최우선)
2. **기본값**: `default` 프로세서

## 🚀 새로운 컨셉 추가 시

### 1. 컨셉 JSON 생성

```json
{
  "concept_id": "new_concept",
  "name": "새 컨셉",
  ...
  "script_processor": "default"  // 또는 "doctor_genie_processor" 등
}
```

### 2. 커스텀 프로세서가 필요한 경우

1. 새로운 프로세서 클래스 생성
2. 팩토리에 등록
3. 컨셉 JSON에 프로세서 이름 지정

## ✅ 장점

1. **명확성**: 각 컨셉이 어떤 프로세서를 사용하는지 한눈에 파악 가능
2. **단순성**: 복잡한 규칙 기반 선택 로직 불필요
3. **유지보수성**: 컨셉별로 독립적으로 관리
4. **확장성**: 새로운 컨셉 추가 시 JSON만 수정하면 됨

## 📊 현재 구조

```
컨셉 JSON
  └─ script_processor 필드
      └─ ScriptProcessorFactory
          └─ 적절한 프로세서 인스턴스 생성
              └─ 대본 생성
```

## 🔄 변경 사항

### 이전 구조
- 복잡한 규칙 기반 선택: `(concept_id, source_type)` → `processor_name`
- 소스 타입 감지 로직 필요
- 규칙 추가 시 코드 수정 필요

### 현재 구조
- 컨셉 JSON에 명시적 지정
- 단순한 우선순위: 컨셉 JSON → 기본값
- 규칙 추가 불필요, JSON만 수정

## 📝 예시

### 닥터지니 컨셉
```json
{
  "concept_id": "doctor_genie",
  "script_processor": "doctor_genie_processor"
}
```
→ 지식인 데이터를 30초 초압축 대본으로 변환

### 다른 컨셉들
```json
{
  "concept_id": "forensic_csi",
  "script_processor": "default"
}
```
→ 컨셉의 프롬프트 템플릿을 사용하여 대본 생성
