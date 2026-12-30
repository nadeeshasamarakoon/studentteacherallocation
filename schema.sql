CREATE TABLE IF NOT EXISTS subjects (
    subject_id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(80) NOT NULL UNIQUE,
    level ENUM('primary', 'secondary') NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS classes (
    class_code CHAR(6) NOT NULL,
    primary_subject_id INT NOT NULL,
    secondary_subject_id INT NULL,
    PRIMARY KEY (class_code)
);

CREATE TABLE IF NOT EXISTS abc (
    class_code CHAR(6) NOT NULL,
    primary_subject_id INT NOT NULL,
    secondary_subject_id INT NULL,
    PRIMARY KEY (class_code)
);

CREATE TABLE IF NOT EXISTS classes (
    class_code CHAR(6) NOT NULL,
    primary_subject_id INT NOT NULL,
    secondary_subject_id INT NULL,
    PRIMARY KEY (class_code)
);

CREATE TABLE IF NOT EXISTS lecturers (
    lecturer_code VARCHAR(6) NOT NULL,
    full_name VARCHAR(150) NOT NULL,
    email VARCHAR(150) NULL UNIQUE,
    phone VARCHAR(30) NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    status ENUM('active', 'deleted') NOT NULL,
    PRIMARY KEY (lecturer_code)
);
-- This is a comment
CREATE TABLE IF NOT EXISTS lecturer_preferred_cities (
    lecturer_code VARCHAR(6) NOT NULL,
    city VARCHAR(100) NOT NULL,
    priority TINYINT UNSIGNED NOT NULL DEFAULT 1,
    PRIMARY KEY (lecturer_code, city),
    CONSTRAINT fk_pref_lecturer FOREIGN KEY (lecturer_code) REFERENCES lecturers (lecturer_code) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS schools (
    school_id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(150) NOT NULL,
    address VARCHAR(255) NULL,
    city VARCHAR(100) NULL,
    zone VARCHAR(100) NULL,
    contact_person VARCHAR(150) NULL,
    contact_phone VARCHAR(30) NULL,
    contact_email VARCHAR(150) NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
-- this is comment 2
CREATE TABLE IF NOT EXISTS student_teachers (
    teacher_registration_no CHAR(30) NOT NULL,
    full_name VARCHAR(150) NOT NULL,
    nic VARCHAR(20) NULL UNIQUE,
    email VARCHAR(150) NULL,
    phone VARCHAR(30) NULL,
    cohort VARCHAR(20) NULL,
    class_code CHAR(6) NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (teacher_registration_no),
    CONSTRAINT fk_student_class FOREIGN KEY (class_code) REFERENCES classes (class_code) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS school_requisitions (
    requisition_code CHAR(6) NOT NULL,
    school_id INT UNSIGNED NOT NULL,
    subject_id INT UNSIGNED NOT NULL,
    required_count SMALLINT UNSIGNED NOT NULL DEFAULT 0,
    academic_year VARCHAR(9) NOT NULL,
    block ENUM('first', 'second') NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (requisition_code),
    UNIQUE KEY uq_requisition (school_id, subject_id, academic_year, block),
    CONSTRAINT fk_req_school FOREIGN KEY (school_id) REFERENCES schools (school_id) ON DELETE RESTRICT,
    CONSTRAINT fk_req_subject FOREIGN KEY (subject_id) REFERENCES subjects (subject_id) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS block_allocations (
    block_allocation_id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    teacher_registration_no CHAR(30) NOT NULL,
    lecturer_code VARCHAR(6) NOT NULL,
    school_id INT UNSIGNED NOT NULL,
    subject_id INT UNSIGNED NOT NULL,
    academic_year VARCHAR(9) NOT NULL,
    block ENUM('first', 'second') NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uq_student_block_year (teacher_registration_no, block, academic_year),
    CONSTRAINT fk_assign_student FOREIGN KEY (teacher_registration_no) REFERENCES student_teachers (teacher_registration_no) ON DELETE RESTRICT,
    CONSTRAINT fk_assign_lecturer FOREIGN KEY (lecturer_code) REFERENCES lecturers (lecturer_code) ON DELETE RESTRICT,
    CONSTRAINT fk_assign_school FOREIGN KEY (school_id) REFERENCES schools (school_id) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS observations (
    observation_id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    block_allocation_id INT UNSIGNED NOT NULL,
    observed_date DATE NULL,
    lesson_no INT NOT NULL,
    mark DECIMAL(5, 2) NULL,
    feedback TEXT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_observation_allocations FOREIGN KEY (block_allocation_id) REFERENCES block_allocations (block_allocation_id) ON DELETE CASCADE
);
