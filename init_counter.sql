-- Création de la table compteur
CREATE TABLE counter (
    id SERIAL PRIMARY KEY,
    value BIGINT NOT NULL
);

-- Initialisation du compteur à 0
INSERT INTO counter (value) VALUES (0);