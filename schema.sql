-- =====================================================================
--  Smart Digital Assistant (PJI, UiTM Kuala Terengganu) - MySQL schema
--  Import in phpMyAdmin:  SQL tab > paste this whole file > Go
--  (or Import tab > choose this file)
--  Works on MySQL 5.7+/8.x and MariaDB 10.3+ (XAMPP / MAMP / WAMP).
-- =====================================================================

CREATE DATABASE IF NOT EXISTS pji_chatbot
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE pji_chatbot;

-- ---------------------------------------------------------------- users
CREATE TABLE IF NOT EXISTS users (
  id            INT UNSIGNED  NOT NULL AUTO_INCREMENT,
  name          VARCHAR(100)  NOT NULL,
  email         VARCHAR(150)  NOT NULL,
  password_hash VARCHAR(255)  NOT NULL,
  role          ENUM('lecturer','admin') NOT NULL DEFAULT 'lecturer',
  faculty       VARCHAR(100)  NULL,
  created_at    DATETIME      NOT NULL,
  PRIMARY KEY (id),
  UNIQUE KEY uq_users_email (email)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- -------------------------------------------------------- conversations
CREATE TABLE IF NOT EXISTS conversations (
  id         INT UNSIGNED  NOT NULL AUTO_INCREMENT,
  user_id    INT UNSIGNED  NOT NULL,
  title      VARCHAR(255)  NOT NULL DEFAULT 'New chat',
  created_at DATETIME      NOT NULL,
  updated_at DATETIME      NOT NULL,
  PRIMARY KEY (id),
  KEY idx_conversations_user (user_id, updated_at),
  CONSTRAINT fk_conversations_user FOREIGN KEY (user_id)
    REFERENCES users (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ------------------------------------------------------------- messages
CREATE TABLE IF NOT EXISTS messages (
  id              INT UNSIGNED NOT NULL AUTO_INCREMENT,
  conversation_id INT UNSIGNED NOT NULL,
  role            ENUM('user','assistant') NOT NULL,
  content         TEXT         NOT NULL,
  response_ms     INT UNSIGNED NULL COMMENT 'time to generate an assistant answer, in milliseconds',
  created_at      DATETIME     NOT NULL,
  PRIMARY KEY (id),
  KEY idx_messages_conversation (conversation_id, id),
  CONSTRAINT fk_messages_conversation FOREIGN KEY (conversation_id)
    REFERENCES conversations (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ------------------------------------------------------ message_sources
CREATE TABLE IF NOT EXISTS message_sources (
  id         INT UNSIGNED  NOT NULL AUTO_INCREMENT,
  message_id INT UNSIGNED  NOT NULL,
  title      VARCHAR(255)  NOT NULL COMMENT 'document title',
  section    VARCHAR(255)  NOT NULL,
  category   VARCHAR(100)  NOT NULL,
  score      DECIMAL(5,4)  NULL COMMENT 'similarity score from the vector search',
  PRIMARY KEY (id),
  KEY idx_sources_message (message_id),
  CONSTRAINT fk_sources_message FOREIGN KEY (message_id)
    REFERENCES messages (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ------------------------------------------------------------- feedback
CREATE TABLE IF NOT EXISTS feedback (
  id         INT UNSIGNED     NOT NULL AUTO_INCREMENT,
  user_id    INT UNSIGNED     NULL,
  message_id INT UNSIGNED     NULL COMMENT 'set when the feedback is a thumbs up/down on one answer',
  helpful    TINYINT(1)       NULL COMMENT '1 = thumbs up, 0 = thumbs down',
  rating     TINYINT UNSIGNED NULL COMMENT 'star rating 1-5 from the Feedback page',
  category   VARCHAR(50)      NULL,
  comment    TEXT             NULL,
  created_at DATETIME         NOT NULL,
  PRIMARY KEY (id),
  KEY idx_feedback_user (user_id),
  KEY idx_feedback_message (message_id),
  CONSTRAINT fk_feedback_user FOREIGN KEY (user_id)
    REFERENCES users (id) ON DELETE SET NULL,
  CONSTRAINT fk_feedback_message FOREIGN KEY (message_id)
    REFERENCES messages (id) ON DELETE CASCADE,
  CONSTRAINT chk_feedback_helpful CHECK (helpful IN (0, 1)),
  CONSTRAINT chk_feedback_rating  CHECK (rating BETWEEN 1 AND 5)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- -------------------------------------------------------- announcements
CREATE TABLE IF NOT EXISTS announcements (
  id         INT UNSIGNED NOT NULL AUTO_INCREMENT,
  title      VARCHAR(200) NOT NULL,
  body       TEXT         NOT NULL,
  tag        VARCHAR(30)  NOT NULL DEFAULT 'General',
  author_id  INT UNSIGNED NULL,
  created_at DATETIME     NOT NULL,
  PRIMARY KEY (id),
  KEY idx_announcements_author (author_id),
  CONSTRAINT fk_announcements_author FOREIGN KEY (author_id)
    REFERENCES users (id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ------------------------------------------------- knowledge_documents
CREATE TABLE IF NOT EXISTS knowledge_documents (
  id          INT UNSIGNED NOT NULL AUTO_INCREMENT,
  filename    VARCHAR(150) NOT NULL,
  category    VARCHAR(100) NOT NULL,
  chunk_count INT UNSIGNED NOT NULL DEFAULT 0,
  uploaded_by INT UNSIGNED NULL,
  created_at  DATETIME     NOT NULL,
  PRIMARY KEY (id),
  UNIQUE KEY uq_documents_category_file (category, filename),
  CONSTRAINT fk_documents_user FOREIGN KEY (uploaded_by)
    REFERENCES users (id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ------------------------------------------------------------- sessions
-- "Remember me" logins: the browser keeps a random token in a cookie, the database keeps only its SHA-256 hash.
CREATE TABLE IF NOT EXISTS sessions (
  id         INT UNSIGNED NOT NULL AUTO_INCREMENT,
  user_id    INT UNSIGNED NOT NULL,
  token_hash CHAR(64)     NOT NULL,
  expires_at DATETIME     NOT NULL,
  created_at DATETIME     NOT NULL,
  PRIMARY KEY (id),
  UNIQUE KEY uq_sessions_token (token_hash),
  KEY idx_sessions_user (user_id),
  CONSTRAINT fk_sessions_user FOREIGN KEY (user_id)
    REFERENCES users (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;