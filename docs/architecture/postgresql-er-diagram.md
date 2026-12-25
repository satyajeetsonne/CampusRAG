# PostgreSQL ER Diagram

```mermaid
erDiagram
    DOCUMENTS ||--o{ INGESTION_JOBS : "has"
    CHAT_SESSIONS ||--o{ CHAT_MESSAGES : "contains"
    CHAT_MESSAGES ||--o{ MESSAGE_SOURCES : "cites"
    DOCUMENTS ||--o{ MESSAGE_SOURCES : "is cited by"

    DOCUMENTS {
        uuid id PK
        string name
        string source_type
        string source_url
        string file_path
        date publish_date
        string category
        string status
        int chunk_count
        datetime created_at
    }

    INGESTION_JOBS {
        uuid id PK
        uuid document_id FK
        string status
        text error_message
        datetime started_at
        datetime finished_at
        datetime created_at
    }

    CHAT_SESSIONS {
        uuid id PK
        datetime created_at
    }

    CHAT_MESSAGES {
        uuid id PK
        uuid session_id FK
        string role
        text content
        bool answer_found
        datetime created_at
    }

    MESSAGE_SOURCES {
        uuid id PK
        uuid message_id FK
        uuid document_id FK
        string chunk_id
        int page
        float score
    }
```
