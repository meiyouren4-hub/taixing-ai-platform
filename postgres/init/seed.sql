-- Initial seed data for Taixing AI Platform
INSERT INTO characters (name, faction, description, importance)
VALUES
    ('Lu Yin', 'Star Academy', 'A young warrior from a forgotten planet', 'protagonist'),
    ('Alice', 'Rebels', 'A brave fighter for freedom', 'major'),
    ('Bob', 'Empire', 'A cunning strategist', 'major')
ON CONFLICT (name) DO NOTHING;

INSERT INTO factions (name, type, leader, description)
VALUES
    ('Star Academy', 'academy', '', 'Elite training institution'),
    ('Rebels', 'resistance', 'Alice', 'Freedom fighters opposing tyranny'),
    ('Empire', 'government', 'Bob', 'Authoritarian regime controlling the cosmos')
ON CONFLICT (name) DO NOTHING;
