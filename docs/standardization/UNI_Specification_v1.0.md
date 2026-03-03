# UNI Specification v1.0

## Universal Neural Interface Standard

**Version**: 1.0.0  
**Status**: Proposed Standard  
**Date**: March 2026  
**Editors**: UNI Working Group

---

## Abstract

This document defines the Universal Neural Interface (UNI) specification, a semantic intermediate representation for Large Language Model (LLM) systems. UNI provides a standardized format for defining intent, constraints, and validation rules to ensure consistent, validated, and auditable LLM outputs.

## Status of This Document

This document is a proposed standard of the UNI Working Group. Distribution is unlimited.

## Table of Contents

1. Introduction
2. Terminology
3. Document Structure
4. Block Types
5. Constraint System
6. Validation Rules
7. Security Considerations
8. IANA Considerations
9. References

## 1. Introduction

Large Language Models (LLMs) have demonstrated remarkable capabilities in natural language understanding and generation. However, production deployment of LLM-based systems faces significant challenges:

- Output format inconsistency
- Lack of validation mechanisms
- Insufficient audit trails
- Security and compliance concerns

UNI addresses these challenges by introducing a formal intermediate representation that sits between natural language prompts and LLM outputs.

### 1.1 Design Principles

1. **Declarative**: Define what you want, not how to get it
2. **Validated**: All outputs verified against constraints
3. **Auditable**: Complete execution history
4. **Portable**: Provider-agnostic, works with any LLM
5. **Extensible**: Custom blocks and validators

### 1.2 Conventions

The key words "MUST", "MUST NOT", "REQUIRED", "SHALL", "SHALL NOT", "SHOULD", "SHOULD NOT", "RECOMMENDED", "MAY", and "OPTIONAL" in this document are to be interpreted as described in RFC 2119.

## 2. Terminology

**UNI Document**: A structured YAML or JSON document defining an LLM task

**Block**: A top-level section of a UNI document (e.g., META, INTENT, CONSTRAINTS)

**Constraint**: A validation rule applied to LLM outputs

**Validator**: A component that checks constraints

**Engine**: The runtime that executes UNI documents

## 3. Document Structure

A UNI document MUST contain the following blocks:
- META
- INTENT
- OUTPUT_SCHEMA

A UNI document MAY contain additional blocks:
- POLICY
- CONSTRAINTS
- DATA
- LOGIC

### 3.1 Document Header

Every UNI document MUST begin with:

```yaml
version: "1.0"
id: "unique-identifier"
type: "classification|extraction|generation|transformation"
```

**version**: REQUIRED. Must be "1.0" for this specification.

**id**: REQUIRED. Unique identifier for the document (UUID or namespaced string).

**type**: REQUIRED. Classification of the task type.

## 4. Block Types

### 4.1 META Block

**Purpose**: Metadata about the document

**Required Fields**:
- `language`: ISO 639-1 language code (default: "en")
- `timezone`: IANA timezone identifier (default: "UTC")

**Optional Fields**:
- `tags`: Array of string tags
- `author`: Document author
- `created_at`: ISO 8601 timestamp
- `updated_at`: ISO 8601 timestamp

**Example**:
```yaml
meta:
  language: "en"
  timezone: "America/New_York"
  tags: ["production", "v1.0"]
  author: "team@example.com"
  created_at: "2026-03-01T00:00:00Z"
```

### 4.2 POLICY Block

**Purpose**: Security and operational policies

**Fields**:
- `safety_level`: Enum ["low", "medium", "high", "critical"]
- `privacy`: Enum ["public", "internal", "confidential", "restricted"]
- `audit`: Boolean (default: false)
- `timeout`: Integer, seconds (default: 30)
- `max_tokens`: Integer (default: 2000)

**Example**:
```yaml
policy:
  safety_level: "high"
  privacy: "confidential"
  audit: true
  timeout: 60
  max_tokens: 4000
```

### 4.3 INTENT Block

**Purpose**: Define the goal of the task

