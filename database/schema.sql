-- Skema MySQL Campus Event Hub (dibuat dari backend/models.py).
-- Opsional: tabel juga dibuat otomatis oleh back-end saat start (AUTO_CREATE_TABLES=true).

CREATE DATABASE IF NOT EXISTS campus_event_hub CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE campus_event_hub;

CREATE TABLE events (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	title VARCHAR(200) NOT NULL, 
	speaker VARCHAR(200) NOT NULL, 
	category VARCHAR(80) NOT NULL, 
	date VARCHAR(10) NOT NULL, 
	time VARCHAR(5) NOT NULL, 
	location VARCHAR(200) NOT NULL, 
	quota_total INTEGER NOT NULL, 
	quota_remaining INTEGER NOT NULL, 
	description TEXT NOT NULL, 
	PRIMARY KEY (id)
);

CREATE TABLE users (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	name VARCHAR(120) NOT NULL, 
	nim VARCHAR(20) NOT NULL, 
	department VARCHAR(80) NOT NULL, 
	email VARCHAR(160) NOT NULL, 
	salt VARCHAR(32) NOT NULL, 
	pw VARCHAR(64) NOT NULL, 
	`role` VARCHAR(20) NOT NULL, 
	registered_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (nim), 
	UNIQUE (email)
);

CREATE TABLE registrations (
	id INTEGER NOT NULL AUTO_INCREMENT, 
	code VARCHAR(8) NOT NULL, 
	event_id INTEGER NOT NULL, 
	user_id INTEGER NOT NULL, 
	status VARCHAR(12) NOT NULL, 
	attended BOOL NOT NULL, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (code), 
	FOREIGN KEY(event_id) REFERENCES events (id), 
	FOREIGN KEY(user_id) REFERENCES users (id)
);

CREATE TABLE tokens (
	token VARCHAR(64) NOT NULL, 
	user_id INTEGER NOT NULL, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (token), 
	FOREIGN KEY(user_id) REFERENCES users (id)
);

