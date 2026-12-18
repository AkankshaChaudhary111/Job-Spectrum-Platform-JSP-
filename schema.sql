-- =============================================================
--  JSP – Job Spectrum Platform
--  MySQL Database Schema
--  Stage 2 – Complete Schema
--  Run this file once to initialize the database.
--  Compatible with MySQL 8.0+
-- =============================================================

-- -------------------------------------------------------------
-- 0. DATABASE
-- -------------------------------------------------------------

CREATE DATABASE IF NOT EXISTS jsp_platform
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE jsp_platform;

-- Disable FK checks during setup to allow any table order
SET FOREIGN_KEY_CHECKS = 0;


-- =============================================================
-- TABLE 1: admin
-- Created first – has no FK dependencies.
-- Credentials must be inserted manually by you.
-- No default rows are inserted by this script.
-- =============================================================

CREATE TABLE IF NOT EXISTS admin (
    id              INT             UNSIGNED NOT NULL AUTO_INCREMENT,
    name            VARCHAR(120)    NOT NULL,
    email           VARCHAR(191)    NOT NULL,
    password_hash   VARCHAR(255)    NOT NULL,
    is_active       TINYINT(1)      NOT NULL DEFAULT 1
                        COMMENT '1 = active, 0 = deactivated',
    created_at      DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (id),
    UNIQUE KEY uq_admin_email (email)
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4
  COLLATE=utf8mb4_unicode_ci
  COMMENT='Platform administrators. Insert rows manually – no defaults.';


-- =============================================================
-- TABLE 2: employers
-- =============================================================

CREATE TABLE IF NOT EXISTS employers (
    id                  INT             UNSIGNED NOT NULL AUTO_INCREMENT,
    company_name        VARCHAR(200)    NOT NULL,
    email               VARCHAR(191)    NOT NULL,
    password_hash       VARCHAR(255)    NOT NULL,
    phone               VARCHAR(20)     NOT NULL,
    address             TEXT            NOT NULL,
    city                VARCHAR(100)    NOT NULL DEFAULT '',
    state               VARCHAR(100)    NOT NULL DEFAULT '',
    industry            VARCHAR(150)    NOT NULL DEFAULT '',
    website             VARCHAR(255)    DEFAULT NULL,
    company_logo        VARCHAR(255)    DEFAULT NULL
                            COMMENT 'Relative path under static/uploads/logos/',
    about               TEXT            DEFAULT NULL,
    is_verified         TINYINT(1)      NOT NULL DEFAULT 0
                            COMMENT '1 = verified by admin',
    is_suspended        TINYINT(1)      NOT NULL DEFAULT 0
                            COMMENT '1 = account suspended by admin',
    created_at          DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at          DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP
                            ON UPDATE CURRENT_TIMESTAMP,

    PRIMARY KEY (id),
    UNIQUE KEY uq_employer_email (email),
    INDEX      idx_employer_city  (city),
    INDEX      idx_employer_industry (industry),
    INDEX      idx_employer_suspended (is_suspended)
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4
  COLLATE=utf8mb4_unicode_ci
  COMMENT='Employer / company accounts.';


-- =============================================================
-- TABLE 3: users
-- Job-seeker accounts.
-- =============================================================

CREATE TABLE IF NOT EXISTS users (
    id                  INT             UNSIGNED NOT NULL AUTO_INCREMENT,
    full_name           VARCHAR(150)    NOT NULL,
    fathers_name        VARCHAR(150)    NOT NULL DEFAULT '',
    email               VARCHAR(191)    NOT NULL,
    phone               VARCHAR(20)     NOT NULL,
    password_hash       VARCHAR(255)    NOT NULL,
    address             TEXT            DEFAULT NULL,
    city                VARCHAR(100)    NOT NULL DEFAULT '',
    state               VARCHAR(100)    NOT NULL DEFAULT '',
    date_of_birth       DATE            DEFAULT NULL,

    -- Academic records
    qualification       VARCHAR(150)    NOT NULL DEFAULT '',
    field_of_study      VARCHAR(150)    NOT NULL DEFAULT '',
    marks_10th          DECIMAL(5,2)    DEFAULT NULL
                            COMMENT 'Percentage, e.g. 87.40',
    marks_12th          DECIMAL(5,2)    DEFAULT NULL
                            COMMENT 'Percentage, e.g. 82.00',

    -- Career info
    collar              ENUM(
                            'Blue Collar',
                            'White Collar',
                            'Grey Collar',
                            'Black Collar'
                        )               DEFAULT NULL
                            COMMENT 'Selected on collar-selection page',
    skills              TEXT            DEFAULT NULL
                            COMMENT 'Comma-separated skill tags',
    experience_years    TINYINT         UNSIGNED NOT NULL DEFAULT 0,
    current_employer    VARCHAR(200)    DEFAULT NULL,
    experience_detail   TEXT            DEFAULT NULL,

    -- Uploaded files (relative paths under static/uploads/)
    photo               VARCHAR(255)    DEFAULT NULL,
    resume              VARCHAR(255)    DEFAULT NULL,
    transcript          VARCHAR(255)    DEFAULT NULL,

    -- Account flags
    is_suspended        TINYINT(1)      NOT NULL DEFAULT 0,
    collar_selected     TINYINT(1)      NOT NULL DEFAULT 0
                            COMMENT '1 = user has completed collar selection',
    profile_complete    TINYINT(1)      NOT NULL DEFAULT 0
                            COMMENT 'Computed flag, updated by app on profile save',

    created_at          DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at          DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP
                            ON UPDATE CURRENT_TIMESTAMP,

    PRIMARY KEY (id),
    UNIQUE KEY uq_user_email  (email),
    UNIQUE KEY uq_user_phone  (phone),
    INDEX      idx_user_collar      (collar),
    INDEX      idx_user_city        (city),
    INDEX      idx_user_suspended   (is_suspended),
    INDEX      idx_user_collar_sel  (collar_selected)
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4
  COLLATE=utf8mb4_unicode_ci
  COMMENT='Job-seeker accounts.';


-- =============================================================
-- TABLE 4: jobs
-- Posted by employers.
-- =============================================================

CREATE TABLE IF NOT EXISTS jobs (
    id                  INT             UNSIGNED NOT NULL AUTO_INCREMENT,
    employer_id         INT             UNSIGNED NOT NULL,

    title               VARCHAR(200)    NOT NULL,
    company_name        VARCHAR(200)    NOT NULL
                            COMMENT 'Denormalised for fast display; kept in sync by app',
    location            VARCHAR(200)    NOT NULL,
    city                VARCHAR(100)    NOT NULL DEFAULT '',
    state               VARCHAR(100)    NOT NULL DEFAULT '',
    salary_range        VARCHAR(100)    DEFAULT NULL
                            COMMENT 'e.g. ₹18,000 – ₹25,000/mo',
    job_type            ENUM(
                            'Full Time',
                            'Part Time',
                            'Internship',
                            'Contract',
                            'Freelance'
                        )               NOT NULL DEFAULT 'Full Time',
    collar              ENUM(
                            'Blue Collar',
                            'White Collar',
                            'Grey Collar',
                            'Black Collar'
                        )               NOT NULL,
    description         TEXT            NOT NULL,
    skills_required     TEXT            DEFAULT NULL
                            COMMENT 'Comma-separated skill tags',
    vacancies           SMALLINT        UNSIGNED NOT NULL DEFAULT 1,
    experience_required VARCHAR(80)     NOT NULL DEFAULT 'Fresher',

    is_active           TINYINT(1)      NOT NULL DEFAULT 1
                            COMMENT '1 = visible to seekers',
    is_flagged          TINYINT(1)      NOT NULL DEFAULT 0
                            COMMENT '1 = flagged by admin for review',
    views               INT             UNSIGNED NOT NULL DEFAULT 0,

    posted_at           DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at          DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP
                            ON UPDATE CURRENT_TIMESTAMP,
    expires_at          DATE            DEFAULT NULL,

    PRIMARY KEY (id),
    INDEX idx_job_employer  (employer_id),
    INDEX idx_job_collar    (collar),
    INDEX idx_job_active    (is_active),
    INDEX idx_job_flagged   (is_flagged),
    INDEX idx_job_city      (city),
    INDEX idx_job_posted    (posted_at),

    CONSTRAINT fk_jobs_employer
        FOREIGN KEY (employer_id)
        REFERENCES employers (id)
        ON DELETE CASCADE
        ON UPDATE CASCADE
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4
  COLLATE=utf8mb4_unicode_ci
  COMMENT='Job postings made by employers.';


-- =============================================================
-- TABLE 5: applications
-- A user applies to a job.
-- One user can apply to one job only once (unique constraint).
-- =============================================================

CREATE TABLE IF NOT EXISTS applications (
    id              INT             UNSIGNED NOT NULL AUTO_INCREMENT,
    user_id         INT             UNSIGNED NOT NULL,
    job_id          INT             UNSIGNED NOT NULL,
    employer_id     INT             UNSIGNED NOT NULL
                        COMMENT 'Denormalised for employer-side queries without join',

    cover_note      TEXT            DEFAULT NULL,
    status          ENUM(
                        'Pending',
                        'Reviewed',
                        'Shortlisted',
                        'Interview Scheduled',
                        'Hired',
                        'Rejected'
                    )               NOT NULL DEFAULT 'Pending',

    -- Snapshot of applicant's resume at time of application
    resume_snapshot VARCHAR(255)    DEFAULT NULL
                        COMMENT 'Copy of resume path at time of apply',

    applied_at      DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at      DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP
                        ON UPDATE CURRENT_TIMESTAMP,

    PRIMARY KEY (id),

    -- A user may only apply once per job
    UNIQUE KEY uq_application (user_id, job_id),

    INDEX idx_app_user      (user_id),
    INDEX idx_app_job       (job_id),
    INDEX idx_app_employer  (employer_id),
    INDEX idx_app_status    (status),
    INDEX idx_app_applied   (applied_at),

    CONSTRAINT fk_app_user
        FOREIGN KEY (user_id)
        REFERENCES users (id)
        ON DELETE CASCADE
        ON UPDATE CASCADE,

    CONSTRAINT fk_app_job
        FOREIGN KEY (job_id)
        REFERENCES jobs (id)
        ON DELETE CASCADE
        ON UPDATE CASCADE,

    CONSTRAINT fk_app_employer
        FOREIGN KEY (employer_id)
        REFERENCES employers (id)
        ON DELETE CASCADE
        ON UPDATE CASCADE
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4
  COLLATE=utf8mb4_unicode_ci
  COMMENT='Job applications submitted by seekers.';


-- =============================================================
-- TABLE 6: saved_jobs
-- Bookmarked / saved jobs for a seeker.
-- =============================================================

CREATE TABLE IF NOT EXISTS saved_jobs (
    id          INT         UNSIGNED NOT NULL AUTO_INCREMENT,
    user_id     INT         UNSIGNED NOT NULL,
    job_id      INT         UNSIGNED NOT NULL,
    saved_at    DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (id),

    -- A user can save each job only once
    UNIQUE KEY uq_saved (user_id, job_id),

    INDEX idx_saved_user (user_id),
    INDEX idx_saved_job  (job_id),

    CONSTRAINT fk_saved_user
        FOREIGN KEY (user_id)
        REFERENCES users (id)
        ON DELETE CASCADE
        ON UPDATE CASCADE,

    CONSTRAINT fk_saved_job
        FOREIGN KEY (job_id)
        REFERENCES jobs (id)
        ON DELETE CASCADE
        ON UPDATE CASCADE
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4
  COLLATE=utf8mb4_unicode_ci
  COMMENT='Jobs bookmarked by seekers.';


-- =============================================================
-- TABLE 7: notifications
-- System notifications for seekers (application status changes, etc.)
-- =============================================================

CREATE TABLE IF NOT EXISTS notifications (
    id          INT             UNSIGNED NOT NULL AUTO_INCREMENT,
    user_id     INT             UNSIGNED NOT NULL,
    message     VARCHAR(500)    NOT NULL,
    link        VARCHAR(255)    DEFAULT NULL
                    COMMENT 'Optional URL the notification links to',
    is_read     TINYINT(1)      NOT NULL DEFAULT 0,
    created_at  DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (id),
    INDEX idx_notif_user    (user_id),
    INDEX idx_notif_read    (is_read),
    INDEX idx_notif_created (created_at),

    CONSTRAINT fk_notif_user
        FOREIGN KEY (user_id)
        REFERENCES users (id)
        ON DELETE CASCADE
        ON UPDATE CASCADE
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4
  COLLATE=utf8mb4_unicode_ci
  COMMENT='In-platform notifications for job seekers.';


-- =============================================================
-- TABLE 8: activity_log
-- Every admin action is recorded here (audit trail).
-- =============================================================

CREATE TABLE IF NOT EXISTS activity_log (
    id          INT             UNSIGNED NOT NULL AUTO_INCREMENT,
    admin_id    INT             UNSIGNED NOT NULL,
    action      VARCHAR(100)    NOT NULL
                    COMMENT 'e.g. DELETE_JOB, SUSPEND_USER, VIEW_RESUME',
    target_type VARCHAR(60)     DEFAULT NULL
                    COMMENT 'e.g. job, user, employer, application',
    target_id   INT             UNSIGNED DEFAULT NULL
                    COMMENT 'PK of the affected row',
    detail      VARCHAR(500)    DEFAULT NULL
                    COMMENT 'Human-readable description',
    ip_address  VARCHAR(45)     DEFAULT NULL
                    COMMENT 'IPv4 or IPv6 of the admin browser',
    timestamp   DATETIME        NOT NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (id),
    INDEX idx_log_admin     (admin_id),
    INDEX idx_log_action    (action),
    INDEX idx_log_target    (target_type, target_id),
    INDEX idx_log_timestamp (timestamp),

    CONSTRAINT fk_log_admin
        FOREIGN KEY (admin_id)
        REFERENCES admin (id)
        ON DELETE CASCADE
        ON UPDATE CASCADE
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4
  COLLATE=utf8mb4_unicode_ci
  COMMENT='Audit trail of all admin actions.';


-- =============================================================
-- Re-enable FK checks
-- =============================================================

SET FOREIGN_KEY_CHECKS = 1;


-- =============================================================
-- VIEWS  (read-only helpers used by Flask routes)
-- =============================================================

-- Active jobs with employer name joined
CREATE OR REPLACE VIEW vw_active_jobs AS
    SELECT
        j.id,
        j.title,
        j.company_name,
        j.location,
        j.city,
        j.state,
        j.salary_range,
        j.job_type,
        j.collar,
        j.description,
        j.skills_required,
        j.vacancies,
        j.experience_required,
        j.views,
        j.posted_at,
        j.expires_at,
        e.website          AS employer_website,
        e.company_logo     AS employer_logo
    FROM  jobs      j
    JOIN  employers e ON e.id = j.employer_id
    WHERE j.is_active  = 1
      AND j.is_flagged = 0;

-- Full application detail (used in employer and admin views)
CREATE OR REPLACE VIEW vw_applications_detail AS
    SELECT
        a.id              AS application_id,
        a.status,
        a.cover_note,
        a.resume_snapshot,
        a.applied_at,
        a.updated_at      AS status_updated_at,

        u.id              AS user_id,
        u.full_name,
        u.email           AS user_email,
        u.phone           AS user_phone,
        u.skills          AS user_skills,
        u.experience_years,
        u.collar          AS user_collar,
        u.resume          AS user_resume,
        u.photo           AS user_photo,

        j.id              AS job_id,
        j.title           AS job_title,
        j.collar          AS job_collar,
        j.location        AS job_location,

        e.id              AS employer_id,
        e.company_name
    FROM  applications a
    JOIN  users         u ON u.id = a.user_id
    JOIN  jobs          j ON j.id = a.job_id
    JOIN  employers     e ON e.id = a.employer_id;

-- Platform-wide summary statistics (used in admin dashboard)
CREATE OR REPLACE VIEW vw_platform_stats AS
    SELECT
        (SELECT COUNT(*) FROM users     WHERE is_suspended = 0)  AS total_seekers,
        (SELECT COUNT(*) FROM employers WHERE is_suspended = 0)  AS total_employers,
        (SELECT COUNT(*) FROM jobs      WHERE is_active    = 1)  AS active_jobs,
        (SELECT COUNT(*) FROM jobs      WHERE is_flagged   = 1)  AS flagged_jobs,
        (SELECT COUNT(*) FROM applications)                      AS total_applications,
        (SELECT COUNT(*) FROM applications WHERE status = 'Hired') AS total_hired,
        (SELECT COUNT(*) FROM users     WHERE is_suspended = 1)  AS suspended_users,
        (SELECT COUNT(*) FROM employers WHERE is_suspended = 1)  AS suspended_employers;