**Required Fields**:
- `goal`: Human-readable description of the objective

**Optional Fields**:
- `success_criteria`: Array of measurable outcomes
- `context`: Additional background information
- `examples`: Array of input/output examples

**Example**:
```yaml
intent:
  goal: "Classify support tickets by category and priority"
  success_criteria:
    - "Accuracy > 95%"
    - "Response time < 2 seconds"
  context: "Tickets come from email, chat, and web forms"
  examples:
    - input: "Can't log in"
      output: {"category": "technical", "priority": 2}
```

### 4.4 CONSTRAINTS Block

**Purpose**: Define validation rules for outputs

**Structure**: Array of constraint objects

**Common Fields**:
- `id`: Unique constraint identifier
- `type`: Constraint type (see Section 5)
- `field`: Output field to validate
- `error_message`: Custom error message

**Example**:
```yaml
constraints:
  - id: "c1"
    type: "required"
    fields: ["category", "priority"]
  
  - id: "c2"
    type: "enum"
    field: "category"
    values: ["billing", "technical", "general"]
  
  - id: "c3"
    type: "range"
    field: "priority"
    min: 1
    max: 5
```

### 4.5 OUTPUT_SCHEMA Block

**Purpose**: Define expected output structure

**Required Fields**:
- `format`: Enum ["json", "xml", "yaml"]
- `fields`: Object defining output fields

**Example**:
```yaml
output_schema:
  format: "json"
  fields:
    category:
      type: "string"
      description: "Ticket category"
    priority:
      type: "integer"
      description: "Priority level (1-5)"
    confidence:
      type: "float"
      range: [0.0, 1.0]
```

### 4.6 DATA Block

**Purpose**: Define data sources and inputs

**Example**:
```yaml
data:
  sources:
    - name: "ticket_db"
      type: "database"
      connection: "postgresql://..."
  
  schema:
    ticket_id: "string"
    subject: "string"
    body: "string"
```

### 4.7 LOGIC Block

**Purpose**: Define processing steps

**Example**:
```yaml
logic:
  steps:
    - action: "preprocess"
      function: "clean_text"
    
    - action: "execute"
      model: "gpt-4"
      temperature: 0.7
    
    - action: "validate"
      constraints: ["c1", "c2", "c3"]
```

## 5. Constraint System

### 5.1 Constraint Types

#### 5.1.1 FORMAT
Validates data format.

```yaml
type: "format"
field: "email"
format: "email"  # Predefined: email, url, uuid, date, datetime
```

#### 5.1.2 RANGE
Validates numeric range.

```yaml
type: "range"
field: "confidence"
min: 0.0
max: 1.0
integer: false  # Optional, default: false
```

#### 5.1.3 REGEX
Validates against regular expression.

```yaml
type: "regex"
field: "phone"
pattern: "^\\+?[1-9]\\d{1,14}$"
```

#### 5.1.4 ENUM
Validates against allowed values.

```yaml
type: "enum"
field: "status"
values: ["pending", "active", "completed"]
```

#### 5.1.5 LENGTH
Validates string/array length.

```yaml
type: "length"
field: "summary"
min_chars: 10
max_chars: 500
# OR
min_items: 1
max_items: 10
```

#### 5.1.6 REQUIRED
Validates required fields.

```yaml
type: "required"
fields: ["id", "name", "email"]
```

#### 5.1.7 CUSTOM
User-defined validation.

```yaml
type: "custom"
name: "check_date_range"
condition: "end_date > start_date"
```

### 5.2 Validation Modes

**STRICT**: All constraints must pass (default)

**PERMISSIVE**: Report failures but don't block

**PARTIAL**: Return valid fields only

## 6. Validation Rules

### 6.1 Execution Flow

1. Parse UNI document
2. Validate document structure
3. Load constraints
4. Execute LLM call
5. Parse output
6. Validate constraints
7. Generate report

### 6.2 Constraint Report Format

