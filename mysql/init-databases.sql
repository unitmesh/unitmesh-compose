-- Initializes three strictly isolated databases and least-privilege users
-- for local Docker Compose development.
-- Production operators may run each database on an independent MySQL 8 server
-- without any application changes (REQ-ARC-006, REQ-OPS-003).

CREATE DATABASE IF NOT EXISTS `unitmesh_identity` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE DATABASE IF NOT EXISTS `unitmesh_payment` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE DATABASE IF NOT EXISTS `unitmesh_platform` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE USER IF NOT EXISTS 'unitmesh_identity'@'%' IDENTIFIED BY 'identity_db_pass_change_me';
CREATE USER IF NOT EXISTS 'unitmesh_payment'@'%' IDENTIFIED BY 'payment_db_pass_change_me';
CREATE USER IF NOT EXISTS 'unitmesh_platform'@'%' IDENTIFIED BY 'platform_db_pass_change_me';

GRANT ALL PRIVILEGES ON `unitmesh_identity`.* TO 'unitmesh_identity'@'%';
GRANT ALL PRIVILEGES ON `unitmesh_payment`.* TO 'unitmesh_payment'@'%';
GRANT ALL PRIVILEGES ON `unitmesh_platform`.* TO 'unitmesh_platform'@'%';

FLUSH PRIVILEGES;
