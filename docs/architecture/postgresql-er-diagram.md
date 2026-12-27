# PostgreSQL ER Diagram

```mermaid
erDiagram
    DOCUMENTS ||--o{ INGESTION_JOBS : "has"
    CHAT_SESSIONS ||--o{ CHAT_MESSAGES : "contains"
    CHAT_MESSAGES ||--o{ MESSAGE_SOURCES : "cites"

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
        uuid client_id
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
        string document_id
        string document_name
        string chunk_id
        int page
        string source_url
        date publish_date
        string snippet "max 300 characters"
        float score
    }
```

Sessions belong to the anonymous browser client identified by `X-Client-ID`.
Source citations are self-contained snapshots and do not require a row in
`DOCUMENTS`; snippets are limited to 300 characters.