```json
{
  "constraints_report": [
    {
      "id": "c1",
      "status": "pass",
      "evidence": "Field 'email' matches format"
    },
    {
      "id": "c2",
      "status": "fail",
      "evidence": "Value 150 exceeds max 100",
      "suggestion": "Ensure value is between 1 and 100"
    }
  ],
  "overall_status": "fail",
  "passed_count": 1,
  "failed_count": 1
}
```

## 7. Security Considerations

### 7.1 Input Validation

All input data MUST be validated before processing to prevent injection attacks.

### 7.2 Output Sanitization

LLM outputs SHOULD be sanitized to prevent XSS and other injection attacks.

### 7.3 Audit Logging

When `audit: true`, all executions MUST be logged with:
- Timestamp
- User ID
- Input data (hashed if sensitive)
- Output data
- Validation results

### 7.4 Privacy

Documents with `privacy: confidential` or `privacy: restricted` MUST:
- Encrypt data at rest
- Use secure connections
- Implement access controls

## 8. IANA Considerations

### 8.1 Media Type

The media type for UNI documents is:

```
Type name: application
Subtype name: vnd.uni
Required parameters: version
Optional parameters: None
Encoding considerations: 8bit
Security considerations: See Section 7
```

### 8.2 File Extension

The recommended file extension is `.uni`.

## 9. References

### 9.1 Normative References

- [RFC2119] Bradner, S., "Key words for use in RFCs to Indicate Requirement Levels", BCP 14, RFC 2119, March 1997.
- [RFC3339] Klyne, G. and C. Newman, "Date and Time on the Internet: Timestamps", RFC 3339, July 2002.
- [YAML] "YAML Ain't Markup Language", Version 1.2, October 2009.
- [JSON] Bray, T., "The JavaScript Object Notation (JSON) Data Interchange Format", RFC 8259, December 2017.

### 9.2 Informative References

- [LLM Survey] Zhao, W. X., et al., "A Survey of Large Language Models", arXiv:2303.18223, 2023.
- [Constraint Programming] Rossi, F., et al., "Handbook of Constraint Programming", Elsevier, 2006.

## Appendix A. Complete Example

```yaml
version: "1.0"
id: "support-ticket-classifier-v1"
type: "classification"
title: "Support Ticket Classifier"
description: "Classify incoming support tickets by category and priority"

meta:
  language: "en"
  timezone: "UTC"
  tags: ["production", "support", "v1.0"]
  author: "support-team@example.com"
  created_at: "2026-03-01T00:00:00Z"

policy:
  safety_level: "medium"
  privacy: "confidential"
  audit: true
  timeout: 30

intent:
  goal: "Classify support tickets accurately"
  success_criteria:
    - "Accuracy > 95%"
    - "Appropriate priority assignment"

constraints:
  - id: "c1"
    type: "required"
    fields: ["category", "priority", "confidence"]
  
  - id: "c2"
    type: "enum"
    field: "category"
    values: ["billing", "technical", "general", "urgent"]
  
  - id: "c3"
    type: "range"
    field: "priority"
    min: 1
    max: 5
    integer: true
  
  - id: "c4"
    type: "range"
    field: "confidence"
    min: 0.0
    max: 1.0

output_schema:
  format: "json"
  fields:
    category:
      type: "string"
      enum: ["billing", "technical", "general", "urgent"]
    priority:
      type: "integer"
      range: [1, 5]
    confidence:
      type: "float"
      range: [0.0, 1.0]
    reasoning:
      type: "string"
      optional: true

logic:
  steps:
    - action: "execute"
      model: "gpt-4"
      temperature: 0.3
    - action: "validate"
      constraints: ["c1", "c2", "c3", "c4"]
```

## Appendix B. Change Log

**Version 1.0.0** (March 2026)
- Initial standard
- Defined 7 block types
- Defined 7 constraint types
- Security and privacy guidelines

---

**Authors**: UNI Working Group  
**Contact**: standards@uni.sh  
**License**: This specification is licensed under CC BY 4.0
