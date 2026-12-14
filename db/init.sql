-- Données de démonstration pour le lab sqlmap.
CREATE TABLE IF NOT EXISTS products (
  id    INT PRIMARY KEY AUTO_INCREMENT,
  name  VARCHAR(100) NOT NULL,
  price DECIMAL(8,2) NOT NULL
);
INSERT INTO products (name, price) VALUES
  ('Clavier mécanique', 89.90),
  ('Souris sans fil',   39.50),
  ('Écran 27 pouces',  299.00),
  ('Casque USB',        59.00);

CREATE TABLE IF NOT EXISTS users (
  id       INT PRIMARY KEY AUTO_INCREMENT,
  username VARCHAR(50) NOT NULL,
  password VARCHAR(50) NOT NULL,
  email    VARCHAR(100)
);
-- Mots de passe en clair : c'est un lab, c'est justement ce que sqlmap doit dumper.
INSERT INTO users (username, password, email) VALUES
  ('alice', 'password123',   'alice@example.com'),
  ('bob',   'qwerty',        'bob@example.com'),
  ('admin', 'S3cr3t!Admin',  'admin@example.com');
