// Neo4j initialization — create base entities

MERGE (c:Character {name: 'Lu Yin'}) SET c.description = 'A young warrior from a forgotten planet', c.faction = 'Star Academy';
MERGE (c:Character {name: 'Alice'})  SET c.description = 'A brave fighter for freedom', c.faction = 'Rebels';
MERGE (c:Character {name: 'Bob'})    SET c.description = 'A cunning strategist', c.faction = 'Empire';

MERGE (f:Faction {name: 'Star Academy'}) SET f.description = 'Elite training institution';
MERGE (f:Faction {name: 'Rebels'})        SET f.description = 'Freedom fighters';
MERGE (f:Faction {name: 'Empire'})        SET f.description = 'Authoritarian regime';

MERGE (e:Event {name: 'Dawn Battle'}) SET e.chapter = '1', e.description = 'The first clash';
