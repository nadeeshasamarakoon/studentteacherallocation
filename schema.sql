CREATE TABLE IF NOT EXISTS blocks (
    block_id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(10) NOT NULL UNIQUE,
    sequence_no TINYINT UNSIGNED NOT NULL UNIQUE,
    duration_days SMALLINT UNSIGNED NOT NULL DEFAULT 10
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS subject_streams (
    stream_id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(80) NOT NULL UNIQUE,
    level ENUM('primary', 'secondary') NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS lecturers (
    lecturer_id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    employee_no VARCHAR(30) NOT NULL UNIQUE,
    full_name VARCHAR(150) NOT NULL,
    email VARCHAR(150) NULL UNIQUE,
    phone VARCHAR(30) NULL,
    department VARCHAR(100) NULL,
    specialization VARCHAR(100) NULL,
    status ENUM('active', 'inactive') NOT NULL DEFAULT 'active',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS lecturer_preferred_cities (
    preference_id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    lecturer_id INT UNSIGNED NOT NULL,
    city_or_zone VARCHAR(100) NOT NULL,
    priority TINYINT UNSIGNED NOT NULL DEFAULT 1,
    UNIQUE KEY uq_lecturer_city (lecturer_id, city_or_zone),
    CONSTRAINT fk_pref_lecturer FOREIGN KEY (lecturer_id)
        REFERENCES lecturers (lecturer_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS schools (
    school_id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(150) NOT NULL,
    address VARCHAR(255) NULL,
    city VARCHAR(100) NULL,
    zone VARCHAR(100) NULL,
    contact_person VARCHAR(150) NULL,
    contact_phone VARCHAR(30) NULL,
    contact_email VARCHAR(150) NULL,
    status ENUM('active', 'inactive') NOT NULL DEFAULT 'active',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS student_teachers (
    student_teacher_id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    registration_no VARCHAR(40) NOT NULL UNIQUE,
    full_name VARCHAR(150) NOT NULL,
    nic VARCHAR(20) NULL UNIQUE,
    email VARCHAR(150) NULL,
    phone VARCHAR(30) NULL,
    cohort VARCHAR(20) NULL,
    stream_id INT UNSIGNED NULL,
    secondary_specialization VARCHAR(100) NULL,
    status ENUM('active', 'inactive') NOT NULL DEFAULT 'active',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_student_stream FOREIGN KEY (stream_id)
        REFERENCES subject_streams (stream_id) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS student_teacher_assignments (
    assignment_id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    student_teacher_id INT UNSIGNED NOT NULL,
    lecturer_id INT UNSIGNED NOT NULL,
    school_id INT UNSIGNED NOT NULL,
    block_id INT UNSIGNED NOT NULL,
    academic_year VARCHAR(9) NOT NULL,
    assigned_date DATE NOT NULL,
    status ENUM('assigned', 'completed', 'cancelled') NOT NULL DEFAULT 'assigned',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uq_student_block_year (student_teacher_id, block_id, academic_year),
    CONSTRAINT fk_assign_student FOREIGN KEY (student_teacher_id)
        REFERENCES student_teachers (student_teacher_id) ON DELETE RESTRICT,
    CONSTRAINT fk_assign_lecturer FOREIGN KEY (lecturer_id)
        REFERENCES lecturers (lecturer_id) ON DELETE RESTRICT,
    CONSTRAINT fk_assign_school FOREIGN KEY (school_id)
        REFERENCES schools (school_id) ON DELETE RESTRICT,
    CONSTRAINT fk_assign_block FOREIGN KEY (block_id)
        REFERENCES blocks (block_id) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS school_requisitions (
    requisition_id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    school_id INT UNSIGNED NOT NULL,
    block_id INT UNSIGNED NOT NULL,
    level ENUM('primary', 'secondary') NOT NULL,
    stream_id INT UNSIGNED NOT NULL,
    required_count SMALLINT UNSIGNED NOT NULL DEFAULT 0,
    academic_year VARCHAR(9) NOT NULL,
    status ENUM('open', 'filled', 'closed') NOT NULL DEFAULT 'open',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uq_requisition (school_id, block_id, level, stream_id, academic_year),
    CONSTRAINT fk_req_school FOREIGN KEY (school_id)
        REFERENCES schools (school_id) ON DELETE RESTRICT,
    CONSTRAINT fk_req_block FOREIGN KEY (block_id)
        REFERENCES blocks (block_id) ON DELETE RESTRICT,
    CONSTRAINT fk_req_stream FOREIGN KEY (stream_id)
        REFERENCES subject_streams (stream_id) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS observations (
    observation_id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    assignment_id INT UNSIGNED NOT NULL,
    observed_date DATE NULL,
    mark DECIMAL(5, 2) NULL,
    feedback TEXT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_observation_assignment FOREIGN KEY (assignment_id)
        REFERENCES student_teacher_assignments (assignment_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

INSERT IGNORE INTO blocks (name, sequence_no, duration_days) VALUES
    ('B1', 1, 10),
    ('B2', 2, 10),
    ('B3', 3, 10),
    ('B4', 4, 10);

INSERT IGNORE INTO subject_streams (name, level) VALUES
    ('Information and Communication Technology', 'secondary'),
    ('Mathematics', 'secondary'),
    ('Science', 'secondary'),
    ('English', 'secondary'),
    ('Primary Education', 'primary');
